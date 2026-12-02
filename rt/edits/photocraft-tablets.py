# PhotoCraft RT for the tablets, on upstream's PhotoCraft v0.23.1 after photocraft-arm32.py and photocraft-identity.py
# (run third): the canvas on OpenGL ES 2.0 through ANGLE (crates/rt-gles2, a small GL ES 2.0 renderer for the image
# tiles, and crates/ui-egui/src/canvas/gles_canvas.rs; set PHOTOCRAFT_CPU_CANVAS or the CPU rendering mode for the
# CPU canvas instead), on_exit with eframe's GL context, prntvpt.dll delay-loaded in the app and the cli (trimmed
# Windows may lack the print-capabilities DLL), and when ANGLE's Direct3D 9 renderer doesn't start before the app
# exists, once more in a fresh process with its Direct3D 11 renderer. The change is the diff
# rt\patches\apps\photocraft-tablets-0.23.1.patch (made by hand for the 11-27 release; this script applies it).
#   python -I photocraft-tablets.py <tree>
import os, subprocess, sys
T = sys.argv[1]
PATCH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'patches', 'apps', 'photocraft-tablets-0.23.1.patch')
for check in (['--check'], []):
    subprocess.run(['git', '-c', 'core.autocrlf=false', 'apply', '-p1', '--whitespace=nowarn'] + check + [PATCH], cwd=T, check=True)
print('photocraft tablets ok')
