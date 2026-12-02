# CADCraft RT changes to upstream's CADCraft v0.21.0, in three steps (each also usable alone, in this order):
#   arm32     eframe's glow renderer (OpenGL ES through ANGLE) on 32-bit Arm and in the x86 test build (`--cfg
#             craft_rt_angle`): Windows RT has no Direct3D 12 or Vulkan, and ANGLE gives the tablets OpenGL ES 2.0,
#             below wgpu's minimum. wgpu stays built (with no backend on 32-bit Arm, as for PhotoCraft RT: the
#             wgpu patches in rt\build\build.py) because the canvas's GPU path names it; with glow no wgpu render
#             state reaches the app, so the canvas draws on its CPU path, which upstream keeps for that case.
#             Direct3D 9 first (glutin patch); when ANGLE doesn't start before the app exists, once more in a fresh
#             process with its Direct3D 11 renderer (the single-instance socket is AF_UNIX: none on Windows RT 8.1
#             or Windows 10 15035, so that start never hands off). Windows RT 8.1 programs at subsystem 6.02.
#   identity  CADCraft RT: its own name, folders (%APPDATA%\CADCraft RT: settings, logs, autosave, workspace, and
#             eframe's storage too; %LOCALAPPDATA%\CADCraft RT: the single-instance socket), version info and update
#             source (github.com/hamed7ir/craft-rt releases).
#   debrand   no ArtCraft marks (docs/brand/LICENSE-brand.txt: a published changed version must remove them): About
#             says what this build is and points at the fork instead of ArtCraft's site and Discord.
#   python -I cadcraft-rt.py <tree> [arm32] [identity] [debrand]   (no step names = all three)
import os, sys
T = sys.argv[1]
STEPS = sys.argv[2:] or ['arm32', 'identity', 'debrand']
A = 'any(target_arch = "arm", craft_rt_angle)'
NA = 'not(%s)' % A
FORK = 'https://github.com/hamed7ir/craft-rt'
ABOUT = ('CADCraft RT is an unofficial build of CADCraft for Windows RT 8.1 and Windows 10 on 32-bit Arm, not made '
         'by storytold. Based on CADCraft by the ArtCraft team.')


def edit(path, pairs):
    p = os.path.join(T, path)
    s = open(p, encoding='utf-8', newline='').read()
    crlf = '\r\n' in s                  # an upstream file checked out with CRLF (a `* text=auto` repository)
    for old, new, n in pairs:
        if crlf:
            old, new = old.replace('\n', '\r\n'), new.replace('\n', '\r\n')
        k = s.count(old)
        assert k == n, (path, old[:70], k)
        s = s.replace(old, new)
    open(p, 'w', encoding='utf-8', newline='').write(s)


