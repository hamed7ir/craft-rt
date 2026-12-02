# Craft RT: FigCraft RT check on this server through its control channel (docs/control-protocol.md): the session
# token comes from FIGCRAFT_CONTROL_TOKEN (a harness's own, at least 32 characters), settings in work\
# (FIGCRAFT_CONFIG_DIR, APPDATA/LOCALAPPDATA: nothing on C:). Starts the x86 test build (OpenGL ES on ANGLE like
# ARM32), then: a new design file with a rectangle and an ellipse, a window screenshot (the renderer's readback: works
# while the RDP session is disconnected), the page rendered headlessly (figcraft-render on the CPU), a PNG export,
# saved as .figcraft, closed and opened again, quit.
#   python -I figcraft-check.py <app dir with figcraft.exe + ANGLE> <tag> [VAR=value ...]   (e.g. CRAFT_ANGLE=d3d11-9_3)
import base64, glob, json, os, secrets, socket, subprocess, sys, time

ROOT = r'F:\craft-rt'
app_dir, tag = sys.argv[1], sys.argv[2]
extra = dict(a.split('=', 1) for a in sys.argv[3:])
work = os.path.join(ROOT, 'work', 'x86-fig-' + tag)
shots = os.path.join(ROOT, 'work', 'shots')
roaming, local, docs, config = (os.path.join(work, n) for n in ('roaming', 'local', 'docs', 'config'))
for d in (shots, roaming, local, docs, config):
    os.makedirs(d, exist_ok=True)
stamp = time.strftime('%H%M%S')
port = 7900 + secrets.randbelow(80)
token = secrets.token_hex(24)          # 48 characters
env = dict(os.environ, APPDATA=roaming, LOCALAPPDATA=local, FIGCRAFT_CONFIG_DIR=config, FIGCRAFT_CONTROL_TOKEN=token,
           RUST_LOG='info', **extra)
stderr_log = os.path.join(work, 'stderr-%s.log' % stamp)
t0 = time.time()
proc = subprocess.Popen([os.path.join(app_dir, 'figcraft.exe'), '--control', str(port)], cwd=app_dir, env=env,
                        stderr=open(stderr_log, 'w', encoding='utf-8'))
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
    sock.sendall((json.dumps({'id': n[0], 'method': method, 'params': params or {}, 'token': token}) + '\n').encode())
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


def size(p):
    return os.path.getsize(p) if os.path.isfile(p) else '-'


def nodes():
    r = call('document.inspect')
    return r, json.dumps(r.get('result')).count('"type"')


time.sleep(2.0)
r = command('file.new', {'name': 'RT check'})
check(r.get('ok'), 'file.new: %s' % str(r)[:80])
r1 = command('shape.rectangle', {'x': 40, 'y': 40, 'width': 220, 'height': 140, 'name': 'Card'})
r2 = command('shape.ellipse', {'x': 300, 'y': 60, 'width': 150, 'height': 150, 'name': 'Dot'})
check(r1.get('ok') and r2.get('ok'), 'shape.rectangle + shape.ellipse: %s / %s' % (str(r1)[:60], str(r2)[:60]))
r, count = nodes()
check(r.get('ok') and count >= 2, 'document.inspect: %d typed nodes' % count)
shot = os.path.join(shots, 'fig-%s-window.png' % tag)
time.sleep(1.0)
r = call('ui.screenshot', {'path': shot})
wait_file(shot, 40)
check(r.get('ok') and os.path.isfile(shot), 'ui.screenshot -> %s (%s bytes): %s' % (shot, size(shot), str(r)[:80]))
render = os.path.join(shots, 'fig-%s-render.png' % tag)
r = call('ui.render', {'path': render})
wait_file(render, 40)
check(r.get('ok') and os.path.isfile(render), 'ui.render -> %s (%s bytes): %s' % (render, size(render), str(r)[:80]))
png = os.path.join(docs, 'export-%s.png' % stamp)
r = command('file.export', {'format': 'png', 'path': png})
data = (r.get('result') or {}).get('data') if isinstance(r.get('result'), dict) else None
if data and not os.path.isfile(png):
    open(png, 'wb').write(base64.b64decode(data))
wait_file(png, 40)
head = open(png, 'rb').read(8) if os.path.isfile(png) else b''
check(r.get('ok') and head.startswith(b'\x89PNG'), 'file.export PNG -> %s (%s bytes): %s' % (png, size(png), str(r)[:80]))
native = os.path.join(docs, 'check-%s.figcraft' % stamp)
r = command('file.saveAs', {'path': native})
wait_file(native)
check(r.get('ok') and os.path.isfile(native), 'file.saveAs %s (%s bytes): %s' % (native, size(native), str(r)[:80]))
r = command('file.close')
check(r.get('ok'), 'file.close: %s' % str(r)[:80])
r = command('file.open', {'path': native})
check(r.get('ok'), 'file.open check.figcraft: %s' % str(r)[:100])
time.sleep(1.0)
r, again = nodes()
check(r.get('ok') and again == count, 'the reopened file: %d typed nodes' % again)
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
for log in glob.glob(os.path.join(config, '**', '*.log'), recursive=True) + [stderr_log]:
    lines = open(log, encoding='utf-8', errors='replace').read().splitlines()
    print('  log %s: %d lines' % (log, len(lines)))
    for l in lines:
        if 'renderer' in l or 'ERROR' in l or 'panicked' in l or 'graphics' in l:
            print('    ' + l[:200])
print('\nRESULT: %s' % ('ALL OK' if not fails else '%d FAILED: %s' % (len(fails), '; '.join(fails))))
