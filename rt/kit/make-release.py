# Craft RT: the release folder of one app: its Setup, the portable zip (the Setup's package folder + portable.txt,
# in a folder named like the app) and SHA256SUMS.txt for both. RELEASE-NOTES.md and PUBLISH.md are written by hand.
#   python -I make-release.py <pdfcraft|photocraft> <package dir> <Setup.exe> <out dir (new)> [--check-kit <kit app dir>]
# --check-kit: the app folder of the kit that was tested; every package file must be the same there, byte for byte.
import argparse, hashlib, os, re, shutil, sys, zipfile

ROOT = os.environ.get('CRAFTRT_ROOT', r'F:\craft-rt')
APPS = {'pdfcraft': ('PdfCraft RT', 'PdfCraft-RT'), 'photocraft': ('PhotoCraft RT', 'PhotoCraft-RT')}


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def files(top):
    return sorted(os.path.relpath(os.path.join(r, n), top) for r, _, ns in os.walk(top) for n in ns)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('app', choices=sorted(APPS))
    ap.add_argument('package')
    ap.add_argument('setup')
    ap.add_argument('out')
    ap.add_argument('--check-kit')
    a = ap.parse_args()
    name, stem = APPS[a.app]
    m = re.match(re.escape(stem) + r'-Setup-([0-9.]+)-arm32\.exe$', os.path.basename(a.setup))
    if not m:
        sys.exit('not a %s Setup name: %s' % (stem, a.setup))
    version = m.group(1)
    if os.path.exists(a.out):
        sys.exit(a.out + ' exists already')
    pkg = files(a.package)
    if a.check_kit:
        for f in pkg:
            if sha256(os.path.join(a.package, f)) != sha256(os.path.join(a.check_kit, f)):
                sys.exit('%s differs from the tested kit (%s)' % (f, a.check_kit))
        print('package = tested kit: %d files' % len(pkg))
    portable = os.path.join(ROOT, 'src', a.app, 'packaging', 'windows', 'portable.txt')
    os.makedirs(a.out)
    setup = os.path.join(a.out, os.path.basename(a.setup))
    shutil.copy2(a.setup, setup)
    zpath = os.path.join(a.out, '%s-%s-arm32-portable.zip' % (stem, version))
    with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in pkg:
            z.write(os.path.join(a.package, f), (name + '/' + f).replace('\\', '/'))
        z.write(portable, name + '/portable.txt')
    with zipfile.ZipFile(zpath) as z:
        bad = z.testzip()
        if bad:
            sys.exit('zip check failed at ' + bad)
        print('zip: %d entries' % len(z.namelist()))
    with open(os.path.join(a.out, 'SHA256SUMS.txt'), 'w', encoding='ascii', newline='\n') as f:
        for p in (setup, zpath):
            f.write('%s  %s\n' % (sha256(p), os.path.basename(p)))
    for p in (setup, zpath):
        print('%s %d bytes sha256 %s' % (os.path.basename(p), os.path.getsize(p), sha256(p)))


if __name__ == '__main__':
    main()
