# Craft RT x86 test run (from MDM RT's run-x86.py): the x86 test build draws like ARM32 (OpenGL ES on ANGLE), run
# here with Venetium x86's ANGLE, in PORTABLE mode (portable.txt beside the exe: settings, logs, recovery in
# <App>Data beside it) and with LOCALAPPDATA pointed into work\, so nothing is written to C:.
#   python -I run-x86.py <app dir> <exe> <tag> [--secs N] [--second FILE] [--keep] [VAR=value ...]
# Starts the exe, waits, screenshots its windows (work\shots\<tag>-*.png), with --second starts a second launch
# with FILE (single-instance handoff: it must exit 0 quickly), prints the log tail, then closes the first one
# (WM_CLOSE, then our own process handle if it is still there).
import argparse, glob, os, subprocess, sys, time

ap = argparse.ArgumentParser()
ap.add_argument('appdir')
ap.add_argument('exe')
ap.add_argument('tag')
ap.add_argument('--secs', type=int, default=20)
ap.add_argument('--second')
ap.add_argument('--keep', action='store_true', help='leave it running (prints its pid)')
ap.add_argument('vars', nargs='*')
a = ap.parse_args()
ROOT = r'F:\craft-rt'
exe = os.path.join(a.appdir, a.exe)
local = os.path.join(ROOT, 'work', 'x86-local')
os.makedirs(local, exist_ok=True)
env = dict(os.environ, LOCALAPPDATA=local)
for k, v in (s.split('=', 1) for s in a.vars):
    env[k] = v
p = subprocess.Popen([exe], env=env, cwd=a.appdir)
print('pid', p.pid)
time.sleep(a.secs)
print('alive' if p.poll() is None else 'EXITED %s' % p.returncode)
shots = os.path.join(ROOT, 'work', 'shots')
os.makedirs(shots, exist_ok=True)
subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'rt', 'tools', 'winshot.py'), 'shot', os.path.join(shots, a.tag), str(p.pid), '10'])
if a.second:
    t = time.time()
    q = subprocess.run([exe, a.second], env=env, cwd=a.appdir, timeout=60)
    print('second launch exit %d after %.1f s (0 within seconds = handed over)' % (q.returncode, time.time() - t))
    time.sleep(4)
    subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'rt', 'tools', 'winshot.py'), 'shot', os.path.join(shots, a.tag + '-after'), str(p.pid), '10'])
for f in sorted(glob.glob(os.path.join(a.appdir, '*Data', '*.log')), key=os.path.getmtime)[-1:]:
    print('== log', f)
    print(open(f, encoding='utf-8', errors='replace').read()[-4000:])
if a.keep:
    sys.exit(0)
if p.poll() is None:
    subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'rt', 'tools', 'winshot.py'), 'close', str(p.pid)])
    time.sleep(6)
    if p.poll() is None:
        p.kill()   # our own process, by its handle
        print('killed (our own process)')
print('exit', p.poll())
