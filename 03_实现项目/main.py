"""命令行入口。默认复现实验并导出本地演示页。"""
import argparse
import base64
import csv
import json
from pathlib import Path
from codec import HEADER, cache, encode, decode
from model import SCENES, NAMES, ORDER, name, fold, sample, joint, histogram, evaluate

ROOT = Path(__file__).resolve().parent


def run(scene, train, count, seed, p=.1, save=None):
    matrix = joint(scene, p)
    # 新旧样本都以记录对为单位切分。训练与评测使用独立随机数流。
    counts = histogram(*sample(matrix, train, seed))
    _, estimated, selected = evaluate(counts)
    chosen = selected[0]
    base, mi, optimum = evaluate(matrix)  # 仅用于对照，不传给编码器
    old, new = sample(matrix, count, seed+1)
    results = []
    for m in dict.fromkeys([*NAMES, chosen]):
        frequencies = [v+1 for row in fold(counts, m) for v in row]
        tx = cache(old, m)
        rx = cache(old, m)
        frame = encode(tx, new, frequencies)
        restored = decode(rx, frame)
        if restored != new:
            raise RuntimeError(f'{scene}/{m} 恢复不一致')
        bits = HEADER.unpack_from(frame)[2]
        cost = len(frame)+int(m != 0)
        if not m:
            reference = cost
        results.append(dict(mask=m, strategy=name(m), estimated=estimated[m],
                            information=mi[m], ideal=base-mi[m], bits=bits,
                            frame_bytes=len(frame), total_bytes=cost,
                            cache_bytes=len(tx.data), gain=1-cost/reference, errors=0))
        if save and m == chosen:
            (save/(scene+'.bin')).write_bytes(frame)
            (save/(scene+'.cache')).write_bytes(rx.data)
    return dict(scene=scene, title=SCENES[scene], train=train, count=count, seed=seed,
                noise=[.2,.1,.02] if scene=='unequal' else [p]*3,
                chosen=chosen, choice=name(chosen), optimum=optimum,
                regret=max(mi.values())-mi[chosen], counts=counts, results=results,
                ranking=[[m,name(m),estimated[m],mi[m]] for m in ORDER])


def write_csv(path, rows):
    with path.open('w', encoding='utf-8-sig', newline='') as fp:
        writer = csv.DictWriter(fp, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def render_demo(directory, payload):
    """生成可直接通过 file:// 打开的单文件，不依赖网络和同目录的数据。"""
    cover = base64.b64encode((ROOT/'cover.png').read_bytes()).decode('ascii')
    template = (ROOT/'demo.html.in').read_text(encoding='utf-8')
    if not (ROOT/'results'/'batch.csv').exists():
        from sensitivity import main as build_reference
        build_reference()
    with (ROOT/'results'/'batch.csv').open(encoding='utf-8-sig', newline='') as fp:
        batch = [{k: int(row[k]) for k in ('n','raw_bytes','total_bytes')}
                 for row in csv.DictReader(fp)]
    page = template.replace('__DATA__', payload).replace('__BATCH__', json.dumps(batch))
    page = page.replace('__COVER__', 'data:image/png;base64,' + cover)
    (directory/'demo.html').write_text(page, encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description='一比特摘要的互信息与无损压缩实验')
    parser.add_argument('--scene', choices=['all', *SCENES], default='all')
    parser.add_argument('--train', type=int, default=50000)
    parser.add_argument('--count', type=int, default=100000)
    parser.add_argument('--seed', type=int, default=119)
    parser.add_argument('--p', type=float, default=.1, help='统一翻转率，unequal 固定为三档')
    parser.add_argument('--out', type=Path, default=ROOT/'results')
    args = parser.parse_args()
    if min(args.train, args.count) < 1 or not 0 <= args.p <= .5:
        parser.error('样本量须为正整数，p 在 0 至 0.5 范围内')
    args.out.mkdir(parents=True, exist_ok=True)
    records, summary, ranking = [], [], []
    for idx, scene in enumerate(SCENES):
        if args.scene not in ('all', scene):
            continue
        record = run(scene, args.train, args.count, args.seed+10*idx, args.p, args.out)
        records.append(record)
        print(f"\n{record['title']} | 训练选择 {record['choice']} | 理论最优掩码 {record['optimum'][:8]} (共{len(record['optimum'])}种)")
        print('策略       理论互信息   理想码长   有效码长    总字节    节省率')
        for row in record['results']:
            summary.append(dict(scene=scene, selected=row['mask']==record['chosen'], **row))
            print(f"{row['strategy']}\t{row['information']:10.5f} {row['ideal']:10.5f} {row['bits']/args.count:10.5f} {row['total_bytes']:9} {row['gain']:9.2%}")
        for m, rule, est, theory in sorted(record['ranking'], key=lambda r: -r[2]):
            ranking.append(dict(scene=scene, mask=m, rule=rule, train_mi=est,
                                true_mi=theory, optimal=m in record['optimum']))
    write_csv(args.out/'summary.csv', summary)
    write_csv(args.out/'ranking.csv', ranking)
    payload = json.dumps(records, ensure_ascii=False, indent=1)
    (args.out/'data.json').write_text(payload, encoding='utf-8')
    render_demo(args.out, payload)
    print('\n全部记录无损恢复。浏览器可直接打开', args.out/'demo.html')


if __name__ == '__main__':
    main()
