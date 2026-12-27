"""Do the tables that `walter info MODEL` lists fill the file exactly, with no gap or overlap?   python3 check-tables.py WALTER MODEL"""
import json, math, os, subprocess, sys
BYTES = {0: (1, 4), 12: (256, 144), 30: (1, 2)}  # kind: numbers per block, bytes per block. Kind 0 is plain 32-bit, kind 12 the 4-bit form, kind 30 plain 16-bit
out = subprocess.run([sys.argv[1], "info", sys.argv[2]], capture_output=True, check=True).stdout.decode(errors="replace").splitlines()
data, at, total = int(out[0].split()[5]), 0, 0
for line in out[-int(out[0].split()[3]):]:
    name, rest = line.rsplit(" kind ", 1); kind, start = int(rest.split()[0]), int(rest.split()[2])
    count = math.prod(json.loads(name[name.rindex("["):])); block, size = BYTES[kind]
    assert start == at and count % block == 0, line
    at = (at + count // block * size + 31) // 32 * 32; total += count
assert data + at == os.path.getsize(sys.argv[2]), (data + at, os.path.getsize(sys.argv[2]))
print("the tables fill the file exactly:", total, "numbers")
