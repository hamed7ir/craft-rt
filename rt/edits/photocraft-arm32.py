# PhotoCraft RT ARM32 build changes: eframe's glow renderer (OpenGL ES through ANGLE) on 32-bit Arm and in the x86
# test build (`--cfg craft_rt_angle`), chosen explicitly (with wgpu and glow both on, eframe defaults to wgpu); wgpu
# itself stays (PhotoCraft's GPU canvas code) but is built without backends there (rt\build\make-wgpu-patches.py),
# so `cc.wgpu_render_state` is None and PhotoCraft draws through its CPU compositor ("without it the CPU path is
# used", app/gpu.rs). Windows RT 8.1 programs at subsystem 6.02. Run once: python -I photocraft-arm32.py <tree>
import os, sys
T = sys.argv[1]
A = 'any(target_arch = "arm", craft_rt_angle)'


def edit(path, pairs):
    p = os.path.join(T, path)
    s = open(p, encoding='utf-8', newline='').read()
    for old, new, n in pairs:
        k = s.count(old)
        assert k == n, (path, old[:70], k)
        s = s.replace(old, new)
    open(p, 'w', encoding='utf-8', newline='').write(s)


edit('apps/photocraft/Cargo.toml', [
    ('[target.\'cfg(target_os = "windows")\'.dependencies]\n',
     '# PhotoCraft RT: eframe\'s glow renderer (OpenGL ES through ANGLE) on 32-bit Arm and in the x86 test build of that\n'
     '# path; wgpu has no backend there (Craft RT\'s wgpu patches), so the CPU compositor draws the canvas.\n'
     '[target.\'cfg(%s)\'.dependencies]\n' % A +
     'eframe = { workspace = true, features = ["glow"] }\n\n'
     '[target.\'cfg(target_os = "windows")\'.dependencies]\n', 1),
])
edit('apps/photocraft/src/main.rs', [
    ('''        persistence_path: services::config_dir().map(|dir| dir.join("ui.ron")),
        window_builder: Some(Box::new(restored_window)),
        ..Default::default()''', '''        persistence_path: services::config_dir().map(|dir| dir.join("ui.ron")),
        window_builder: Some(Box::new(restored_window)),
        // PhotoCraft RT: OpenGL ES through ANGLE (glutin patch: Direct3D 9 first on 32-bit Arm); wgpu has no backend.
        #[cfg(%s)]
        renderer: eframe::Renderer::Glow,
        ..Default::default()''' % A, 1),
])
edit('apps/photocraft/build.rs', [
    ('''        println!("cargo:rustc-link-arg-bins=delayimp.lib");
    }
''', '''        println!("cargo:rustc-link-arg-bins=delayimp.lib");
    }
    // PhotoCraft RT: Windows RT 8.1 programs at subsystem 6.02 (32-bit Arm), as 7-Zip RT and MDM RT; this comes
    // after the build config's /SUBSYSTEM:CONSOLE,6.02 for console programs, so the GUI keeps its subsystem.
    if std::env::var("CARGO_CFG_TARGET_ARCH").as_deref() == Ok("arm") {
        println!("cargo:rustc-link-arg-bins=/SUBSYSTEM:WINDOWS,6.02");
    }
''', 1),
])
print('photocraft arm32 ok')
