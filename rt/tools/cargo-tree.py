# Craft RT: `cargo tree` against an app with the same config, toolchain and patches as its last build.py run
# (out\<app>\cargo-<arch>.toml), e.g. which features a dependency gets on ARM32. Cargo.lock is put back afterwards
# ([patch] rewrites it), and build.py's lock file keeps it from running beside a build.
#   python -I cargo-tree.py <pdfcraft|photocraft> <arm32|x86> [cargo tree args ...]
#   e.g. cargo-tree.py photocraft arm32 -e features -i moxcms
import msvcrt, os, subprocess, sys

ROOT = r'F:\craft-rt'
CARGO = os.environ.get('RT_CARGO', r'F:\rt22\rustc\build-rt24\x86_64-pc-windows-msvc\stage1-tools-bin\cargo.exe')
RUST = os.environ.get('RT_RUST', r'F:\cr\rustc-rt24')
TRIPLE = {'arm32': 'thumbv7a-pc-windows-msvc', 'x86': 'i686-pc-windows-msvc'}
FEATURES = {'pdfcraft': [], 'photocraft': ['heif']}
app, arch = sys.argv[1:3]
repo = os.path.join(ROOT, 'src', app)
cfg = os.path.join(ROOT, 'out', app, 'cargo-%s.toml' % arch)
lockf = open(os.path.join(ROOT, 'out', 'build.lock'), 'a+')
try:
    msvcrt.locking(lockf.fileno(), msvcrt.LK_NBLCK, 1)
except OSError:
    sys.exit('a build is running (out\\build.lock)')
env = dict(os.environ, CARGO_HOME=os.path.join(ROOT, 'cargo-home'), RUSTC=os.path.join(RUST, 'bin', 'rustc.exe'),
           CARGO_NET_OFFLINE='true')
lock = os.path.join(repo, 'Cargo.lock')
saved = open(lock, 'rb').read()
cmd = [CARGO, 'tree', '--config', cfg, '--target', TRIPLE[arch], '-p', app]
if FEATURES[app]:
    cmd += ['--features', ','.join(FEATURES[app])]
try:
    r = subprocess.run(cmd + sys.argv[3:], cwd=repo, env=env)
finally:
    if open(lock, 'rb').read() != saved:
        open(lock, 'wb').write(saved)
sys.exit(r.returncode)
