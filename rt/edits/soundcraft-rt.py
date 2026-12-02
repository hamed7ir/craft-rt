# SoundCraft RT changes to upstream's SoundCraft v0.21.0, in three steps (each also usable alone, in this order):
#   arm32     eframe's glow renderer (OpenGL ES through ANGLE) on 32-bit Arm and in the x86 test build (`--cfg
#             craft_rt_angle`) instead of wgpu (Windows RT has no Direct3D 12 or Vulkan, and ANGLE gives the tablets
#             OpenGL ES 2.0, below wgpu's minimum); wgpu is only set up in apps/soundcraft (graphics.rs, main.rs), the
#             timeline and mixer are plain egui. Direct3D 9 first (glutin patch); when ANGLE doesn't start before the
#             app exists, once more in a fresh process with its Direct3D 11 renderer. Windows RT 8.1 programs at
#             subsystem 6.02. (cpal's and midir's windows 0.62 and accesskit_windows 0.35.2 are patched in
#             rt\build\build.py; SoundCraft doesn't print.)
#   identity  SoundCraft RT: its own name, data folder (%APPDATA%\SoundCraft RT: preferences, autosave, presets, logs),
#             version info and update source (github.com/hamed7ir/craft-rt releases).
#   debrand   no ArtCraft marks (docs/brand/LICENSE-brand.txt: a published changed version must remove them): About
#             says what this build is and points at the fork instead of ArtCraft's site and Discord.
#   python -I soundcraft-rt.py <tree> [arm32] [identity] [debrand]   (no step names = all three)
import os, sys
T = sys.argv[1]
STEPS = sys.argv[2:] or ['arm32', 'identity', 'debrand']
A = 'any(target_arch = "arm", craft_rt_angle)'
NA = 'not(%s)' % A
FORK = 'https://github.com/hamed7ir/craft-rt'
ABOUT = ('SoundCraft RT is an unofficial build of SoundCraft for Windows RT 8.1 and Windows 10 on 32-bit Arm, not made '
         'by storytold. Based on SoundCraft by the ArtCraft team.')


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
         '# SoundCraft RT: the build\'s own cfg (craft_rt_angle: the x86 test build of the 32-bit Arm drawing path).\n'
         'unexpected_cfgs = { level = "warn", check-cfg = [\'cfg(craft_rt_angle)\'] }\n', 1),
    ])
    edit('apps/soundcraft/Cargo.toml', [
        ('eframe = { workspace = true, features = ["default_fonts", "wgpu", "accesskit", "wayland", "x11", "links", "clipboard"] }\n',
         'eframe = { workspace = true, features = ["default_fonts", "accesskit", "wayland", "x11", "links", "clipboard"] }\n', 1),
        ('[target.\'cfg(not(target_arch = "wasm32"))\'.dependencies]\nrfd.workspace = true\n',
         '# SoundCraft RT: wgpu draws wherever upstream builds; on 32-bit Arm (Windows RT: no Direct3D 12 or Vulkan, and\n'
         '# ANGLE gives the tablets OpenGL ES 2.0, below wgpu\'s minimum) and in the x86 test build of that path, eframe\'s\n'
         '# glow renderer draws: OpenGL ES through ANGLE. glutin: Craft RT\'s patch picks ANGLE\'s renderer.\n'
         '[target.\'cfg(%s)\'.dependencies]\n' % NA +
         'eframe = { workspace = true, features = ["wgpu"] }\n\n'
         '[target.\'cfg(%s)\'.dependencies]\n' % A +
         'eframe = { workspace = true, features = ["glow"] }\n'
         'glutin = { version = "0.32", default-features = false }   # EGL only (eframe patch 0001); RT has no WGL\n\n'
         '[target.\'cfg(not(target_arch = "wasm32"))\'.dependencies]\nrfd.workspace = true\n', 1),
    ])
    edit('apps/soundcraft/build.rs', [
        ('    let mut res = winresource::WindowsResource::new();\n',
         '    // SoundCraft RT: Windows RT 8.1 programs at subsystem 6.02 (32-bit Arm), as 7-Zip RT, MDM RT and PdfCraft RT;\n'
         '    // this comes after the build config\'s /SUBSYSTEM:CONSOLE,6.02 for console programs, so the GUI keeps its own.\n'
         '    if std::env::var("CARGO_CFG_TARGET_ARCH").as_deref() == Ok("arm") {\n'
         '        println!("cargo:rustc-link-arg-bins=/SUBSYSTEM:WINDOWS,6.02");\n'
         '    }\n'
         '    let mut res = winresource::WindowsResource::new();\n', 1),
    ])
    edit('apps/soundcraft/src/main.rs', [
        ('#[cfg(any(target_os = "windows", test))]\nmod graphics;\n',
         '// SoundCraft RT: wgpu\'s setup; no wgpu on 32-bit Arm (eframe\'s glow renderer there).\n'
         '#[cfg(all(any(target_os = "windows", test), %s))]\nmod graphics;\n' % NA, 1),
        ('mod switch;\n\nuse env::Env;\n',
         'mod switch;\n\n'
         '/// SoundCraft RT: set once eframe has made the window and its OpenGL ES context (the app creator ran); a failure\n'
         '/// before that is ANGLE\'s renderer not starting, which main tries once more with its Direct3D 11 renderer.\n'
         '#[cfg(%s)]\n' % A +
         'static CRAFT_RT_APP_CREATED: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);\n\n'
         'use env::Env;\n', 1),
        ('    fn on_exit(&mut self) {\n',
         '    // SoundCraft RT: with eframe\'s glow renderer (32-bit Arm, x86 test build) on_exit also gets the GL context.\n'
         '    fn on_exit(&mut self, #[cfg(%s)] _gl: Option<&eframe::glow::Context>) {\n' % A, 1),
        ('    #[cfg(target_os = "windows")]\n    graphics::configure(&mut options, eframe::wgpu::Backends::from_env(), eframe::wgpu::Dx12Compiler::from_env());\n',
         '    #[cfg(all(target_os = "windows", %s))]\n' % NA +
         '    graphics::configure(&mut options, eframe::wgpu::Backends::from_env(), eframe::wgpu::Dx12Compiler::from_env());\n'
         '    // SoundCraft RT: no wgpu on 32-bit Arm: eframe\'s glow renderer, OpenGL ES through ANGLE (Craft RT\'s glutin\n'
         '    // patch: Direct3D 9 first there, the Tegra tablets\' renderer; Direct3D 11 in a fresh process below).\n'
         '    #[cfg(%s)]\n' % A +
         '    {\n'
         '        options.renderer = eframe::Renderer::Glow;\n'
         '    }\n', 1),
        ('        Box::new(move |cc| {\n            soundcraft_ui_egui::framework::install(&cc.egui_ctx, forced_x11)?;\n',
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
         '            soundcraft_ui_egui::framework::install(&cc.egui_ctx, forced_x11)?;\n', 1),
        ('    nightly_session::finish_once(&nightly_session, unclean_notice_shown.load(std::sync::atomic::Ordering::Relaxed));\n'
         '    result\n}\n',
         '    nightly_session::finish_once(&nightly_session, unclean_notice_shown.load(std::sync::atomic::Ordering::Relaxed));\n'
         '    // SoundCraft RT: OpenGL ES on ANGLE\'s Direct3D 9 renderer didn\'t start (the app was never created: not a\n'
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
        ('        LaunchIdentity::Stable => "SoundCraft",\n',
         '        // SoundCraft RT: the unofficial build\'s own name (window title, About, eframe\'s app name).\n'
         '        LaunchIdentity::Stable => "SoundCraft RT",\n', 1),
    ])
    edit('crates/ui-egui/src/framework.rs', [
        ('Host::builder(AppInfo { id: "soundcraft", name: "SoundCraft", version: env!("CARGO_PKG_VERSION") })',
         'Host::builder(AppInfo { id: "soundcraft", name: "SoundCraft RT", version: env!("CARGO_PKG_VERSION") })', 1),
    ])
    edit('apps/soundcraft/src/config.rs', [
        ('        Platform::Windows => env("APPDATA").map(|a| PathBuf::from(a).join("SoundCraft")),\n',
         '        // SoundCraft RT: its own folder, so it never mixes with an official SoundCraft\'s settings.\n'
         '        Platform::Windows => env("APPDATA").map(|a| PathBuf::from(a).join("SoundCraft RT")),\n', 1),
    ])
    edit('crates/ui-egui/src/lib.rs', [
        ('    accent: Some([0x1f, 0xa5, 0xc9]),\n    ..craft_update::suite::SOUNDCRAFT\n',
         '    accent: Some([0x1f, 0xa5, 0xc9]),\n'
         '    // SoundCraft RT: updates come from the fork\'s releases, never the official builds (no 32-bit Arm ones).\n'
         '    name: "SoundCraft RT",\n'
         '    developer: "Hamed Ghorbani (unofficial build)",\n'
         '    repo: "hamed7ir/craft-rt",\n'
         '    ..craft_update::suite::SOUNDCRAFT\n', 1),
    ])
    edit('apps/soundcraft/build.rs', [
        ('.set("ProductName", if nightly { "SoundCraft Nightly" } else { "SoundCraft" })',
         '.set("ProductName", if nightly { "SoundCraft Nightly" } else { "SoundCraft RT" })', 1),
        ('.set("FileDescription", if nightly { "SoundCraft Nightly digital audio workstation" } else { "SoundCraft digital audio workstation" })',
         '.set("FileDescription", if nightly { "SoundCraft Nightly digital audio workstation" } else { "SoundCraft RT digital audio workstation" })', 1),
        ('.set("CompanyName", "Learning Machines LLC")', '.set("CompanyName", "SoundCraft RT (unofficial build)")', 1),
    ])
    edit('apps/soundcraft/src/main.rs', [
        ('writeln!(std::io::stdout(), "SoundCraft {}", build_flavor::version(',
         'writeln!(std::io::stdout(), "SoundCraft RT {}", build_flavor::version(', 1),
        ('    log::info!("SoundCraft {}", soundcraft_automation::args::long_version());\n',
         '    log::info!("SoundCraft RT {}", soundcraft_automation::args::long_version());\n', 1),
    ])


def debrand():
    edit('crates/ui-egui/src/panels/about.rs', [
        ('                    ui.label(crate::localization::text("An open-source digital audio workstation from the ArtCraft team."));\n'
         '                    ui.label(crate::localization::text("Dual-licensed MIT OR Apache-2.0. Made with Rust and egui."));\n'
         '                    ui.hyperlink_to("getartcraft.com/apps/soundcraft", "https://getartcraft.com/apps/soundcraft");\n'
         '                    ui.hyperlink_to(crate::localization::text("Join us on Discord"), "https://discord.gg/artcraft");\n',
         '                    // SoundCraft RT: no ArtCraft marks (brand license): plain text and the fork\'s page.\n'
         '                    ui.label("%s");\n' % ABOUT +
         '                    ui.label(crate::localization::text("Dual-licensed MIT OR Apache-2.0. Made with Rust and egui."));\n'
         '                    ui.hyperlink_to("Report problems: github.com/hamed7ir/craft-rt", "%s");\n' % FORK, 1),
    ])


for step in STEPS:
    {'arm32': arm32, 'identity': identity, 'debrand': debrand}[step]()
print('soundcraft rt: ' + ', '.join(STEPS) + ' ok')