def arm32():
    edit('Cargo.toml', [
        ('[workspace.lints.rust]\nunsafe_code = "forbid"\n',
         '[workspace.lints.rust]\nunsafe_code = "forbid"\n'
         '# CADCraft RT: the build\'s own cfg (craft_rt_angle: the x86 test build of the 32-bit Arm drawing path).\n'
         'unexpected_cfgs = { level = "warn", check-cfg = [\'cfg(craft_rt_angle)\'] }\n', 1),
    ])
    edit('apps/cadcraft/Cargo.toml', [
        ('[target.\'cfg(not(target_arch = "wasm32"))\'.dependencies]\ncraft-update = { workspace = true }\n',
         '# CADCraft RT: on 32-bit Arm (Windows RT: no Direct3D 12 or Vulkan, and ANGLE gives the tablets OpenGL ES 2.0,\n'
         '# below wgpu\'s minimum) and in the x86 test build of that path, eframe\'s glow renderer draws: OpenGL ES\n'
         '# through ANGLE; wgpu stays built for the code that names it. glutin: Craft RT\'s patch picks ANGLE\'s renderer.\n'
         '[target.\'cfg(%s)\'.dependencies]\n' % A +
         'eframe = { workspace = true, features = ["glow"] }\n'
         'glutin = { version = "0.32", default-features = false }   # EGL only (eframe patch 0001); RT has no WGL\n\n'
         '[target.\'cfg(not(target_arch = "wasm32"))\'.dependencies]\ncraft-update = { workspace = true }\n', 1),
    ])
    edit('apps/cadcraft/build.rs', [
        ('    let mut res = winresource::WindowsResource::new();\n',
         '    // CADCraft RT: Windows RT 8.1 programs at subsystem 6.02 (32-bit Arm), as 7-Zip RT, MDM RT and PdfCraft RT;\n'
         '    // this comes after the build config\'s /SUBSYSTEM:CONSOLE,6.02 for console programs, so the GUI keeps its own.\n'
         '    if std::env::var("CARGO_CFG_TARGET_ARCH").as_deref() == Ok("arm") {\n'
         '        println!("cargo:rustc-link-arg-bins=/SUBSYSTEM:WINDOWS,6.02");\n'
         '    }\n'
         '    let mut res = winresource::WindowsResource::new();\n', 1),
    ])
    edit('apps/cadcraft/src/main.rs', [
        ('mod workspace;\n\nuse cadcraft_engine::Session;\n',
         'mod workspace;\n\n'
         '/// CADCraft RT: set once eframe has made the window and its OpenGL ES context (the app creator ran); a failure\n'
         '/// before that is ANGLE\'s renderer not starting, which main tries once more with its Direct3D 11 renderer.\n'
         '#[cfg(%s)]\n' % A +
         'static CRAFT_RT_APP_CREATED: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);\n\n'
         'use cadcraft_engine::Session;\n', 1),
        ('    fn on_exit(&mut self) {\n',
         '    // CADCraft RT: with eframe\'s glow renderer (32-bit Arm, x86 test build) on_exit also gets the GL context.\n'
         '    fn on_exit(&mut self, #[cfg(%s)] _gl: Option<&eframe::glow::Context>) {\n' % A, 1),
        ('    // winit has no file drag-and-drop on Wayland (only on X11), so dropping files from the file\n',
         '    // CADCraft RT: eframe\'s glow renderer, OpenGL ES through ANGLE (Craft RT\'s glutin patch: Direct3D 9 first\n'
         '    // there, the Tegra tablets\' renderer; Direct3D 11 in a fresh process below). No wgpu render state reaches\n'
         '    // the app then, so the canvas draws on its CPU path; the wgpu settings above go unused.\n'
         '    #[cfg(%s)]\n' % A +
         '    {\n'
         '        options.renderer = eframe::Renderer::Glow;\n'
         '    }\n'
         '    // winit has no file drag-and-drop on Wayland (only on X11), so dropping files from the file\n', 1),
        ('        Box::new(move |cc| {\n            cadcraft_ui_egui::framework::install(&cc.egui_ctx, forced_x11, frame.clone())?;\n',
         '        Box::new(move |cc| {\n'
         '            #[cfg(%s)]\n' % A +
         '            {\n'
         '                CRAFT_RT_APP_CREATED.store(true, std::sync::atomic::Ordering::Relaxed);\n'
         '                log::info!("renderer: OpenGL ES (glow) on ANGLE, {}", match glutin::api::egl::display::craft_rt_angle() {\n'
         '                    glutin::api::egl::display::CRAFT_RT_ANGLE_D3D9 => "Direct3D 9",\n'
         '                    glutin::api::egl::display::CRAFT_RT_ANGLE_D3D11 => "Direct3D 11",\n'
         '                    glutin::api::egl::display::CRAFT_RT_ANGLE_D3D11_9_3 => "Direct3D 11 at feature level 9_3",\n'
         '                    _ => "its default renderer",\n'
         '                });\n'
         '            }\n'
         '            cadcraft_ui_egui::framework::install(&cc.egui_ctx, forced_x11, frame.clone())?;\n', 1),
        ('    nightly_session::finish_once(&nightly_watch, false);\n    result\n}\n',
         '    nightly_session::finish_once(&nightly_watch, false);\n'
         '    // CADCraft RT: OpenGL ES on ANGLE\'s Direct3D 9 renderer didn\'t start (the app was never created: not a\n'
         '    // Tegra?): once more, in a fresh process (winit makes one event loop per process), on its Direct3D 11\n'
         '    // renderer (feature level 9_3 GPUs such as Adreno), unless CRAFT_ANGLE picked one by hand.\n'
         '    #[cfg(%s)]\n' % A +
         '    if let Err(e) = &result\n'
         '        && !CRAFT_RT_APP_CREATED.load(std::sync::atomic::Ordering::Relaxed)\n'
         '        && std::env::var_os("CRAFT_ANGLE").is_none()\n'
         '        && glutin::api::egl::display::craft_rt_angle() == glutin::api::egl::display::CRAFT_RT_ANGLE_D3D9\n'
         '    {\n'
         '        log::error!("graphics: OpenGL ES on ANGLE\'s Direct3D 9 renderer didn\'t start ({e}); trying its Direct3D 11 renderer");\n'
         '        if let Ok(exe) = std::env::current_exe() {\n'
         '            match std::process::Command::new(exe).args(std::env::args_os().skip(1)).env("CRAFT_ANGLE", "d3d11").spawn() {\n'
         '                Ok(_) => return Ok(()),\n'
         '                Err(error) => log::error!("could not start again with Direct3D 11: {error}"),\n'
         '            }\n'
         '        }\n'
         '    }\n'
         '    result\n}\n', 1),
    ])


