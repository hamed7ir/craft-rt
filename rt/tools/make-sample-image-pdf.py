# Craft RT: a test PDF whose pages are pictures (like scans or photo documents), for the device kits: the PDF renderer
# (hayro) scales embedded images with pic-scale, the NEON port being tested. Page 1: a 2400x1800 picture drawn at
# page width (scaled down at most zooms); page 2: a 300x200 picture drawn large (scaled up); page 3: both, rotated
# a little. The pictures have gradients, 1-px lines and 1-px checker patches, where bad resampling shows.
#   python -I make-sample-image-pdf.py <out.pdf>
import sys, zlib


def picture(w, h, seed):
    rows = bytearray()
    x0 = seed * 37
    for y in range(h):
        rows += bytes()
        for x in range(w):
            if (x // 64 + y // 64) % 7 == 3 and (x + y) % 2 == 0:
                r = g = b = 255
            elif (x // 64 + y // 64) % 7 == 3:
                r = g = b = 0
            elif x % 100 == 0 or y % 100 == 0:
                r = g = b = 250
            else:
                r, g, b = (x + x0) * 255 // w % 256, y * 255 // h, (x ^ y) & 255
            rows += bytes((r, g, b))
    return bytes(rows)


def image_obj(w, h, seed):
    data = zlib.compress(picture(w, h, seed), 6)
    head = '<< /Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace /DeviceRGB /BitsPerComponent 8 ' \
           '/Filter /FlateDecode /Length %d >>\nstream\n' % (w, h, len(data))
    return head.encode() + data + b'\nendstream'


def stream_obj(text):
    b = text.encode()
    return b'<< /Length %d >>\nstream\n' % len(b) + b + b'\nendstream'


big = image_obj(2400, 1800, 1)
small = image_obj(300, 200, 2)
# objects: 1 catalog, 2 pages, 3 font, 4 big image, 5 small image, then per page: page, contents
pages = [
    'q 540 0 0 405 36 330 cm /Big Do Q BT /F1 14 Tf 36 300 Td (2400x1800 picture at page width: scaled down) Tj ET',
    'q 540 0 0 360 36 360 cm /Small Do Q BT /F1 14 Tf 36 330 Td (300x200 picture drawn large: scaled up) Tj ET',
    'q 0.985 0.17 -0.17 0.985 120 380 cm 300 0 0 225 0 0 cm /Big Do Q '
    'q 0.985 -0.17 0.17 0.985 300 120 cm 240 0 0 160 0 0 cm /Small Do Q BT /F1 14 Tf 36 60 Td (both, rotated) Tj ET',
]
objs = [b'<< /Type /Catalog /Pages 2 0 R >>',
        ('<< /Type /Pages /Kids [%s] /Count %d >>' % (' '.join('%d 0 R' % (6 + 2 * i) for i in range(len(pages))),
                                                       len(pages))).encode(),
        b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>', big, small]
for i, content in enumerate(pages):
    objs.append(('<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> '
                 '/XObject << /Big 4 0 R /Small 5 0 R >> >> /Contents %d 0 R >>' % (7 + 2 * i)).encode())
    objs.append(stream_obj(content))
out = bytearray(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n')
offsets = []
for n, o in enumerate(objs, 1):
    offsets.append(len(out))
    out += b'%d 0 obj\n' % n + o + b'\nendobj\n'
xref = len(out)
out += b'xref\n0 %d\n0000000000 65535 f \n' % (len(objs) + 1)
for off in offsets:
    out += b'%010d 00000 n \n' % off
out += b'trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(objs) + 1, xref)
with open(sys.argv[1], 'wb') as f:
    f.write(out)
print(sys.argv[1], len(out))
