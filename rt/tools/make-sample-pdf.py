# Craft RT: a small test PDF (2 pages of text, standard Helvetica) for the x86 runs and the device kits.
#   python -I make-sample-pdf.py <out.pdf>
import sys

pages = ['PdfCraft RT test page 1 of 2', 'PdfCraft RT test page 2 of 2']
objs = ['<< /Type /Catalog /Pages 2 0 R >>',
        '<< /Type /Pages /Kids [%s] /Count %d >>' % (' '.join('%d 0 R' % (4 + 2 * i) for i in range(len(pages))), len(pages)),
        '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
for i, text in enumerate(pages):
    body = 'BT /F1 28 Tf 72 720 Td (%s) Tj ET\nBT /F1 14 Tf 72 680 Td (Scroll, zoom, select this text.) Tj ET' % text
    objs.append('<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> >> '
                '/Contents %d 0 R >>' % (5 + 2 * i))
    objs.append('<< /Length %d >>\nstream\n%s\nendstream' % (len(body), body))
out = bytearray(b'%PDF-1.4\n')
offsets = []
for n, o in enumerate(objs, 1):
    offsets.append(len(out))
    out += ('%d 0 obj\n%s\nendobj\n' % (n, o)).encode('latin-1')
xref = len(out)
out += ('xref\n0 %d\n0000000000 65535 f \n' % (len(objs) + 1)).encode()
for off in offsets:
    out += ('%010d 00000 n \n' % off).encode()
out += ('trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(objs) + 1, xref)).encode()
open(sys.argv[1], 'wb').write(bytes(out))
print('%s: %d bytes' % (sys.argv[1], len(out)))
