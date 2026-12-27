"""Makes a small model file with one made-up 4-bit table, and works out three answers on its own.   python3 make-test-model.py FILE ROWS COLUMNS"""
import random, struct, sys
path, rows, cols = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); r = random.Random(7)
def text(s): return struct.pack("<Q", len(s)) + s.encode()
head = b"GGUF" + struct.pack("<IQQ", 3, 1, 1) + text("general.architecture") + struct.pack("<I", 8) + text("test") + text("t.weight") + struct.pack("<IQQIQ", 2, cols, rows, 12, 0)
blocks = b"".join(struct.pack("<ee", r.uniform(-.01, .01), r.uniform(0, .01)) + r.randbytes(140) for _ in range(rows * cols // 256))
open(path, "wb").write(head + b"\0" * (-len(head) % 32) + blocks)
x, seed = [], 1
for _ in range(cols): seed = (seed * 1664525 + 1013904223) % 2**32; x.append((seed >> 8) / 8388608 - 1)
for row in range(3):
    total = 0
    for b in range(cols // 256):
        k = blocks[(row * cols // 256 + b) * 144:][:144]; d, m = struct.unpack("<ee", k[:4]); s = k[4:16]
        for p in range(8):
            j = p % 4
            ls, lm = (s[j] & 63, s[j + 4] & 63) if p < 4 else (s[j + 8] & 15 | s[j] >> 6 << 4, s[j + 8] >> 4 | s[j + 4] >> 6 << 4)
            for i in range(32): total += (d * ls * (k[16 + p // 2 * 32 + i] >> p % 2 * 4 & 15) - m * lm) * x[b * 256 + p * 32 + i]
    print("python says row %d = %.6f" % (row, total))
