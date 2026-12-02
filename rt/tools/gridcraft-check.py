# Craft RT: GridCraft RT check on this server through its control channel (docs/control-protocol.md): starts the x86
# test build (OpenGL ES on ANGLE like ARM32) with APPDATA/LOCALAPPDATA in work\ (GridCraft has no portable mode, and
# nothing may go to C:), a random control token from the environment (so no token file in %USERPROFILE%), then:
# a sample workbook, formulas typed into cells and read back, a screenshot through the renderer (works while the RDP
# session is disconnected), save as .xlsx, open it again, quit. Prints the renderer line of the app's log.
#   python -I gridcraft-check.py <app dir with gridcraft.exe + ANGLE> <tag> [VAR=value ...]   (e.g. CRAFT_ANGLE=d3d11-9_3)
import json, os, secrets, socket, subprocess, sys, time, glob

ROOT = r'F:\craft-rt'
app_dir, tag = sys.argv[1], sys.argv[2]
extra = dict(a.split('=', 1) for a in sys.argv[3:])
work = os.path.join(ROOT, 'work', 'x86-grid-' + tag)
shots = os.path.join(ROOT, 'work', 'shots')
for d in (work, shots):
    os.makedirs(d, exist_ok=True)
roaming, local, docs = (os.path.join(work, n) for n in ('roaming', 'local', 'docs'))
for d in (roaming, local, docs):
    os.makedirs(d, exist_ok=True)
port = 7900 + secrets.randbelow(80)
token = secrets.token_hex(24)
env = dict(os.environ, APPDATA=roaming, LOCALAPPDATA=local, GRIDCRAFT_CONTROL_TOKEN=token, RUST_LOG='info', **extra)
exe = os.path.join(app_dir, 'gridcraft.exe')
t0 = time.time()
# the sample from the command line replaces the blank Book1 (one window): a file.new over the control channel opens a
# second window, and a capture belongs to the document that was active when it was asked for
proc = subprocess.Popen([exe, '--control', str(port), '--sample', 'sales'], cwd=app_dir, env=env)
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
            return r                   # (a late screenshot's own line has another id and is skipped)


def screenshot(path):
    """ui.screenshot to `path`: the capture finishes after its reply (asynchronous), so this waits for the file;
    a capture queued while the document changes is refused, so it settles and tries again (up to 3 times)."""
    r = None
    for attempt in range(3):
        time.sleep(1.0)
        r = call('ui.screenshot', {'path': path})
        if not r.get('ok'):
            if 'changed' in str(r.get('error', '')):
                continue
            return r
        for _ in range(40):
            if os.path.isfile(path) and os.path.getsize(path) > 0:
                return r
            time.sleep(0.25)
    return r


def ex(command, params):
    return call('engine.execute', {'command': command, 'params': params})


sock.sendall((json.dumps({'id': 0, 'method': 'auth', 'params': {'token': token}}) + '\n').encode())
r = json.loads(rf.readline())
check(r.get('ok') and r['result'].get('authenticated'), 'authenticated')
r = call('window.list')
check(r.get('ok') and len(r['result']) == 1, 'one window: %s' % json.dumps(r.get('result'))[:140])
shot0 = os.path.join(shots, 'grid-%s-0.png' % tag)
r = screenshot(shot0)
check(r.get('ok') and os.path.isfile(shot0), 'ui.screenshot of the sample -> %s (%s bytes): %s' % (shot0, os.path.getsize(shot0) if os.path.isfile(shot0) else '-', str(r)[:100]))
r = call('document.inspect')
check(r.get('ok'), 'document.inspect: %s' % json.dumps(r.get('result'))[:160])
r = ex('cell.set', {'cell': 'J2', 'input': '=SUM(1,2,3)*7'})
check(r.get('ok'), 'cell.set J2 =SUM(1,2,3)*7: %s' % str(r)[:100])
r = call('cell.get', {'cell': 'J2'})
check(r.get('ok') and str(r['result'].get('value')) in ('42', '42.0'), 'J2 = 42: %s' % str(r.get('result'))[:120])
shot1 = os.path.join(shots, 'grid-%s-1.png' % tag)
r = screenshot(shot1)
check(r.get('ok') and os.path.isfile(shot1), 'ui.screenshot -> %s (%s bytes): %s' % (shot1, os.path.getsize(shot1) if os.path.isfile(shot1) else '-', str(r)[:100]))
xlsx = os.path.join(docs, 'check.xlsx')
r = call('app.save', {'path': xlsx})
check(r.get('ok') and os.path.isfile(xlsx), 'app.save %s (%s bytes)' % (xlsx, os.path.getsize(xlsx) if os.path.isfile(xlsx) else '-'))
r = call('app.open', {'path': xlsx})
check(r.get('ok'), 'app.open check.xlsx: %s' % str(r)[:100])
r = call('cell.get', {'cell': 'J2'})
check(r.get('ok') and str(r['result'].get('value')) in ('42', '42.0'), 'J2 after reopening = 42: %s' % str(r.get('result'))[:100])
r = call('window.list')
print('  windows after app.open: %s' % json.dumps(r.get('result'))[:200])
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
for log in glob.glob(os.path.join(roaming, 'GridCraft RT', 'logs', '*.log')):
    lines = open(log, encoding='utf-8', errors='replace').read().splitlines()
    print('  log %s: %d lines' % (log, len(lines)))
    for l in lines:
        if 'renderer' in l or 'ERROR' in l or 'panicked' in l:
            print('    ' + l[:200])
print('\nRESULT: %s' % ('ALL OK' if not fails else '%d FAILED: %s' % (len(fails), '; '.join(fails))))
