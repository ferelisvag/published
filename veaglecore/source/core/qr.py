"""Κωδικός QR από κείμενο, χωρίς βιβλιοθήκη. Έως 213 bytes: φτάνει για διευθύνσεις και για Wi-Fi."""
from .lang import T

# Για κάθε μέγεθος 1 έως 10, με διόρθωση λαθών M: (bytes διόρθωσης ανά ομάδα, [bytes δεδομένων κάθε ομάδας])
SIZES = [(10, [16]), (16, [28]), (26, [44]), (18, [32] * 2), (24, [43] * 2), (16, [27] * 4), (18, [31] * 4), (22, [38] * 2 + [39] * 2), (22, [36] * 3 + [37] * 2), (26, [43] * 4 + [44])]
ALIGN = [[], [6, 18], [6, 22], [6, 26], [6, 30], [6, 34], [6, 22, 38], [6, 24, 42], [6, 26, 46], [6, 28, 50]]
MASKS = [lambda y, x: (y + x) % 2, lambda y, x: y % 2, lambda y, x: x % 3, lambda y, x: (y + x) % 3, lambda y, x: (y // 2 + x // 3) % 2,
         lambda y, x: y * x % 2 + y * x % 3, lambda y, x: (y * x % 2 + y * x % 3) % 2, lambda y, x: ((y + x) % 2 + y * x % 3) % 2]
EXP, LOG = [0] * 512, [0] * 256
_x = 1
for _i in range(255):
    EXP[_i] = EXP[_i + 255] = _x
    LOG[_x] = _i
    _x = _x << 1 ^ (0x11D if _x & 128 else 0)


def correction(data, count):
    """Reed–Solomon: τα bytes που επιτρέπουν να διαβαστεί και λίγο χαλασμένος."""
    poly = [1]
    for i in range(count):
        poly = [a ^ (EXP[LOG[b] + i] if b else 0) for a, b in zip([*poly, 0], [0, *poly])]
    rest = [*data, *[0] * count]
    for i in range(len(data)):
        if rest[i]:
            for j, p in enumerate(poly):
                rest[i + j] ^= EXP[LOG[rest[i]] + LOG[p]] if j and p else 0
    return rest[len(data):]


def _code(value, length, poly, mask=0):
    rest = value << length
    for i in range(value.bit_length() + length - 1, length - 1, -1):
        if rest >> i & 1:
            rest ^= poly << i - length
    return (value << length | rest) ^ mask


def format_bits(mask):
    return _code(mask, 10, 0x537, 0x5412)  # διόρθωση M = 00


def version_bits(version):
    return _code(version, 12, 0x1F25)


def _penalty(grid):
    n, score = len(grid), 0
    for lines in (grid, list(zip(*grid))):
        for line in lines:
            run = 1
            for a, b in zip(line, [*line[1:], None]):
                if a == b:
                    run += 1
                else:
                    score += run - 2 if run >= 5 else 0
                    run = 1
            text = "".join(map(str, line))
            for bad in ("10111010000", "00001011101"):
                score += 40 * sum(text.startswith(bad, i) for i in range(n - 10))
    score += 3 * sum(grid[y][x] == grid[y][x + 1] == grid[y + 1][x] == grid[y + 1][x + 1] for y in range(n - 1) for x in range(n - 1))
    return score + 10 * int(abs(sum(map(sum, grid)) * 100 / n ** 2 - 50) // 5)


def matrix(text):
    """Γραμμές με 0 και 1, χωρίς το άσπρο περιθώριο."""
    data = text.encode()
    version = next((v for v, (_, groups) in enumerate(SIZES, 1) if len(data) + (2 if v < 10 else 3) <= sum(groups)), None)
    if not data or not version:
        raise ValueError(T("Το κείμενο δεν χωρά σε κωδικό QR"))
    count, groups = SIZES[version - 1]
    bits = "0100" + format(len(data), "08b" if version < 10 else "016b") + "".join(format(b, "08b") for b in data) + "0000"
    bits = bits[:sum(groups) * 8]
    bits += "0" * (-len(bits) % 8)
    words = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]
    words += [(236, 17)[i % 2] for i in range(sum(groups) - len(words))]
    blocks, at = [], 0
    for length in groups:
        blocks.append(words[at:at + length])
        at += length
    stream = [b[i] for i in range(max(groups)) for b in blocks if i < len(b)]
    extra = [correction(b, count) for b in blocks]
    stream += [e[i] for i in range(count) for e in extra]

    n = 17 + 4 * version
    grid, fixed = [[0] * n for _ in range(n)], [[False] * n for _ in range(n)]

    def put(y, x, value):
        if 0 <= y < n and 0 <= x < n:
            grid[y][x], fixed[y][x] = int(value), True
    for i in range(n):
        put(6, i, i % 2 == 0)
        put(i, 6, i % 2 == 0)
    for cy, cx in ((3, 3), (3, n - 4), (n - 4, 3)):
        for dy in range(-4, 5):
            for dx in range(-4, 5):
                put(cy + dy, cx + dx, max(abs(dy), abs(dx)) not in (2, 4))
    spots = ALIGN[version - 1]
    for cy in spots:
        for cx in spots:
            if (cy, cx) not in ((6, 6), (6, n - 7), (n - 7, 6)):
                for dy in range(-2, 3):
                    for dx in range(-2, 3):
                        put(cy + dy, cx + dx, max(abs(dy), abs(dx)) != 1)

    def marks(mask):
        value = format_bits(mask)
        for i in range(15):
            bit = value >> i & 1
            put(i if i < 6 else i + 1 if i < 8 else n - 15 + i, 8, bit)
            put(8, n - 1 - i if i < 8 else 15 - i if i < 9 else 14 - i, bit)
        put(n - 8, 8, 1)
    marks(0)
    if version >= 7:
        value = version_bits(version)
        for i in range(18):
            put(i // 3, n - 11 + i % 3, value >> i & 1)
            put(n - 11 + i % 3, i // 3, value >> i & 1)
    flow = iter("".join(format(w, "08b") for w in stream))
    right, up = n - 1, True
    while right > 0:
        right -= right == 6
        for y in range(n - 1, -1, -1) if up else range(n):
            for x in (right, right - 1):
                if not fixed[y][x]:
                    grid[y][x] = int(next(flow, "0"))
        right, up = right - 2, not up
    plain, best = grid, None
    for mask, rule in enumerate(MASKS):
        grid = [[v ^ (not fixed[y][x] and rule(y, x) == 0) for x, v in enumerate(row)] for y, row in enumerate(plain)]
        marks(mask)
        grid = [[int(v) for v in row] for row in grid]
        score = _penalty(grid)
        if best is None or score < best[0]:
            best = (score, grid)
    return best[1]
