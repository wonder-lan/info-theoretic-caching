"""独立读取保存的缓存与帧，使用种子回放原始记录核对。"""
import json
import sys
from pathlib import Path
from codec import Cache, decode
from model import joint, sample


def verify(directory):
    for d in json.loads((directory/'data.json').read_text(encoding='utf-8')):
        scene = d['scene']
        history = Cache(d['chosen'], d['count'], (directory/(scene+'.cache')).read_bytes())
        output = decode(history, (directory/(scene+'.bin')).read_bytes())
        # 回放只发生在解码之后
        _, expected = sample(joint(scene, d['noise'][0]), d['count'], d['seed']+1)
        if output != expected:
            raise RuntimeError('与原始数据不一致')
        print(d['title'], len(output), '条逐字节一致，首条恢复为', format(output[0], '03b'))


if __name__ == '__main__':
    verify(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent/'results')
