# Craft RT: FilmCraft RT check on this server through its control channel (docs/control-protocol.md): the session
# token comes from FILMCRAFT_CONTROL_TOKEN (64 hex characters, every request carries it), data in work\
# (--data-dir, APPDATA/LOCALAPPDATA: nothing on C:). Starts the x86 test build (OpenGL ES on ANGLE like ARM32: frames
# composite on the CPU compositor) with its demo project (--demo), then: UI state, a window screenshot (the
# renderer's readback: works while the RDP session is disconnected), two seconds of playback, the project saved,
# a small H.264 export, quit.
#   python -I filmcraft-check.py <app dir with filmcraft.exe + ANGLE> <tag> [VAR=value ...]   (e.g. CRAFT_ANGLE=d3d11-9_3)
import glob, json, os, secrets, socket, subprocess, sys, time

ROOT = r'F:\craft-rt'
app_dir, tag = sys.argv[1], sys.argv[2]
extra = dict(a.split('=', 1) for a in sys.argv[3:])
work = os.path.join(ROOT, 'work', 'x86-film-' + tag)
shots = os.path.join(ROOT, 'work', 'shots')
roaming, local, docs, data = (os.path.join(work, n) for n in ('roaming', 'local', 'docs', 'data'))
for d in (shots, roaming, local, docs, data):
    os.makedirs(d, exist_ok=True)
stamp = time.strftime('%H%M%S')
port = 7900 + secrets.randbelow(80)
token = secrets.token_hex(32)
env = dict(os.environ, APPDATA=roaming, LOCALAPPDATA=local, FILMCRAFT_CONTROL_TOKEN=token, RUST_LOG='info', **extra)
stderr_log = os.path.join(work, 'stderr-%s.log' % stamp)
t0 = time.time()
proc = subprocess.Popen([os.path.join(app_dir, 'filmcraft.exe'), '--control', str(port), '--demo', '--data-dir', data],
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
    sock.sendall((json.dumps({'id': n[0], 'method': method, 'params': params or {}, 'token': token}) + '\n').encode())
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
check(r.get('ok'), 'ui.inspect: %s' % str(r)[:100])
shot = os.path.join(shots, 'film-%s-window.png' % tag)
r = call('ui.screenshot', {'path': shot})
wait_file(shot, 40)
check(r.get('ok') and os.path.isfile(shot), 'ui.screenshot -> %s (%s bytes): %s' % (shot, size(shot), str(r)[:80]))
r1 = call('perf.stats')
r = call('ui.playback', {'action': 'play'})
time.sleep(2.0)
call('ui.playback', {'action': 'stop'})
r2 = call('perf.stats')
check(r.get('ok') and r2.get('ok'), 'ui.playback 2 s: %s -> %s' % (json.dumps(r1.get('result'))[:150], json.dumps(r2.get('result'))[:150]))
shot = os.path.join(shots, 'film-%s-played.png' % tag)
r = call('ui.screenshot', {'path': shot})
wait_file(shot, 40)
check(r.get('ok') and os.path.isfile(shot), 'ui.screenshot after playback (%s bytes)' % size(shot))
native = os.path.join(docs, 'check-%s.fcproj' % stamp)
r = command('file.saveAs', {'path': native})
wait_file(native, 40)
check(r.get('ok') and os.path.isfile(native), 'file.saveAs %s (%s bytes): %s' % (native, size(native), str(r)[:80]))
mp4 = os.path.join(docs, 'export-%s.mp4' % stamp)
t1 = time.time()
r = command('file.exportMedia', {'path': mp4, 'format': 'h264', 'width': 640, 'height': 360})
wait_file(mp4)
check(r.get('ok') and os.path.isfile(mp4) and size(mp4) != '-' and os.path.getsize(mp4) > 1000,
      'file.exportMedia h264 640x360 -> %s (%s bytes, %.0f s): %s' % (mp4, size(mp4), time.time() - t1, str(r)[:100]))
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
for log in glob.glob(os.path.join(data, '**', '*.log'), recursive=True) + [stderr_log]:
    lines = open(log, encoding='utf-8', errors='replace').read().splitlines()
    print('  log %s: %d lines' % (log, len(lines)))
    for l in lines:
        if 'renderer' in l or 'ERROR' in l or 'panicked' in l or 'compositor' in l:
            print('    ' + l[:200])
print('\nRESULT: %s' % ('ALL OK' if not fails else '%d FAILED: %s' % (len(fails), '; '.join(fails))))
