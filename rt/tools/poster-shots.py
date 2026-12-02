# Craft RT: README poster screenshots from the x86 test builds (they draw like ARM32: glow on ANGLE, the CPU paths),
# through each app's control channel: the window resized to 1366x768 points (a Surface RT screen), a few steps that put
# the app in a good state, then ui.screenshot (the renderer's readback: works while the RDP session is disconnected).
# Settings in work\ (nothing on C:). Only this script's own app processes are stopped (by handle).
#   python -I poster-shots.py <app> <app dir with the exe + ANGLE> <out folder>
import json, os, secrets, socket, subprocess, sys, time

ROOT = r'F:\craft-rt'
app, app_dir, out = sys.argv[1], sys.argv[2], os.path.abspath(sys.argv[3])
work = os.path.join(ROOT, 'work', 'poster-' + app)
roaming, local, data, config = (os.path.join(work, n) for n in ('roaming', 'local', 'data', 'config'))
for d in (out, roaming, local, data, config):
    os.makedirs(d, exist_ok=True)
port = 8100 + secrets.randbelow(80)
token = secrets.token_hex(32)
env = dict(os.environ, APPDATA=roaming, LOCALAPPDATA=local, RUST_LOG='warn')
send_token = False
# app: (exe, arguments, extra environment, steps [(method, params, seconds to wait after)], shots [(name, steps before)])
if app == 'filmcraft':
    args = ['--control', str(port), '--demo', '--data-dir', data]
    env['FILMCRAFT_CONTROL_TOKEN'] = token
    send_token = True
    shots = [('window', [])]
elif app == 'lightcraft':
    args = ['--control', str(port), '--demo']
    env['LIGHTCRAFT_CONFIG_DIR'] = config
    shots = [('grid', [('ui.clickWidget', {'id': 'button:welcomeSkip'}, 1.5)]),
             ('detail', [('engine.execute', {'command': 'library.selectAll', 'params': {}}, 0.5),
                         ('ui.set', {'view': 'detail'}, 3.0)])]
elif app == 'effectcraft':
    args = ['--control', str(port), '--demo']
    env['EC_PRESETS_DIR'] = os.path.join(work, 'presets')
    shots = [('window', [])]
else:
    sys.exit('no poster recipe for ' + app)
proc = subprocess.Popen([os.path.join(app_dir, app + '.exe')] + args, cwd=app_dir, env=env,
                        stderr=open(os.path.join(work, 'stderr.log'), 'w', encoding='utf-8'))
sock = None
for _ in range(180):
    if proc.poll() is not None:
        break
    try:
        sock = socket.create_connection(('127.0.0.1', port), timeout=2)
        break
    except OSError:
        time.sleep(0.5)
if sock is None:
    sys.exit('%s: no control port (exit code %s)' % (app, proc.poll()))
sock.settimeout(120)
rf = sock.makefile('r', encoding='utf-8')
n = [0]


def call(method, params=None):
    n[0] += 1
    req = {'id': n[0], 'method': method, 'params': params or {}}
    if send_token:
        req['token'] = token
    sock.sendall((json.dumps(req) + '\n').encode())
    while True:
        r = json.loads(rf.readline())
        if r.get('id') == n[0]:
            return r


time.sleep(3.0)                                   # the demo opens while the app starts
r = call('ui.resize', {'width': 1366, 'height': 768})
print('ui.resize:', str(r)[:100])
time.sleep(2.0)
for name, steps in shots:
    for method, params, wait in steps:
        r = call(method, params)
        print('%s %s: %s' % (method, json.dumps(params)[:60], str(r)[:100]))
        time.sleep(wait)
    path = os.path.join(out, '%s-%s.png' % (app, name))
    if os.path.exists(path):
        os.replace(path, path + '.old')
    r = call('ui.screenshot', {'path': path})
    for _ in range(60):
        if os.path.isfile(path) and os.path.getsize(path) > 0:
            break
        time.sleep(0.5)
    time.sleep(1.0)
    print('%s -> %s (%s bytes): %s' % (name, path, os.path.getsize(path) if os.path.isfile(path) else '-', str(r)[:80]))
try:
    call('app.quit', {'force': True})
except (OSError, ValueError):
    pass
try:
    proc.wait(30)
except subprocess.TimeoutExpired:
    proc.kill()                                   # our own child, by its handle
