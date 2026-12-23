"""小批次成本与选策稳定性，结果写入 results/。"""
from main import ROOT, run, write_csv
from model import SCENES, sample, joint, histogram, evaluate


def main():
    out = ROOT/'results'
    out.mkdir(exist_ok=True)
    sizes, trials = [], []
    for n in [64, 1024, 8192, 100000]:
        record = run('uniform', 50000, n, 119)
        a = next(r for r in record['results'] if r['mask']==record['chosen'])
        sizes.append(dict(n=n, bits=a['bits'], total_bytes=a['total_bytes'],
                          raw_bytes=(3*n+7)//8, cost=8*a['total_bytes']/n))
    for scene in SCENES:
        matrix = joint(scene)
        _, info, best = evaluate(matrix)
        for n in (100, 1000, 50000):
            selections = [evaluate(histogram(*sample(matrix,n,1000+i)))[2][0] for i in range(30)]
            trials.append(dict(scene=scene, train=n, trials=30,
                               hits=sum(m in best for m in selections),
                               mean_loss=sum(max(info.values())-info[m] for m in selections)/30))
    write_csv(out/'batch.csv', sizes)
    write_csv(out/'stability.csv', trials)


if __name__ == '__main__':
    main()
