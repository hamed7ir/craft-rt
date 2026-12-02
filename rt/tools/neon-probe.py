# Craft RT: which aarch64 NEON intrinsics a crate uses that 32-bit Arm (core::arch::arm) lacks.
#   python -I neon-probe.py <crate dir> [<crate dir> ...] [--out DIR] [--names]
# Collects every vXXX( call and NEON type name from the crate's files that use core::arch::aarch64, then compiles
# a stub for thumbv7a-pc-windows-msvc with rustc-rt24 that imports each name from core::arch::arm on its own line:
# the unresolved imports are the names a port has to supply (or avoid). Prints per crate: used / on arm / missing.
import os, re, subprocess, sys

RUSTC = r'F:\cr\rustc-rt24\bin\rustc.exe'
args = [a for a in sys.argv[1:] if not a.startswith('--')]
out = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else os.path.join(os.environ.get('TEMP', '.'), 'neon-probe')
if '--out' in sys.argv:
    args.remove(out)
show = '--names' in sys.argv
os.makedirs(out, exist_ok=True)
call = re.compile(r'\b(v[a-z][a-z0-9_]*)\s*(?:::<[^>]*>)?\s*\(')
typ = re.compile(r'\b((?:float|u?int|poly)(?:8|16|32|64|128)(?:x[0-9]+)?(?:x[234])?_t)\b')
used = {}
for d in args:
    names = set()
    for root, _, files in os.walk(d):
        for f in files:
            if not f.endswith('.rs'):
                continue
            s = open(os.path.join(root, f), encoding='utf-8', errors='replace').read()
            if 'arch::aarch64' not in s:
                continue
            names |= set(call.findall(s)) | set(typ.findall(s))
    used[os.path.basename(d.rstrip('/\\'))] = names
allnames = sorted(set().union(*used.values()))
src = ['#![no_std]', '#![feature(stdarch_arm_neon_intrinsics)]', '#![allow(unused_imports)]']
src += ['use core::arch::arm::%s;' % n for n in allnames]
probe = os.path.join(out, 'probe.rs')
open(probe, 'w').write('\n'.join(src) + '\n')
r = subprocess.run([RUSTC, '--target', 'thumbv7a-pc-windows-msvc', '--crate-type', 'lib', '--edition', '2021',
                    '-C', 'target-cpu=cortex-a9', '--emit', 'metadata', '-o', os.path.join(out, 'probe.rmeta'), probe],
                   capture_output=True, text=True)
missing = set(re.findall(r'no `([A-Za-z0-9_]+)` in `arch::arm`', r.stderr))
missing |= set(re.findall(r'unresolved import `core::arch::arm::([A-Za-z0-9_]+)`', r.stderr))
if not missing and r.returncode != 0:
    print(r.stderr[:2000])
open(os.path.join(out, 'missing.txt'), 'w').write('\n'.join(sorted(missing)) + '\n')
for c, names in used.items():
    m = sorted(names & missing)
    print('%-22s used %4d  on arm %4d  missing %4d' % (c, len(names), len(names) - len(m), len(m)))
    if show and m:
        print('   ' + ' '.join(m))
