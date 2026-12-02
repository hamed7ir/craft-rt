# Craft RT: patches for wgpu 30.0.1 / wgpu-core 30.0.1 / wgpu-hal 30.0.1 build.rs: no Direct3D 12, Vulkan or GL
# backend on 32-bit Arm Windows (Windows RT has no D3D12 and no Vulkan; ANGLE's OpenGL ES there is 2.0 and wgpu's GL
# backend needs 3.0) nor in the x86 test build of that path. wgpu builds without any backend on native ("wgpu_core
# is currently always enabled, even if there's no backend enabled at all"): an Instance then finds no adapter, and
# PhotoCraft draws through the CPU compositor with eframe's glow renderer. The crates' code and features are not
# touched, only the cfg aliases their build scripts emit.
#   python -I make-wgpu-patches.py <cargo registry cache dir> <work dir> <patches\crates dir>
import os, subprocess, sys, tarfile

cache, work, out = sys.argv[1:4]
NOT_RT = 'not(all(windows, any(target_arch = "arm", target_arch = "x86")))'
EDITS = {
    'wgpu-hal-30.0.1': [
        ('dx12: { all(target_os = "windows", feature = "dx12") },',
         'dx12: { all(target_os = "windows", feature = "dx12", %s) },' % NOT_RT),
        ('gles: { all(feature = "gles") },', 'gles: { all(feature = "gles", %s) },' % NOT_RT),
        ('vulkan: { all(not(target_arch = "wasm32"), feature = "vulkan") },',
         'vulkan: { all(not(target_arch = "wasm32"), feature = "vulkan", %s) },' % NOT_RT),
        ('        gles_with_std: { all(\n            feature = "gles",\n', '        gles_with_std: { all(\n            gles,\n'),
    ],
    'wgpu-core-30.0.1': [
        ('dx12: { all(target_os = "windows", feature = "dx12") },',
         'dx12: { all(target_os = "windows", feature = "dx12", %s) },' % NOT_RT),
        ('            all(windows_linux_android, feature = "gles"), // Regular GLES',
         '            all(windows_linux_android, feature = "gles", %s), // Regular GLES' % NOT_RT),
        ('            all(windows_linux_android, feature = "vulkan"), // Regular Vulkan',
         '            all(windows_linux_android, feature = "vulkan", %s), // Regular Vulkan' % NOT_RT),
    ],
    'wgpu-30.0.1': [
        ('dx12: { all(target_os = "windows", feature = "dx12") },',
         'dx12: { all(target_os = "windows", feature = "dx12", %s) },' % NOT_RT),
        ('all(any(windows, target_os = "linux", target_os = "android", target_os = "freebsd"), feature = "vulkan"),',
         'all(any(windows, target_os = "linux", target_os = "android", target_os = "freebsd"), feature = "vulkan", %s),' % NOT_RT),
        ('all(any(windows, target_os = "linux", target_os = "android", target_os = "freebsd", Emscripten), feature = "gles"),',
         'all(any(windows, target_os = "linux", target_os = "android", target_os = "freebsd", Emscripten), feature = "gles", %s),' % NOT_RT),
        # without any backend Instance::new panics (= abort on ARM32); there an instance simply finds no adapter
        ('        if Self::enabled_backend_features().is_empty() {\n',
         '        // Craft RT: Windows RT builds have no backend on purpose; an instance then finds no adapter.\n'
         '        if Self::enabled_backend_features().is_empty() && !cfg!(all(windows, any(target_arch = "arm", target_arch = "x86"))) {\n',
         'src/api/instance.rs'),
    ],
}
for crate, edits in EDITS.items():
    base = os.path.join(work, crate + '-patch')
    for d in ('a', 'b'):
        os.makedirs(os.path.join(base, d), exist_ok=True)
        with tarfile.open(os.path.join(cache, crate + '.crate'), 'r:gz') as t:
            t.extractall(os.path.join(base, d), filter='data')
    diff = ''
    for rel in sorted({e[2] if len(e) > 2 else 'build.rs' for e in edits}):
        p = os.path.join(base, 'b', crate, rel)
        s = open(p, encoding='utf-8', newline='').read()
        for e in edits:
            if (e[2] if len(e) > 2 else 'build.rs') != rel:
                continue
            old, new = e[0], e[1]
            assert s.count(old) == 1, (crate, rel, old[:60], s.count(old))
            s = s.replace(old, new)
        open(p, 'w', encoding='utf-8', newline='').write(s)
        d = subprocess.run(['git', 'diff', '--no-index', '--src-prefix=a/', '--dst-prefix=b/',
                            'a/%s/%s' % (crate, rel), 'b/%s/%s' % (crate, rel)],
                           cwd=base, capture_output=True, text=True).stdout
        diff += d.replace('a/a/%s/' % crate, 'a/').replace('b/b/%s/' % crate, 'b/')
    with open(os.path.join(out, crate + '.patch'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(diff)
    print('%s.patch: %d lines' % (crate, diff.count('\n')))
