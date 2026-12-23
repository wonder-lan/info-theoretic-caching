"""三位状态的有限概率模型。真值表低位依次对应 000,001,...,111。"""
from math import fsum, log2, prod
from random import Random

STATES = range(8)
NAMES = {0: '无缓存', 240: '第一位', 204: '第二位', 170: '第三位',
         232: '多数决', 150: '奇偶校验', 254: '逻辑或'}
ORDER = list(dict.fromkeys([*list(NAMES)[1:], *range(256)]))
SCENES = {'uniform': '独立均匀', 'unequal': '稳定性不同',
          'sparse': '稀少异常', 'shared': '共同环境'}


def name(mask):
    if mask in NAMES:
        return NAMES[mask]
    if 255-mask in NAMES:
        return NAMES[255-mask]+'取反'
    return f'规则 {mask}'


def joint(scene, p=0.1):
    """按旧先验与翻转通道相乘，精确得到 P(x,y)，不进行模拟估计。"""
    if scene not in SCENES or not 0 <= p <= 0.5:
        raise ValueError('场景或噪声参数无效')
    rates = (.2, .1, .02) if scene == 'unequal' else (p,)*3

    def probability(x, probs):
        return prod(q if x & b else 1-q for b, q in zip((4, 2, 1), probs))

    def prior(x):
        if scene == 'shared':
            return (probability(x, (.1,)*3) + probability(x, (.9,)*3))/2
        return probability(x, (.1,)*3) if scene == 'sparse' else 1/8

    return [[prior(x)*probability(x ^ y, rates) for y in STATES] for x in STATES]


def sample(matrix, size, seed):
    if size < 1:
        raise ValueError('至少需要一条记录')
    draws = Random(seed).choices(range(64), weights=sum(matrix, []), k=size)
    return bytes(d >> 3 for d in draws), bytes(d & 7 for d in draws)


def histogram(old, new):
    if not old or len(old) != len(new):
        raise ValueError('训练对必须非空且成对')
    counts = [[0]*8 for _ in STATES]
    for x, y in zip(old, new):
        counts[x][y] += 1
    return counts


def fold(matrix, mask):
    rows = [[0]*8 for _ in range(2)]
    for x in STATES:
        row = rows[(mask >> x) & 1]
        for y in STATES:
            row[y] += matrix[x][y]
    return rows


def entropy(counts):
    total = fsum(counts)
    return -fsum(c/total*log2(c/total) for c in counts if c)


def evaluate(matrix):
    """训练计数与理论概率共用。并列时按 ORDER 排序，避免浮点抖动。"""
    marginal = fold(matrix, 0)[0]
    base, total = entropy(marginal), fsum(marginal)
    if not total:
        raise ValueError('分布为空')
    mi = {}
    for mask in ORDER:
        cond = fsum(fsum(row)*entropy(row) for row in fold(matrix, mask))/total
        mi[mask] = max(0., base-cond)
    best = max(mi.values())
    return base, mi, [m for m in ORDER if best-mi[m] <= 1e-12]
