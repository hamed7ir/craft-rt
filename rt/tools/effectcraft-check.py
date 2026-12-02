# Craft RT: EffectCraft RT check on this server through its control channel (docs/control-protocol.md: loopback JSON
# lines, no token), settings and caches in work\ (APPDATA, LOCALAPPDATA, EC_PRESETS_DIR: nothing on C:). Starts the
# x86 test build (OpenGL ES on ANGLE like ARM32: frames composite on the CPU renderer) with its demo project
# (--demo), then: UI state, a window screenshot (the renderer's readback: works while the RDP session is
# disconnected), a comp frame rendered through the session, two seconds of playback, the project saved, closed and
# opened again, a small H.264 render through the render queue, quit.
#   python -I effectcraft-check.py <app dir with effectcraft.exe + ANGLE> <tag> [VAR=value ...]   (e.g. CRAFT_ANGLE=d3d11-9_3)
import glob, json, os, secrets, socket, subprocess, sys, time

ROOT = r'F:\craft-rt'
app_dir, tag = sys.argv[1], sys.argv[2]
extra = dict(a.split('=', 1) for a in sys.argv[3:])
work = os.path.join(ROOT, 'work', 'x86-effect-' + tag)
shots = os.path.join(ROOT, 'work', 'shots')
roaming, local, docs, presets = (os.path.join(work, n) for n in ('roaming', 'local', 'docs', 'presets'))
for d in (shots, roaming, local, docs, presets):
    os.makedirs(d, exist_ok=True)
stamp = time.strftime('%H%M%S')
port = 7980 + secrets.randbelow(80)
env = dict(os.environ, APPDATA=roaming, LOCALAPPDATA=local, EC_PRESETS_DIR=presets, RUST_LOG='info', **extra)
env.pop('EFFECTCRAFT_CONTROL_PORT', None)
stderr_log = os.path.join(work, 'stderr-%s.log' % stamp)
t0 = time.time()
proc = subprocess.Popen([os.path.join(app_dir, 'effectcraft.exe'), '--control', str(port), '--demo'],
                        cwd=app_dir, env=env, stderr=open(stderr_log, 'w', encoding='utf-8'))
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
sock.settimeout(300)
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


def wait_file(path, tries=240):
    last = -1
    for _ in range(tries):
        if os.path.isfile(path) and os.path.getsize(path) > 0 and os.path.getsize(path) == last:
            return True
        last = os.path.getsize(path) if os.path.isfile(path) else -1
        time.sleep(0.5)
    return os.path.isfile(path)


def size(p):
    return os.path.getsize(p) if os.path.isfile(p) else '-'


time.sleep(3.0)                         # the demo project opens while the app starts
r = call('ui.inspect')
res = r.get('result') or {}
check(r.get('ok'), 'ui.inspect: active comp %s, window %s' % (json.dumps(res.get('activeComp', res.get('active_comp')))[:80],
                                                             json.dumps(res.get('window', res.get('windowSize')))[:60]))
shot = os.path.join(shots, 'effect-%s-window.png' % tag)
r = call('ui.screenshot', {'path': shot})
wait_file(shot, 40)
check(r.get('ok') and os.path.isfile(shot), 'ui.screenshot -> %s (%s bytes): %s' % (shot, size(shot), str(r)[:80]))
frame = os.path.join(shots, 'effect-%s-frame.png' % tag)
t1 = time.time()
r = call('render.frame', {'time': 1.0, 'max_side': 640, 'path': frame})
check(r.get('ok') and os.path.isfile(frame), 'render.frame t=1 s, 640 px -> %s bytes, %.1f s: %s' % (size(frame), time.time() - t1, str(r)[:120]))
r = call('ui.playback', {'action': 'play'})
time.sleep(2.0)
r2 = call('ui.playback', {'action': 'status'})
call('ui.playback', {'action': 'stop'})
check(r.get('ok') and r2.get('ok'), 'ui.playback 2 s: %s' % json.dumps(r2.get('result'))[:150])
r = call('ui.inspect')
res = r.get('result') or {}
print('  fps %s, last render ms %s' % (res.get('fps'), res.get('lastRenderMs', res.get('last_render_ms'))))
shot = os.path.join(shots, 'effect-%s-played.png' % tag)
r = call('ui.screenshot', {'path': shot})
wait_file(shot, 40)
check(r.get('ok') and os.path.isfile(shot), 'ui.screenshot after playback (%s bytes)' % size(shot))
native = os.path.join(docs, 'check-%s.ecproj' % stamp)
r = command('file.saveAs', {'path': native})
wait_file(native, 40)
check(r.get('ok') and os.path.isfile(native), 'file.saveAs %s (%s bytes): %s' % (native, size(native), str(r)[:80]))
r = command('file.closeProject')
check(r.get('ok'), 'file.closeProject: %s' % str(r)[:80])
r = command('file.open', {'path': native})
check(r.get('ok'), 'file.open %s: %s' % (os.path.basename(native), str(r)[:80]))
mp4 = os.path.join(docs, 'render-%s.mp4' % stamp)
r = command('renderQueue.add', {'format': 'h264', 'output': mp4, 'resolution': 0.25})
check(r.get('ok'), 'renderQueue.add h264 quarter size: %s' % str(r)[:160])
t1 = time.time()
try:
    r = command('renderQueue.render', {'wait': True})
except (OSError, ValueError) as e:
    r = {'ok': False, 'error': str(e)}
wait_file(mp4)
check(os.path.isfile(mp4) and os.path.getsize(mp4) > 1000,
      'renderQueue.render -> %s (%s bytes, %.0f s): %s' % (mp4, size(mp4), time.time() - t1, str(r)[:120]))
try:
    call('app.quit', {'force': True})
except (OSError, ValueError):
    pass
try:
    code = proc.wait(60)
except subprocess.TimeoutExpired:
    proc.kill()                          # our own child, by its handle
    code = 'killed after 60 s'
check(code == 0, 'exit code %s' % code)
for log in glob.glob(os.path.join(roaming, '**', '*.log'), recursive=True) + [stderr_log]:
    lines = open(log, encoding='utf-8', errors='replace').read().splitlines()
    print('  log %s: %d lines' % (log, len(lines)))
    for l in lines:
        if 'renderer' in l or 'ERROR' in l or 'panicked' in l or 'GPU backend' in l or 'compositor' in l:
            print('    ' + l[:200])
print('\nRESULT: %s' % ('ALL OK' if not fails else '%d FAILED: %s' % (len(fails), '; '.join(fails))))
