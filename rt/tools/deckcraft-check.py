# Craft RT: DeckCraft RT check on this server through its control channel (docs/control-protocol.md; DeckCraft's has
# no key): starts the x86 test build (OpenGL ES on ANGLE like ARM32) with the sample presentation, APPDATA/LOCALAPPDATA
# in work\ (settings, recovery, dictionary: nothing on C:), then: a window screenshot (the renderer's readback: works
# while the RDP session is disconnected), slide 1 rendered headlessly (vello_cpu: the NEON-ported path on ARM32), the
# slide show started and shot, save as .pptx, open it again, quit.
#   python -I deckcraft-check.py <app dir with deckcraft.exe + ANGLE> <tag> [VAR=value ...]   (e.g. CRAFT_ANGLE=d3d11-9_3)
import glob, json, os, secrets, socket, subprocess, sys, time

ROOT = r'F:\craft-rt'
app_dir, tag = sys.argv[1], sys.argv[2]
extra = dict(a.split('=', 1) for a in sys.argv[3:])
work = os.path.join(ROOT, 'work', 'x86-deck-' + tag)
shots = os.path.join(ROOT, 'work', 'shots')
roaming, local, docs = (os.path.join(work, n) for n in ('roaming', 'local', 'docs'))
for d in (shots, roaming, local, docs):
    os.makedirs(d, exist_ok=True)
port = 7900 + secrets.randbelow(80)
env = dict(os.environ, APPDATA=roaming, LOCALAPPDATA=local, RUST_LOG='info', **extra)
t0 = time.time()
proc = subprocess.Popen([os.path.join(app_dir, 'deckcraft.exe'), '--control', str(port), '--sample'], cwd=app_dir, env=env)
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
    """ui.screenshot / ui.render to `path`, waiting for the file (a capture may finish after its reply) and trying
    again when it was refused while the document changed."""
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


time.sleep(2.0)                         # the sample opens in the app creator
r = call('document.inspect')
slides = (r.get('result') or {}).get('slides') or []
check(r.get('ok') and len(slides) >= 3, 'the sample presentation: %d slides' % len(slides))
shot = os.path.join(shots, 'deck-%s-window.png' % tag)
r = picture('ui.screenshot', shot)
check(r.get('ok') and os.path.isfile(shot), 'ui.screenshot -> %s (%s bytes): %s' % (shot, size(shot), str(r)[:80]))
slide = os.path.join(shots, 'deck-%s-slide1.png' % tag)
r = picture('ui.render', slide, {'slide': 0, 'scale': 1.0})
check(r.get('ok') and os.path.isfile(slide), 'ui.render slide 1 -> %s (%s bytes): %s' % (slide, size(slide), str(r)[:80]))
r = call('show.start', {'from': 0})
check(r.get('ok'), 'show.start: %s' % str(r)[:80])
show = os.path.join(shots, 'deck-%s-show.png' % tag)
r = picture('ui.screenshot', show)
check(r.get('ok') and os.path.isfile(show), 'slide show screenshot -> %s (%s bytes)' % (show, size(show)))
r = call('show.end')
check(r.get('ok'), 'show.end: %s' % str(r)[:80])
pptx = os.path.join(docs, 'check.pptx')
r = call('app.save', {'path': pptx})
check(r.get('ok') and os.path.isfile(pptx), 'app.save %s (%s bytes): %s' % (pptx, size(pptx), str(r)[:80]))
r = call('app.open', {'path': pptx})
check(r.get('ok'), 'app.open check.pptx: %s' % str(r)[:120])
r = call('document.inspect')
again = (r.get('result') or {}).get('slides') or []
check(r.get('ok') and len(again) == len(slides), 'the reopened presentation: %d slides' % len(again))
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
for log in glob.glob(os.path.join(roaming, 'DeckCraft RT', '**', '*.log'), recursive=True):
    lines = open(log, encoding='utf-8', errors='replace').read().splitlines()
    print('  log %s: %d lines' % (log, len(lines)))
    for l in lines:
        if 'renderer' in l or 'ERROR' in l or 'panicked' in l:
            print('    ' + l[:200])
print('\nRESULT: %s' % ('ALL OK' if not fails else '%d FAILED: %s' % (len(fails), '; '.join(fails))))
