# Craft RT: LightCraft RT check on this server through its control channel (docs/control-protocol.md; no key):
# starts the x86 test build (OpenGL ES on ANGLE like ARM32, GPU compute off: the CPU develop pipeline) with its demo
# library in memory (--demo), settings in work\ (LIGHTCRAFT_CONFIG_DIR, APPDATA/LOCALAPPDATA: nothing on C:), then:
# library info, a grid screenshot, the detail view with an exposure change, a photo rendered (the develop pipeline:
# the NEON-ported crates on ARM32), its screenshot, a JPEG export, quit.
#   python -I lightcraft-check.py <app dir with lightcraft.exe + ANGLE> <tag> [VAR=value ...]   (e.g. CRAFT_ANGLE=d3d11-9_3)
import glob, json, os, secrets, socket, subprocess, sys, time

ROOT = r'F:\craft-rt'
app_dir, tag = sys.argv[1], sys.argv[2]
extra = dict(a.split('=', 1) for a in sys.argv[3:])
work = os.path.join(ROOT, 'work', 'x86-light-' + tag)
shots = os.path.join(ROOT, 'work', 'shots')
roaming, local, docs, config = (os.path.join(work, n) for n in ('roaming', 'local', 'docs', 'config'))
for d in (shots, roaming, local, docs, config):
    os.makedirs(d, exist_ok=True)
stamp = time.strftime('%H%M%S')
port = 7900 + secrets.randbelow(80)
env = dict(os.environ, APPDATA=roaming, LOCALAPPDATA=local, LIGHTCRAFT_CONFIG_DIR=config, RUST_LOG='info', **extra)
t0 = time.time()
# --demo writes no log file (an in-memory session): its log goes to standard error, kept here
stderr_log = os.path.join(work, 'stderr-%s.log' % stamp)
proc = subprocess.Popen([os.path.join(app_dir, 'lightcraft.exe'), '--control', str(port), '--demo'], cwd=app_dir, env=env,
                        stderr=open(stderr_log, 'w', encoding='utf-8'))
fails = []


def check(ok, what):
    print(('  ok    ' if ok else '  FAIL  ') + what, flush=True)
    if not ok:
        fails.append(what)


sock = None
for _ in range(180):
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


def wait_file(path, tries=120):
    for _ in range(tries):
        if os.path.isfile(path) and os.path.getsize(path) > 0:
            return True
        time.sleep(0.25)
    return False


def size(p):
    return os.path.getsize(p) if os.path.isfile(p) else '-'


time.sleep(3.0)                         # the demo library is made while the app starts
r = command('library.info')
photos = (r.get('result') or {}).get('photos', -1)
check(r.get('ok') and isinstance(photos, int) and photos >= 1, 'the demo library: %s photos' % photos)
shot = os.path.join(shots, 'light-%s-grid.png' % tag)
r = call('ui.screenshot', {'path': shot})
wait_file(shot, 40)
check(r.get('ok') and os.path.isfile(shot), 'ui.screenshot grid -> %s (%s bytes): %s' % (shot, size(shot), str(r)[:80]))
r = command('library.selectAll')
check(r.get('ok'), 'library.selectAll: %s' % str(r)[:80])
r = call('ui.set', {'view': 'detail'})
check(r.get('ok'), 'ui.set view detail: %s' % str(r)[:60])
time.sleep(1.0)
r = command('develop.set', {'control': 'light.exposure', 'value': 0.7})
check(r.get('ok'), 'develop.set exposure +0.7: %s' % str(r)[:100])
render = os.path.join(shots, 'light-%s-render.png' % tag)
r = call('ui.render', {'size': 1024, 'path': render})
wait_file(render)
check(r.get('ok') and os.path.isfile(render), 'ui.render the photo (CPU develop) -> %s (%s bytes): %s' % (render, size(render), str(r)[:80]))
time.sleep(1.5)
shot = os.path.join(shots, 'light-%s-detail.png' % tag)
r = call('ui.screenshot', {'path': shot})
wait_file(shot, 60)
check(r.get('ok') and os.path.isfile(shot), 'ui.screenshot detail -> %s (%s bytes): %s' % (shot, size(shot), str(r)[:80]))
# `dir`, never `path` alone: with several photos selected `path` is ignored and the export goes to the default
# Pictures\LightCraft Exports (on C:, through the shell's known folder, not the environment)
out = os.path.join(docs, 'export-%s' % stamp)
os.makedirs(out, exist_ok=True)
r = command('app.export', {'dir': out, 'shortEdge': 800, 'format': 'jpg'})
files = [f.get('path', '') for f in ((r.get('result') or {}).get('files') or [])]
inside = [f for f in files if os.path.normcase(os.path.abspath(f)).startswith(os.path.normcase(out))]
for f in inside:
    wait_file(f)
jpegs = [f for f in inside if os.path.isfile(f) and open(f, 'rb').read(2) == b'\xff\xd8']
check(r.get('ok') and files and len(jpegs) == len(files), 'app.export -> %d JPEGs in %s (%d reported, %d outside it)'
      % (len(jpegs), out, len(files), len(files) - len(inside)))
if len(jpegs) != len(files) or not files:
    print('  app.export reply: ' + json.dumps(r)[:700])
try:
    call('app.quit')
except (OSError, ValueError):
    pass
try:
    code = proc.wait(60)
except subprocess.TimeoutExpired:
    proc.kill()                          # our own child, by its handle
    code = 'killed after 60 s'
check(code == 0, 'exit code %s' % code)
for log in glob.glob(os.path.join(config, '**', '*.log'), recursive=True) + [stderr_log]:
    lines = open(log, encoding='utf-8', errors='replace').read().splitlines()
    print('  log %s: %d lines' % (log, len(lines)))
    for l in lines:
        if 'renderer' in l or 'ERROR' in l or 'panicked' in l or 'gpu' in l.lower():
            print('    ' + l[:200])
print('\nRESULT: %s' % ('ALL OK' if not fails else '%d FAILED: %s' % (len(fails), '; '.join(fails))))
