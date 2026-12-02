# Craft RT: WordCraft RT check on this server through its control channel (docs/control-protocol.md): starts the x86
# test build (OpenGL ES on ANGLE like ARM32) with the sample document, its whole profile in work\ (WORDCRAFT_PROFILE_DIR:
# settings, logs, recovery, the control key file; APPDATA/LOCALAPPDATA in work\ too, nothing on C:), then: text typed
# through the engine, a window screenshot (the renderer's readback: works while the RDP session is disconnected), page 1
# rendered by the engine (vello_cpu: the NEON-ported path on ARM32), save as .docx, open it again, quit.
#   python -I wordcraft-check.py <app dir with wordcraft.exe + ANGLE> <tag> [VAR=value ...]   (e.g. CRAFT_ANGLE=d3d11-9_3)
import glob, json, os, secrets, socket, subprocess, sys, time

ROOT = r'F:\craft-rt'
app_dir, tag = sys.argv[1], sys.argv[2]
extra = dict(a.split('=', 1) for a in sys.argv[3:])
work = os.path.join(ROOT, 'work', 'x86-word-' + tag)
shots = os.path.join(ROOT, 'work', 'shots')
roaming, local, docs, profile = (os.path.join(work, n) for n in ('roaming', 'local', 'docs', 'profile'))
for d in (shots, roaming, local, docs, profile):
    os.makedirs(d, exist_ok=True)
port = 7900 + secrets.randbelow(80)
env = dict(os.environ, APPDATA=roaming, LOCALAPPDATA=local, WORDCRAFT_PROFILE_DIR=profile, RUST_LOG='info', **extra)
t0 = time.time()
proc = subprocess.Popen([os.path.join(app_dir, 'wordcraft.exe'), '--control', str(port), '--sample'], cwd=app_dir, env=env)
fails = []


def check(ok, what):
    print(('  ok    ' if ok else '  FAIL  ') + what, flush=True)
    if not ok:
        fails.append(what)


keyfile = os.path.join(profile, 'control-key.local-%d' % port)
key = None
for _ in range(120):
    if proc.poll() is not None:
        break
    if os.path.isfile(keyfile) and os.path.getsize(keyfile) >= 32:
        key = open(keyfile, encoding='utf-8').read().strip()
        break
    time.sleep(0.5)
check(key is not None, 'control key file after %.1f s (exit code %s)' % (time.time() - t0, proc.poll()))
if key is None:
    sys.exit(1)
sock = socket.create_connection(('127.0.0.1', port), timeout=60)
rf = sock.makefile('r', encoding='utf-8')
n = [0]


def call(method, params=None):
    n[0] += 1
    sock.sendall((json.dumps({'id': n[0], 'method': method, 'params': params or {}}) + '\n').encode())
    while True:
        r = json.loads(rf.readline())
        if r.get('id') == n[0]:
            return r


def ex(command, params):
    return call('engine.execute', {'command': command, 'params': params})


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


n[0] += 1
sock.sendall((json.dumps({'id': n[0], 'method': 'auth', 'key': key}) + '\n').encode())
r = json.loads(rf.readline())
check(r.get('ok'), 'authenticated: %s' % str(r)[:80])
r = call('document.inspect')
blocks = (r.get('result') or {}).get('blocks') or []
check(r.get('ok') and len(blocks) > 3, 'the sample document: %d blocks' % len(blocks))
r = ex('text.insert', {'text': 'Hello from WordCraft RT. '})
check(r.get('ok'), 'text.insert: %s' % str(r)[:100])
shot = os.path.join(shots, 'word-%s-window.png' % tag)
r = picture('ui.screenshot', shot)
check(r.get('ok') and os.path.isfile(shot), 'ui.screenshot -> %s (%s bytes): %s' % (shot, os.path.getsize(shot) if os.path.isfile(shot) else '-', str(r)[:90]))
page = os.path.join(shots, 'word-%s-page1.png' % tag)
r = picture('ui.render', page, {'page': 1, 'scale': 1.0})
check(r.get('ok') and os.path.isfile(page), 'ui.render page 1 -> %s (%s bytes): %s' % (page, os.path.getsize(page) if os.path.isfile(page) else '-', str(r)[:90]))
docx = os.path.join(docs, 'check.docx')
r = ex('file.saveAs', {'path': docx})
check(r.get('ok') and os.path.isfile(docx), 'file.saveAs %s (%s bytes): %s' % (docx, os.path.getsize(docx) if os.path.isfile(docx) else '-', str(r)[:80]))
# closed first, so file.open reads the saved .docx back (an open file only comes to the front: alreadyOpen)
r = ex('file.closeDocument', {'force': True})
check(r.get('ok'), 'file.closeDocument: %s' % str(r)[:80])
r = ex('file.open', {'path': docx})
check(r.get('ok') and not (r.get('result') or {}).get('alreadyOpen'), 'file.open check.docx from disk: %s' % str(r)[:100])
r = call('document.inspect', {'text': True})
text = json.dumps(r.get('result'))
check(r.get('ok') and 'Hello from WordCraft RT.' in text, 'the reopened document has the typed text')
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
for log in glob.glob(os.path.join(profile, '**', '*.log'), recursive=True):
    lines = open(log, encoding='utf-8', errors='replace').read().splitlines()
    print('  log %s: %d lines' % (log, len(lines)))
    for l in lines:
        if 'renderer' in l or 'ERROR' in l or 'panicked' in l:
            print('    ' + l[:200])
print('\nRESULT: %s' % ('ALL OK' if not fails else '%d FAILED: %s' % (len(fails), '; '.join(fails))))
