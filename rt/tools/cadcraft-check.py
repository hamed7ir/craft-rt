# Craft RT: CADCraft RT check on this server through its control channel (docs/control-protocol.md: every request
# carries the session token from %LOCALAPPDATA%\cadcraft-control-<port>.token): starts the x86 test build (OpenGL ES
# on ANGLE like ARM32; the canvas on its CPU path) with the sample drawing (--sample, --new-window), settings in work\
# (CADCRAFT_CONFIG_DIR, APPDATA/LOCALAPPDATA: nothing on C:), then: a window screenshot (the renderer's readback:
# works while the RDP session is disconnected), a headless render, two entities drawn at the command line, saved as
# DXF and DWG, the DXF opened again, quit.
#   python -I cadcraft-check.py <app dir with cadcraft.exe + ANGLE> <tag> [VAR=value ...]   (e.g. CRAFT_ANGLE=d3d11-9_3)
import glob, json, os, secrets, socket, subprocess, sys, time

ROOT = r'F:\craft-rt'
app_dir, tag = sys.argv[1], sys.argv[2]
extra = dict(a.split('=', 1) for a in sys.argv[3:])
work = os.path.join(ROOT, 'work', 'x86-cad-' + tag)
shots = os.path.join(ROOT, 'work', 'shots')
roaming, local, docs, config = (os.path.join(work, n) for n in ('roaming', 'local', 'docs', 'config'))
for d in (shots, roaming, local, docs, config):
    os.makedirs(d, exist_ok=True)
stamp = time.strftime('%H%M%S')         # a rerun writes new files: no overwrite questions
port = 7900 + secrets.randbelow(80)
env = dict(os.environ, APPDATA=roaming, LOCALAPPDATA=local, CADCRAFT_CONFIG_DIR=config, RUST_LOG='info', **extra)
t0 = time.time()
proc = subprocess.Popen([os.path.join(app_dir, 'cadcraft.exe'), '--control', str(port), '--sample', '--new-window'],
                        cwd=app_dir, env=env)
fails = []


def check(ok, what):
    print(('  ok    ' if ok else '  FAIL  ') + what, flush=True)
    if not ok:
        fails.append(what)


token_file = os.path.join(local, 'cadcraft-control-%d.token' % port)
sock, token = None, None
for _ in range(120):
    if proc.poll() is not None:
        break
    if token is None and os.path.isfile(token_file) and os.path.getsize(token_file) > 0:
        token = open(token_file, encoding='utf-8').read().strip()
    if token:
        try:
            sock = socket.create_connection(('127.0.0.1', port), timeout=2)
            break
        except OSError:
            pass
    time.sleep(0.5)
check(sock is not None, 'control port %d up with its token after %.1f s (exit code %s)' % (port, time.time() - t0, proc.poll()))
if sock is None:
    sys.exit(1)
sock.settimeout(120)
rf = sock.makefile('r', encoding='utf-8')
n = [0]


def call(method, params=None):
    n[0] += 1
    sock.sendall((json.dumps({'id': n[0], 'method': method, 'params': params or {}, 'token': token}) + '\n').encode())
    while True:
        r = json.loads(rf.readline())
        if r.get('id') == n[0]:
            return r


def wait_file(path, tries=80):
    for _ in range(tries):
        if os.path.isfile(path) and os.path.getsize(path) > 0:
            return True
        time.sleep(0.25)
    return False


def picture(method, path, params=None):
    r = None
    for _ in range(3):
        time.sleep(1.0)
        r = call(method, dict(params or {}, path=path))
        if not r.get('ok') and 'stale' in str(r.get('error', '')):
            continue
        if r.get('ok'):
            wait_file(path, 40)
        return r
    return r


def size(p):
    return os.path.getsize(p) if os.path.isfile(p) else '-'


def entities():
    r = call('drawing.inspect')
    res = r.get('result') or {}
    counts = res.get('counts') if isinstance(res.get('counts'), dict) else {}
    for v in (counts.get('entities'), res.get('entityCount'), res.get('entities')):
        if isinstance(v, int):
            return r, v
        if isinstance(v, list):
            return r, len(v)
    return r, -1


print('  ' + str(call('ping'))[:60])
time.sleep(2.0)                         # the sample drawing opens while the app starts
r, count = entities()
check(r.get('ok') and count >= 1, 'the sample drawing: %d entities' % count)
if count < 1:
    print('  drawing.inspect: ' + json.dumps(r.get('result'))[:400])
shot = os.path.join(shots, 'cad-%s-window.png' % tag)
r = picture('ui.screenshot', shot)
check(r.get('ok') and os.path.isfile(shot), 'ui.screenshot -> %s (%s bytes): %s' % (shot, size(shot), str(r)[:80]))
render = os.path.join(shots, 'cad-%s-render.png' % tag)
r = picture('ui.render', render, {'width': 1200, 'height': 800})
check(r.get('ok') and os.path.isfile(render), 'ui.render -> %s (%s bytes): %s' % (render, size(render), str(r)[:80]))
sample = os.path.join(docs, 'sample-%s.dxf' % stamp)    # the sample as it is (the kit's sample.dxf)
r = call('app.save', {'path': sample})
wait_file(sample)
check(r.get('ok') and os.path.isfile(sample), 'app.save the sample as DXF (%s bytes): %s' % (size(sample), str(r)[:60]))
r1 = call('cmdline.input', {'text': 'circle 0,0 25'})
r2 = call('cmdline.input', {'text': 'line -40,-40 40,40 '})
call('cmdline.key', {'key': 'escape'})
time.sleep(0.5)
r, after = entities()
check(r1.get('ok') and r2.get('ok') and after >= count + 2, 'circle + line at the command line: %d -> %d entities (%s)'
      % (count, after, str(r2.get('result', r2.get('error')))[:80]))
dxf = os.path.join(docs, 'check-%s.dxf' % stamp)
r = call('app.save', {'path': dxf})
wait_file(dxf)
check(r.get('ok') and os.path.isfile(dxf), 'app.save DXF %s (%s bytes): %s' % (dxf, size(dxf), str(r)[:80]))
dwg = os.path.join(docs, 'check-%s.dwg' % stamp)
r = call('app.save', {'path': dwg})
wait_file(dwg)
check(r.get('ok') and os.path.isfile(dwg), 'app.save DWG %s (%s bytes): %s' % (dwg, size(dwg), str(r)[:80]))
r = call('app.open', {'path': dxf})
check(r.get('ok'), 'app.open the DXF: %s' % str(r)[:120])
time.sleep(1.5)
r, again = entities()
check(r.get('ok') and again == after, 'the reopened DXF: %d entities' % again)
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
