# PdfCraft RT arm32 build of upstream's PdfCraft v0.22.0 (run first, before pdfcraft-single-instance.py,
# pdfcraft-identity.py and pdfcraft-debrand.py): eframe draws with glow, OpenGL ES through ANGLE, on 32-bit Arm and in
# the x86 test build of that path (`--cfg craft_rt_angle`): Windows RT has no Direct3D 12 or Vulkan for wgpu, so wgpu
# is not built there (eframe's wgpu feature only on other targets, in the app and the UI crate) and the wgpu-only code
# (the GPU compositor module, adapter checks, Direct3D 12 presentation) is left out. ANGLE's Direct3D 9 renderer first
# (Craft RT's glutin patch); when it doesn't start before the app exists, its Direct3D 11 renderer once more. The
# renderer is logged. Windows RT 8.1 programs at subsystem 6.02. The change is the diff
# rt\patches\apps\pdfcraft-arm32-0.22.0.patch (made by hand for the 11-27 release; this script applies it).
#   python -I pdfcraft-arm32.py <tree>
import os, subprocess, sys
T = sys.argv[1]
PATCH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'patches', 'apps', 'pdfcraft-arm32-0.22.0.patch')
for check in (['--check'], []):
    subprocess.run(['git', '-c', 'core.autocrlf=false', 'apply', '-p1', '--whitespace=nowarn'] + check + [PATCH], cwd=T, check=True)
print('pdfcraft arm32 ok')
