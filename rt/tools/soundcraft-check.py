# Craft RT: SoundCraft RT check on this server through its control channel (docs/control-protocol.md; no key):
# writes a test WAV (a chord with a fade), starts the x86 test build (OpenGL ES on ANGLE like ARM32) with the demo
# session and --no-audio (no output device needed; the engine still mixes), settings in work\ (SOUNDCRAFT_CONFIG_DIR,
# APPDATA/LOCALAPPDATA: nothing on C:), then: window screenshots of Edit and Mix (the renderer's readback: works while
# the RDP session is disconnected), import the WAV (symphonia), bounce the mix to a WAV (the DSP and mixer: the
# NEON-ported crates on ARM32) and check it isn't silent, save as .scraft, open it again, quit.
#   python -I soundcraft-check.py <app dir with soundcraft.exe + ANGLE> <tag> [VAR=value ...]   (e.g. CRAFT_ANGLE=d3d11-9_3)
import glob, json, math, os, secrets, socket, struct, subprocess, sys, time, wave

ROOT = r'F:\craft-rt'
app_dir, tag = sys.argv[1], sys.argv[2]
extra = dict(a.split('=', 1) for a in sys.argv[3:])
work = os.path.join(ROOT, 'work', 'x86-sound-' + tag)
shots = os.path.join(ROOT, 'work', 'shots')
roaming, local, docs, config = (os.path.join(work, n) for n in ('roaming', 'local', 'docs', 'config'))
for d in (shots, roaming, local, docs, config):
    os.makedirs(d, exist_ok=True)
wav = os.path.join(docs, 'chord.wav')
rate, seconds = 44100, 2.0
with wave.open(wav, 'wb') as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(rate)
    frames = bytearray()
    for i in range(int(rate * seconds)):
        t = i / rate
        v = sum(math.sin(2 * math.pi * f * t) for f in (220.0, 277.18, 329.63)) / 3 * 0.5 * (1 - t / seconds)
        frames += struct.pack('<hh', int(v * 32767), int(v * 0.8 * 32767))
    w.writeframes(bytes(frames))
port = 7900 + secrets.randbelow(80)
env = dict(os.environ, APPDATA=roaming, LOCALAPPDATA=local, SOUNDCRAFT_CONFIG_DIR=config, RUST_LOG='info', **extra)
t0 = time.time()
proc = subprocess.Popen([os.path.join(app_dir, 'soundcraft.exe'), '--demo', '--no-audio', '--control', str(port)],
                        cwd=app_dir, env=env)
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


def command(name, params=None):
    return call('engine.execute', {'command': name, 'params': params or {}})


def picture(path):
    """ui.screenshot to `path`, waiting for the file and retrying while the window is still settling."""
    r = None
    for _ in range(3):
        time.sleep(1.0)
        r = call('ui.screenshot', {'path': path})
        if not r.get('ok'):
            if 'stale' in str(r.get('error', '')) or 'unavailable' in str(r.get('error', '')):
                continue
            return r
        for _ in range(40):
            if os.path.isfile(path) and os.path.getsize(path) > 0:
                return r
            time.sleep(0.25)
    return r


def size(p):
    return os.path.getsize(p) if os.path.isfile(p) else '-'


def tracks():
    r = call('session.inspect', {'detail': 'summary'})
    t = (r.get('result') or {}).get('tracks')
    return r, (len(t) if isinstance(t, list) else -1)


time.sleep(2.0)                         # the demo session opens while the app starts
r, count = tracks()
check(r.get('ok') and count >= 1, 'the demo session: %d tracks' % count)
shot = os.path.join(shots, 'sound-%s-edit.png' % tag)
r = picture(shot)
check(r.get('ok') and os.path.isfile(shot), 'ui.screenshot Edit -> %s (%s bytes): %s' % (shot, size(shot), str(r)[:80]))
r = command('file.import_audio', {'path': wav})
check(r.get('ok'), 'file.import_audio chord.wav: %s' % str(r)[:120])
time.sleep(1.0)
r, after = tracks()
check(r.get('ok') and after >= count, 'after the import: %d tracks' % after)
r = call('ui.set', {'window': 'Mix'})
check(r.get('ok'), 'ui.set window Mix: %s' % str(r)[:80])
shot = os.path.join(shots, 'sound-%s-mix.png' % tag)
r = picture(shot)
check(r.get('ok') and os.path.isfile(shot), 'ui.screenshot Mix -> %s (%s bytes): %s' % (shot, size(shot), str(r)[:80]))
call('ui.set', {'window': 'Edit'})
bounce = os.path.join(docs, 'bounce.wav')
r = command('file.bounce_mix', {'path': bounce, 'start': 0, 'end': {'seconds': 4}})
for _ in range(80):
    if os.path.isfile(bounce) and os.path.getsize(bounce) > 44:
        break
    time.sleep(0.25)
time.sleep(0.5)
peak, frames = 0, 0
try:
    with wave.open(bounce, 'rb') as w:
        frames = w.getnframes()
        if w.getsampwidth() == 2:
            data = w.readframes(frames)
            peak = max((abs(v) for v in struct.unpack('<%dh' % (len(data) // 2), data)), default=0) / 32768
        else:
            peak = -1                   # not 16-bit: only the length is checked
except (OSError, wave.Error, EOFError) as e:
    print('  (bounce.wav: %s)' % e)
lufs = (r.get('result') or {}).get('lufs')
loud = peak > 0 if peak >= 0 else isinstance(lufs, (int, float)) and lufs > -70   # not 16-bit: the bounce's own loudness
check(r.get('ok') and frames > 0 and loud, 'file.bounce_mix -> %s (%s bytes, %d frames, peak %.3f, %s LUFS)'
      % (bounce, size(bounce), frames, peak, lufs if lufs is None else '%.1f' % lufs))
native = os.path.join(docs, 'check.scraft')
r = command('session.save_as', {'path': native, 'replace': True})    # a rerun finds the last run's file
time.sleep(0.5)
check(r.get('ok') and os.path.isfile(native), 'session.save_as %s (%s bytes): %s' % (native, size(native), str(r)[:80]))
r = command('session.open', {'path': native})
check(r.get('ok') and not (r.get('result') or {}).get('missing'), 'session.open check.scraft: %s' % str(r)[:120])
time.sleep(1.0)
r, again = tracks()
check(r.get('ok') and again == after, 'the reopened session: %d tracks' % again)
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