def identity():
    edit('crates/ui-egui/src/os_window.rs', [
        ('        LaunchIdentity::Stable => "CADCraft",\n',
         '        // CADCraft RT: the unofficial build\'s own name (window title and caption, About, eframe\'s app name).\n'
         '        LaunchIdentity::Stable => "CADCraft RT",\n', 1),
    ])
    edit('crates/ui-egui/src/framework.rs', [
        ('Host::builder(AppInfo { id: "cadcraft", name: "CADCraft", version: env!("CARGO_PKG_VERSION") })',
         'Host::builder(AppInfo { id: "cadcraft", name: "CADCraft RT", version: env!("CARGO_PKG_VERSION") })', 1),
    ])
    edit('crates/ui-egui/src/closing.rs', [
        ('        ui.label(RichText::new(crate::tl!("CADCraft")).strong());\n',
         '        // CADCraft RT: the window\'s own name (the unofficial build\'s), not a fixed "CADCraft".\n'
         '        ui.label(RichText::new(crate::os_window::drawn_name()).strong());\n', 1),
    ])
    edit('crates/engine/src/settings_dir.rs', [
        ('        set("APPDATA").map(|a| a.join("CADCraft"))\n',
         '        // CADCraft RT: its own folder, so it never mixes with an official CADCraft\'s settings.\n'
         '        set("APPDATA").map(|a| a.join("CADCraft RT"))\n', 1),
    ])
    edit('apps/cadcraft/src/single_instance.rs', [
        ('std::path::PathBuf::from(d).join("CADCraft").join(name))',
         'std::path::PathBuf::from(d).join("CADCraft RT").join(name))', 1),
    ])
    edit('apps/cadcraft/src/main.rs', [
        ('        .or_else(|| std::env::var_os("CADCRAFT_CONFIG_DIR").and_then(|_| vars.config_dir.as_ref().map(|d| d.join("app.ron"))));\n',
         '        .or_else(|| std::env::var_os("CADCRAFT_CONFIG_DIR").and_then(|_| vars.config_dir.as_ref().map(|d| d.join("app.ron"))))\n'
         '        // CADCraft RT: eframe\'s storage (window place, preferences) in the settings folder too, so one folder\n'
         '        // (%APPDATA%\\CADCraft RT) holds everything instead of a second one named after the app id.\n'
         '        .or_else(|| if cfg!(windows) { vars.config_dir.as_ref().map(|d| d.join("app.ron")) } else { None });\n', 1),
    ])
    edit('crates/ui-egui/src/lib.rs', [
        ('    accent: Some([0x3e, 0xa6, 0xe8]),\n    ..craft_update::suite::CADCRAFT\n',
         '    accent: Some([0x3e, 0xa6, 0xe8]),\n'
         '    // CADCraft RT: updates come from the fork\'s releases, never the official builds (no 32-bit Arm ones).\n'
         '    name: "CADCraft RT",\n'
         '    developer: "Hamed Ghorbani (unofficial build)",\n'
         '    repo: "hamed7ir/craft-rt",\n'
         '    ..craft_update::suite::CADCRAFT\n', 1),
    ])
    edit('apps/cadcraft/build.rs', [
        ('.set("ProductName", if nightly { "CADCraft Nightly" } else { "CADCraft" })',
         '.set("ProductName", if nightly { "CADCraft Nightly" } else { "CADCraft RT" })', 1),
        ('.set("FileDescription", if nightly { "CADCraft Nightly computer-aided design" } else { "CADCraft computer-aided design" })',
         '.set("FileDescription", if nightly { "CADCraft Nightly computer-aided design" } else { "CADCraft RT computer-aided design" })', 1),
        ('.set("CompanyName", "Learning Machines LLC")', '.set("CompanyName", "CADCraft RT (unofficial build)")', 1),
    ])


def debrand():
    edit('crates/ui-egui/src/dialogs.rs', [
        ('                    ui.label(RichText::new(crate::tl!("One of the Crafting Apps by the ArtCraft team and community.")).color(t.text_dim));\n'
         '                    ui.hyperlink_to("getartcraft.com/apps/cadcraft", "https://getartcraft.com/apps/cadcraft");\n'
         '                    ui.hyperlink_to(crate::tl!("Join us on Discord"), "https://discord.gg/artcraft");\n',
         '                    // CADCraft RT: no ArtCraft marks (brand license): plain text and the fork\'s page.\n'
         '                    ui.label(RichText::new("%s").color(t.text_dim));\n' % ABOUT +
         '                    ui.hyperlink_to("Report problems: github.com/hamed7ir/craft-rt", "%s");\n' % FORK, 1),
    ])


for step in STEPS:
    {'arm32': arm32, 'identity': identity, 'debrand': debrand}[step]()
print('cadcraft rt: ' + ', '.join(STEPS) + ' ok')
