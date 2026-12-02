# Craft RT: a large test picture (PNG, 6000x4000 RGB) for PhotoCraft's GPU canvas: several tiles even at 4096, and
# fine detail where document coordinates are large, so tiling seams, sampling offsets and shader precision show up
# at high zoom. A gradient, 1-px white lines every 100 px, and 64x64 one-pixel checker patches in the four corners
# and the centre (pixel-exact: every pixel black or white, so any blur or shift is visible at 1600 %).
#   python -I make-sample-big.py <out.png> [width height]
import struct, sys, zlib

out = sys.argv[1]
W, H = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (6000, 4000)
P = 64
patches = [(0, 0), (W - P, 0), (0, H - P), (W - P, H - P), ((W - P) // 2, (H - P) // 2)]
rx = bytes(x * 255 // W for x in range(W))
bx = bytes(255 - x * 255 // W for x in range(W))
white = b'\xff\xff\xff'
check = [bytes(v for x in range(P) for v in ((255,) * 3 if (x + ph) % 2 == 0 else (0,) * 3)) for ph in (0, 1)]
raw = bytearray()
for y in range(H):
    row = bytearray(W * 3)
    if y % 100 == 0:
        row[:] = white * W
    else:
        row[0::3] = rx
        row[1::3] = bytes((y * 255 // H,)) * W
        row[2::3] = bx
        for x in range(0, W, 100):
            row[3 * x:3 * x + 3] = white
    for px, py in patches:
        if py <= y < py + P:
            row[3 * px:3 * (px + P)] = check[(y - py) % 2]
    raw.append(0)
    raw += row


def chunk(kind, data):
    c = kind + data
    return struct.pack('>I', len(data)) + c + struct.pack('>I', zlib.crc32(c) & 0xffffffff)


png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0))
png += chunk(b'IDAT', zlib.compress(bytes(raw), 6)) + chunk(b'IEND', b'')
with open(out, 'wb') as f:
    f.write(png)
print(out, W, H, len(png))
