# Craft RT: the folder a Setup carries (build-installer.ps1 -Package): the app's programs, ANGLE, licenses\. Like a
# kit's app folder, without portable.txt (an installed copy keeps its settings in %APPDATA%).
#   python -I make-package.py <pdfcraft|photocraft> <programs dir> <angle dir> <out dir (new)>
import os, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib.util
spec = importlib.util.spec_from_file_location('make_kit', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'make-kit.py'))
mk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mk)        # make-kit.py only defines things at import; main() runs under __main__

app, programs, angle, out = sys.argv[1:5]
cfg = mk.APPS[app]
if os.path.exists(out):
    sys.exit(out + ' exists already')
os.makedirs(os.path.join(out, 'licenses'))
for f in cfg['programs']:
    shutil.copy2(os.path.join(programs, f), os.path.join(out, f))
for f in mk.ANGLE:
    shutil.copy2(os.path.join(angle, f), os.path.join(out, f))
shutil.copy2(os.path.join(angle, 'ANGLE-LICENSE.txt'), os.path.join(out, 'licenses', 'ANGLE.txt'))
for d in cfg['docs']:
    mk.copy_doc(cfg['repo'], d, os.path.join(out, 'licenses'))
for root, _, files in os.walk(out):
    for n in sorted(files):
        p = os.path.join(root, n)
        print('%11d  %s' % (os.path.getsize(p), os.path.relpath(p, out)))
