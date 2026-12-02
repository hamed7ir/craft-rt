# Craft RT: a small test picture (PNG, 640x400, RGB gradient with a grid) for PhotoCraft's x86 runs and kits.
#   python -I make-sample-png.py <out.png>
import struct, sys, zlib

W, H = 640, 400
rows = bytearray()
for y in range(H):
    rows.append(0)                                   # filter: none
    for x in range(W):
        grid = (x % 80 == 0) or (y % 80 == 0)
        r, g, b = (255, 255, 255) if grid else (x * 255 // W, y * 255 // H, 160)
        rows += bytes((r, g, b))


def chunk(kind, data):
    c = kind + data
    return struct.pack('>I', len(data)) + c + struct.pack('>I', zlib.crc32(c) & 0xffffffff)


png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)) \
      + chunk(b'IDAT', zlib.compress(bytes(rows), 9)) + chunk(b'IEND', b'')
open(sys.argv[1], 'wb').write(png)
print('%s: %d bytes' % (sys.argv[1], len(png)))
