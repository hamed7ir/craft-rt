# Craft RT: merge the counts a PGO kit sent back into the profile the release build uses.
#   python -I pgo-merge.py <pdfcraft|photocraft> <profiles folder (unzipped)> [more folders ...]
# -> work\pgo\<app>.profdata (llvm-profdata of the same LLVM as rustc-rt24), then prints its summary. Build with:
#   python -I rt\build\build.py <app> arm32 --variant thin --pgo use=work\pgo\<app>.profdata
import glob, os, subprocess, sys

ROOT = r'F:\craft-rt'
PROFDATA = r'F:\cr\rt24-cr\bin\llvm-profdata.exe'
app, dirs = sys.argv[1], sys.argv[2:]
raws = sorted({p for d in dirs for p in glob.glob(os.path.join(d, '**', '*.profraw'), recursive=True)})
raws = [p for p in raws if 'selftest' not in os.path.basename(p)]
if not raws:
    sys.exit('no .profraw files in ' + ', '.join(dirs))
out = os.path.join(ROOT, 'work', 'pgo', app + '.profdata')
os.makedirs(os.path.dirname(out), exist_ok=True)
for p in raws:
    print('%10d  %s' % (os.path.getsize(p), p))
subprocess.run([PROFDATA, 'merge', '-o', out] + raws, check=True)
print('->', out, os.path.getsize(out), 'bytes')
subprocess.run([PROFDATA, 'show', '--topn=15', out])
