# Craft RT: sysinfo 0.40.1 on 32-bit Arm Windows. Its Windows process code reads other processes' command line,
# environment and working folder through three ntapi structs, and ntapi compiles only for x86/x64/arm64
# (#![cfg] on the crate): on ARM32 the imports fail. PhotoCraft (photocraft-raster) uses sysinfo for the RAM size,
# its own memory use and whether a scratch file's owner still runs, none of which needs those reads. On ARM32 the
# reads are left out (those fields stay empty), the rest of sysinfo is unchanged.
#   python -I make-sysinfo-patch.py <cargo registry cache dir> <work dir> <out .patch>
import os, subprocess, sys, tarfile

cache, work, out = sys.argv[1:4]
crate = 'sysinfo-0.40.1'
base = os.path.join(work, crate + '-patch')
for d in ('a', 'b'):
    os.makedirs(os.path.join(base, d), exist_ok=True)
    with tarfile.open(os.path.join(cache, crate + '.crate'), 'r:gz') as t:
        t.extractall(os.path.join(base, d), filter='data')
p = os.path.join(base, 'b', crate, 'src', 'windows', 'process.rs')
s = open(p, encoding='utf-8', newline='').read()
NOT_ARM = '#[cfg(not(target_arch = "arm"))] // Craft RT: ntapi has no 32-bit Arm build\n'
EDITS = [
    ('use ntapi::ntrtl::RTL_USER_PROCESS_PARAMETERS;\n', NOT_ARM + 'use ntapi::ntrtl::RTL_USER_PROCESS_PARAMETERS;\n'),
    ('use ntapi::ntwow64::{PEB32, RTL_USER_PROCESS_PARAMETERS32};\n', NOT_ARM + 'use ntapi::ntwow64::{PEB32, RTL_USER_PROCESS_PARAMETERS32};\n'),
    ('impl_RtlUserProcessParameters!(RTL_USER_PROCESS_PARAMETERS32);\n', NOT_ARM + 'impl_RtlUserProcessParameters!(RTL_USER_PROCESS_PARAMETERS32);\n'),
    ('impl_RtlUserProcessParameters!(RTL_USER_PROCESS_PARAMETERS);\n', NOT_ARM + 'impl_RtlUserProcessParameters!(RTL_USER_PROCESS_PARAMETERS);\n'),
    ('unsafe fn get_process_params(\n', NOT_ARM + 'unsafe fn get_process_params(\n'),
    ('fn get_cwd_and_root<T: RtlUserProcessParameters>(\n',
     '/// Craft RT: on 32-bit Arm the command line, environment, working folder, root and parent are not read (they\n'
     '/// need ntapi\'s PEB structs).\n'
     '#[cfg(target_arch = "arm")]\n'
     'unsafe fn get_process_params(_process: &mut ProcessInner, _refresh_kind: ProcessRefreshKind, _refresh_parent: bool) {}\n\n'
     'fn get_cwd_and_root<T: RtlUserProcessParameters>(\n'),
]
for old, new in EDITS:
    assert s.count(old) == 1, (old, s.count(old))
    s = s.replace(old, new)
open(p, 'w', encoding='utf-8', newline='').write(s)
diff = subprocess.run(['git', 'diff', '--no-index', '--src-prefix=a/', '--dst-prefix=b/',
                       'a/%s/src/windows/process.rs' % crate, 'b/%s/src/windows/process.rs' % crate],
                      cwd=base, capture_output=True, text=True).stdout
diff = diff.replace('a/a/%s/' % crate, 'a/').replace('b/b/%s/' % crate, 'b/')
with open(out, 'w', encoding='utf-8', newline='\n') as f:
    f.write(diff)
print('%s: %d lines' % (out, diff.count('\n')))
