"""32 位整数算术编码。每帧独立，解码器只依赖帧内容与事先打包的缓存。"""
from bisect import bisect_right
from dataclasses import dataclass
from itertools import accumulate
from struct import Struct
from zlib import crc32

HEADER = Struct('>BIII16I')
Q = 1 << 30
HALF, TOP = 2*Q, 4*Q-1
BIT = {240: 4, 204: 2, 170: 1}


@dataclass(frozen=True)
class Cache:
    mask: int
    count: int
    data: bytes

    def get(self, i):
        return (self.data[i >> 3] >> (7-i % 8)) & 1 if self.mask else 0


def cache(old, mask):
    if not old or not 0 <= mask <= 255 or max(old) > 7:
        raise ValueError('旧记录或掩码非法')
    bits = bytearray((len(old)+7)//8 if mask else 0)
    if mask:
        for i, x in enumerate(old):
            bits[i >> 3] |= ((mask >> x) & 1) << (7-i % 8)
    return Cache(mask, len(old), bytes(bits))


def tables(mask, freqs):
    # 坐标被替换为 XOR 标记。这是对符号空间的可逆置换，频数同步重排。
    result = []
    if len(freqs) != 16 or min(freqs) <= 0 or max(freqs) > Q:
        raise ValueError('无效频数')
    for s in (0, 1):
        flip = s*BIT.get(mask, 0)
        row = [freqs[s*8+(d ^ flip)] for d in range(8)]
        if sum(row) > Q:
            raise ValueError('频数总和超限')
        result.append((flip, [0, *accumulate(row)]))
    return result


def encode(hist, new, freqs):
    if len(new) != hist.count or not new or max(new) > 7:
        raise ValueError('新数据和缓存不匹配')
    models = tables(hist.mask, freqs)
    lo, hi, pending = 0, TOP, 0
    out = bytearray()  # 暂存每一个有效位，结束时按字节打包

    def emit(bit):
        nonlocal pending
        out.append(bit)
        if pending:
            out.extend(bytes([1-bit])*pending)
            pending = 0

    for i, y in enumerate(new):
        flip, c = models[hist.get(i)]
        d = y ^ flip
        span = hi-lo+1
        hi = lo + span*c[d+1]//c[-1]-1
        lo += span*c[d]//c[-1]
        # E1/E2 输出共同前缀；E3 推迟输出跨越中点的高位。
        while True:
            if hi < HALF:
                emit(0)
                offset = 0
            elif lo >= HALF:
                emit(1)
                offset = HALF
            elif Q <= lo and hi < 3*Q:
                pending += 1
                offset = Q
            else:
                break
            lo, hi = 2*(lo-offset), 2*(hi-offset)+1
    pending += 1
    emit(int(lo >= Q))
    size = len(out)
    body = bytearray((size+7)//8)
    for i, bit in enumerate(out):
        body[i >> 3] |= bit << (7-i % 8)
    return HEADER.pack(hist.mask, len(new), size, crc32(new), *freqs) + body


def decode(hist, frame):
    if len(frame) < HEADER.size:
        raise ValueError('帧头不完整')
    mask, n, size, check, *freqs = HEADER.unpack_from(frame)
    body = frame[HEADER.size:]
    if not n or (mask, n) != (hist.mask, hist.count):
        raise ValueError('缓存规则或长度不匹配')
    if size < 2 or len(body) != (size+7)//8 or body[-1] & ((1 << (-size % 8))-1):
        raise ValueError('载荷长度或填充错误')
    models = tables(mask, freqs)
    pos = 0

    def read():
        nonlocal pos
        i = pos
        pos += 1
        return (body[i >> 3] >> (7-i % 8)) & 1 if i < size else 0

    lo, hi, value = 0, TOP, 0
    for _ in range(32):
        value = 2*value+read()
    result = bytearray()
    for i in range(n):
        flip, c = models[hist.get(i)]
        span = hi-lo+1
        point = ((value-lo+1)*c[-1]-1)//span
        d = bisect_right(c, point)-1
        result.append(d ^ flip)
        hi = lo + span*c[d+1]//c[-1]-1
        lo += span*c[d]//c[-1]
        while True:
            if hi < HALF:
                offset = 0
            elif lo >= HALF:
                offset = HALF
            elif Q <= lo and hi < 3*Q:
                offset = Q
            else:
                break
            lo, hi = 2*(lo-offset), 2*(hi-offset)+1
            value = 2*(value-offset)+read()
    if crc32(result) != check:
        raise ValueError('恢复校验失败，请重新同步')
    return bytes(result)
