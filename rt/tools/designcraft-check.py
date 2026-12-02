# Craft RT: DesignCraft RT check on this server through its control channel (docs/control-protocol.md; no key):
# starts the x86 test build (OpenGL ES on ANGLE like ARM32) with its sample magazine (--sample), settings in work\
# (DESIGNCRAFT_CONFIG_DIR, APPDATA/LOCALAPPDATA: nothing on C:), then: a window screenshot (the renderer's readback:
# works while the RDP session is disconnected), a page rendered headlessly (vello_cpu: the NEON-ported path on
# ARM32), the document exported as PDF, saved as .designcraft, closed and opened again, quit.
#   python -I designcraft-check.py <app dir with designcraft.exe + ANGLE> <tag> [VAR=value ...]   (e.g. CRAFT_ANGLE=d3d11-9_3)
import glob, json, os, secrets, socket, subprocess, sys, time

ROOT = r'F:\craft-rt'
app_dir, tag = sys.argv[1], sys.argv[2]
extra = dict(a.split('=', 1) for a in sys.argv[3:])
work = os.path.join(ROOT, 'work', 'x86-design-' + tag)
shots = os.path.join(ROOT, 'work', 'shots')
roaming, local, docs, config = (os.path.join(work, n) for n in ('roaming', 'local', 'docs', 'config'))
for d in (shots, roaming, local, docs, config):
    os.makedirs(d, exist_ok=True)
stamp = time.strftime('%H%M%S')         # a rerun writes new files: no overwrite questions
port = 7900 + secrets.randbelow(80)
env = dict(os.environ, APPDATA=roaming, LOCALAPPDATA=local, DESIGNCRAFT_CONFIG_DIR=config, RUST_LOG='info', **extra)
t0 = time.time()
proc = subprocess.Popen([os.path.join(app_dir, 'designcraft.exe'), '--control', str(port), '--sample'], cwd=app_dir, env=env)
fails = []


def check(ok, what):
    print(('  ok    ' if ok else '  FAIL  ') + what, flush=True)
    if not ok:
        fails.append(what)


sock = None
for _ in range(120):
    if proc.poll() is not None:
        break
    try:
        sock = socket.create_connection(('127.0.0.1', port), timeout=2)
        break
    except OSError:
        time.sleep(0.5)
check(sock is not None, 'control port %d up after %.1f s (exit code %s)' % (port, time.time() - t0, proc.poll()))
if sock is None:
    sys.exit(1)
sock.settimeout(120)
rf = sock.makefile('r', encoding='utf-8')
n = [0]


def call(method, params=None):
    n[0] += 1
    sock.sendall((json.dumps({'id': n[0], 'method': method, 'params': params or {}}) + '\n').encode())
    while True:
        r = json.loads(rf.readline())
        if r.get('id') == n[0]:
            return r


def command(name, params=None):
    return call('engine.execute', {'command': name, 'params': params or {}})


def wait_file(path, tries=80):
    for _ in range(tries):
        if os.path.isfile(path) and os.path.getsize(path) > 0:
            return True
        time.sleep(0.25)
    return False


def picture(method, path, params=None):
    """ui.screenshot / ui.render to `path`, waiting for the file and retrying while the document changes."""
    r = None
    for _ in range(3):
        time.sleep(1.0)
        r = call(method, dict(params or {}, path=path))
        if not r.get('ok'):
            if 'changed' in str(r.get('error', '')):
                continue
            return r
        wait_file(path, 40)
        return r
    return r


def size(p):
    return os.path.getsize(p) if os.path.isfile(p) else '-'


def pages():
    r = call('document.inspect')
    p = (r.get('result') or {}).get('pageCount')     # document.inspect: pageCount, and pages inside each spread
    return r, (p if isinstance(p, int) else -1)


time.sleep(3.0)                         # the sample magazine opens while the app starts
r, count = pages()
check(r.get('ok') and count >= 1, 'the sample magazine: %s pages' % count)
shot = os.path.join(shots, 'design-%s-window.png' % tag)
r = picture('ui.screenshot', shot)
check(r.get('ok') and os.path.isfile(shot), 'ui.screenshot -> %s (%s bytes): %s' % (shot, size(shot), str(r)[:80]))
page = os.path.join(shots, 'design-%s-page.png' % tag)
r = picture('ui.render', page, {'page': 0, 'scale': 1.0})
check(r.get('ok') and os.path.isfile(page), 'ui.render page 1 -> %s (%s bytes): %s' % (page, size(page), str(r)[:80]))
pdf = os.path.join(docs, 'check-%s.pdf' % stamp)
r = command('file.exportPdf', {'path': pdf})
wait_file(pdf)
head = open(pdf, 'rb').read(5) if os.path.isfile(pdf) else b''
check(r.get('ok') and head == b'%PDF-', 'file.exportPdf -> %s (%s bytes, %r): %s' % (pdf, size(pdf), head, str(r)[:80]))
native = os.path.join(docs, 'check-%s.designcraft' % stamp)
r = call('app.save', {'path': native})
wait_file(native)
time.sleep(0.5)
check(r.get('ok') and os.path.isfile(native), 'app.save %s (%s bytes): %s' % (native, size(native), str(r)[:80]))
r = command('file.close')
check(r.get('ok'), 'file.close: %s' % str(r)[:100])
r = call('app.open', {'path': native})
check(r.get('ok'), 'app.open check.designcraft: %s' % str(r)[:120])
time.sleep(1.5)
r, again = pages()
check(r.get('ok') and again == count and again >= 1, 'the reopened document: %s pages' % again)
try:
    call('app.quit')
except (OSError, ValueError):
    pass
try:
    code = proc.wait(30)
except subprocess.TimeoutExpired:
    proc.kill()                          # our own child, by its handle
    code = 'killed after 30 s'
check(code == 0, 'exit code %s' % code)
for log in glob.glob(os.path.join(config, '**', '*.log'), recursive=True):
    lines = open(log, encoding='utf-8', errors='replace').read().splitlines()
    print('  log %s: %d lines' % (log, len(lines)))
    for l in lines:
        if 'renderer' in l or 'ERROR' in l or 'panicked' in l:
            print('    ' + l[:200])
print('\nRESULT: %s' % ('ALL OK' if not fails else '%d FAILED: %s' % (len(fails), '; '.join(fails))))
