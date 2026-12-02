# Craft RT: VectorCraft RT check on this server through its control channel (docs/control-protocol.md; no key):
# writes a small test drawing (SVG: shapes, a gradient, text), starts the x86 test build (OpenGL ES on ANGLE like
# ARM32) with it, APPDATA/LOCALAPPDATA in work\ (nothing on C:), then: a window screenshot (the renderer's readback:
# works while the RDP session is disconnected), the artboard rendered headlessly (vello_cpu: the NEON-ported path on
# ARM32), save as .vectorcraft, open it again, quit.
#   python -I vectorcraft-check.py <app dir with vectorcraft.exe + ANGLE> <tag> [VAR=value ...]   (e.g. CRAFT_ANGLE=d3d11-9_3)
import glob, json, os, secrets, socket, subprocess, sys, time

ROOT = r'F:\craft-rt'
app_dir, tag = sys.argv[1], sys.argv[2]
extra = dict(a.split('=', 1) for a in sys.argv[3:])
work = os.path.join(ROOT, 'work', 'x86-vector-' + tag)
shots = os.path.join(ROOT, 'work', 'shots')
roaming, local, docs = (os.path.join(work, n) for n in ('roaming', 'local', 'docs'))
for d in (shots, roaming, local, docs):
    os.makedirs(d, exist_ok=True)
svg = os.path.join(docs, 'test.svg')
with open(svg, 'w', encoding='utf-8', newline='\n') as f:
    f.write('''<svg xmlns="http://www.w3.org/2000/svg" width="400" height="300" viewBox="0 0 400 300">
  <defs><linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="#3a6df0"/><stop offset="1" stop-color="#f06a2a"/></linearGradient></defs>
  <rect x="20" y="20" width="360" height="260" rx="24" fill="url(#g)"/>
  <circle cx="120" cy="150" r="70" fill="#ffffff" fill-opacity="0.8" stroke="#1d1d1d" stroke-width="6"/>
  <path d="M220 220 L300 80 L370 220 Z" fill="#1d9b55"/>
  <text x="40" y="270" font-family="sans-serif" font-size="28" fill="#ffffff">VectorCraft RT</text>
</svg>
''')
port = 7900 + secrets.randbelow(80)
env = dict(os.environ, APPDATA=roaming, LOCALAPPDATA=local, RUST_LOG='info', **extra)
t0 = time.time()
proc = subprocess.Popen([os.path.join(app_dir, 'vectorcraft.exe'), '--control', str(port), '--new-instance', svg], cwd=app_dir, env=env)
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
sock.settimeout(60)
rf = sock.makefile('r', encoding='utf-8')
n = [0]


def call(method, params=None):
    n[0] += 1
    sock.sendall((json.dumps({'id': n[0], 'method': method, 'params': params or {}}) + '\n').encode())
    while True:
        r = json.loads(rf.readline())
        if r.get('id') == n[0]:
            return r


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
        for _ in range(40):
            if os.path.isfile(path) and os.path.getsize(path) > 0:
                return r
            time.sleep(0.25)
    return r


def size(p):
    return os.path.getsize(p) if os.path.isfile(p) else '-'


def layers(r):
    """How many objects document.inspect lists (its layer tree, counted loosely)."""
    return json.dumps(r.get('result')).count('"kind"')


time.sleep(2.0)                         # the drawing opens while the app starts
r = call('document.inspect', {'depth': 4})
count = layers(r)
check(r.get('ok') and count >= 4, 'the test drawing: %d objects in the layer tree' % count)
shot = os.path.join(shots, 'vector-%s-window.png' % tag)
r = picture('ui.screenshot', shot)
check(r.get('ok') and os.path.isfile(shot), 'ui.screenshot -> %s (%s bytes): %s' % (shot, size(shot), str(r)[:80]))
art = os.path.join(shots, 'vector-%s-artboard.png' % tag)
r = picture('ui.render', art, {'scale': 1.0})
check(r.get('ok') and os.path.isfile(art), 'ui.render artboard -> %s (%s bytes): %s' % (art, size(art), str(r)[:80]))
native = os.path.join(docs, 'check.vectorcraft')
r = call('app.save', {'path': native})
for _ in range(60):                     # VectorCraft saves in the background ("background": true): wait for the file
    if os.path.isfile(native) and os.path.getsize(native) > 0:
        break
    time.sleep(0.25)
time.sleep(0.5)
check(r.get('ok') and os.path.isfile(native), 'app.save %s (%s bytes): %s' % (native, size(native), str(r)[:80]))
r = call('app.open', {'path': native})
check(r.get('ok'), 'app.open check.vectorcraft: %s' % str(r)[:120])
time.sleep(1.0)
r = call('document.inspect', {'depth': 4})
check(r.get('ok') and layers(r) >= 4, 'the reopened drawing: %d objects' % layers(r))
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
for log in glob.glob(os.path.join(roaming, 'VectorCraft RT', '**', '*.log'), recursive=True):
    lines = open(log, encoding='utf-8', errors='replace').read().splitlines()
    print('  log %s: %d lines' % (log, len(lines)))
    for l in lines:
        if 'renderer' in l or 'ERROR' in l or 'panicked' in l:
            print('    ' + l[:200])
print('\nRESULT: %s' % ('ALL OK' if not fails else '%d FAILED: %s' % (len(fails), '; '.join(fails))))
