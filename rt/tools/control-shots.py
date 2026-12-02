# Craft RT x86 test through PhotoCraft's own control channel (JSON lines on loopback, --control / PHOTOCRAFT_CONTROL_PORT).
# Works while the RDP session is disconnected: DWM composes nothing then, so window screenshots (winshot.py) come out
# white, but ui.screenshot reads the frame back from the renderer itself.
#   python -I control-shots.py <app dir> <exe> <tag> [VAR=value ...]
# Installed-style data (APPDATA/LOCALAPPDATA -> work\x86-roaming, work\x86-local), opens work\sample.png (or
# SAMPLE=<name under work\>), then one screenshot per view: fit, 100 %, 400 %, 1600 % (pixel grid), 33 %, rotated 30
# degrees -> work\shots\<tag>-<view>.png. Ends with app.quit.
import json, os, socket, subprocess, sys, time

ROOT = r'F:\craft-rt'
appdir, exe, tag = sys.argv[1:4]
extra = dict(a.split('=', 1) for a in sys.argv[4:])
sample = extra.pop('SAMPLE', 'sample.png')
port = 47613
tok = os.urandom(32).hex()
work = os.path.join(ROOT, 'work')
shots = os.path.join(work, 'shots')
os.makedirs(shots, exist_ok=True)
env = dict(os.environ, LOCALAPPDATA=os.path.join(work, 'x86-local'), APPDATA=os.path.join(work, 'x86-roaming'),
           PHOTOCRAFT_CONTROL_PORT=str(port), PHOTOCRAFT_CONTROL_TOKEN=tok,
           PHOTOCRAFT_AUTOMATION_READ_ROOT=work, PHOTOCRAFT_AUTOMATION_WRITE_ROOT=shots)
env.update(extra)
p = subprocess.Popen([os.path.join(appdir, exe)], env=env, cwd=appdir)
print('pid', p.pid)
s = None
for _ in range(120):
    try:
        s = socket.create_connection(('127.0.0.1', port), timeout=2)
        break
    except OSError:
        if p.poll() is not None:
            print('EXITED', p.returncode)
            sys.exit(1)
        time.sleep(0.5)
if s is None:
    print('no control port')
    sys.exit(1)
s.settimeout(120)
f = s.makefile('rw', encoding='utf-8', newline='\n')
n = 0


def call(method, params=None):
    global n
    n += 1
    f.write(json.dumps({'id': n, 'method': method, 'params': params or {}}) + '\n')
    f.flush()
    line = f.readline()
    print(method, json.dumps(params or {}), '->', line.strip()[:240])
    return json.loads(line) if line else {}


call('auth', {'token': tok})
call('app.open', {'path': sample})
time.sleep(3)
views = [('fit', {'fit': True}), ('z100', {'zoom': 1.0}), ('z400', {'zoom': 4.0}), ('z1600', {'zoom': 16.0}),
         ('z33', {'zoom': 0.33}), ('rot30', {'fit': True, 'rotation': 30})]
if 'big' in sample:
    # make-sample-big.py's one-pixel checker patches: far corner and centre at 1600 % (precision, seams), 300 %.
    views = [('fit', {'fit': True}), ('br1600', {'zoom': 16.0, 'center': [5968, 3968]}),
             ('c1600', {'zoom': 16.0, 'center': [3000, 2000]}), ('c300', {'zoom': 3.0, 'center': [3000, 2000]}),
             ('tl1600r', {'zoom': 16.0, 'center': [40, 40], 'rotation': 15}), ('z50', {'zoom': 0.5, 'center': [3000, 2000]})]
for name, view in views:
    call('ui.set', view)
    time.sleep(2)
    call('ui.screenshot', {'path': '%s-%s.png' % (tag, name), 'focus': False})
try:
    call('app.quit')
except OSError:
    pass
try:
    p.wait(30)
except subprocess.TimeoutExpired:
    print('still running after app.quit, pid', p.pid)
print('exit', p.returncode)
