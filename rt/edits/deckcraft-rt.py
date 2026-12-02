# DeckCraft RT changes to upstream's DeckCraft v0.20.0, in three steps (each also usable alone, in this order):
#   arm32     eframe's glow renderer (OpenGL ES through ANGLE) on 32-bit Arm and in the x86 test build (`--cfg
#             craft_rt_angle`) instead of wgpu (Windows RT has no Direct3D 12 or Vulkan, and ANGLE gives the tablets
#             OpenGL ES 2.0, below wgpu's minimum); wgpu is only set up in apps/deckcraft (graphics.rs, main.rs), slides
#             are drawn by vello_cpu. Direct3D 9 first (glutin patch); when ANGLE doesn't start before the app exists,
#             once more in a fresh process with its Direct3D 11 renderer. Windows RT 8.1 programs at subsystem 6.02.
#             (cpal's windows 0.54 is patched for ARM32 in rt\build\build.py; DeckCraft doesn't print.)
#   identity  DeckCraft RT: its own name, data folder (%APPDATA%\DeckCraft RT: settings, recovery, dictionary), version
#             info and update source (github.com/hamed7ir/craft-rt releases).
#   debrand   no ArtCraft marks (docs/brand/LICENSE-brand.txt: a published changed version must remove them): the
#             community links (engine/src/links.rs: Help, About, the File view, the CLI, MCP) point at the fork, and
#             the "Join ... on Discord" links are gone.
#   python -I deckcraft-rt.py <tree> [arm32] [identity] [debrand]   (no step names = all three)
import os, sys
T = sys.argv[1]
STEPS = sys.argv[2:] or ['arm32', 'identity', 'debrand']
A = 'any(target_arch = "arm", craft_rt_angle)'
NA = 'not(%s)' % A
FORK = 'https://github.com/hamed7ir/craft-rt'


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
         '# DeckCraft RT: the build\'s own cfg (craft_rt_angle: the x86 test build of the 32-bit Arm drawing path).\n'
         'unexpected_cfgs = { level = "warn", check-cfg = [\'cfg(craft_rt_angle)\'] }\n', 1),
    ])
    edit('apps/deckcraft/Cargo.toml', [
        ('eframe = { workspace = true, features = ["default_fonts", "wgpu", "accesskit", "clipboard", "links", "wayland", "x11"] }\n',
         'eframe = { workspace = true, features = ["default_fonts", "accesskit", "clipboard", "links", "wayland", "x11"] }\n', 1),
        ('[target.\'cfg(not(target_arch = "wasm32"))\'.dependencies]\n',
         '# DeckCraft RT: wgpu draws wherever upstream builds; on 32-bit Arm (Windows RT: no Direct3D 12 or Vulkan, and\n'
         '# ANGLE gives the tablets OpenGL ES 2.0, below wgpu\'s minimum) and in the x86 test build of that path, eframe\'s\n'
         '# glow renderer draws: OpenGL ES through ANGLE. glutin: Craft RT\'s patch picks ANGLE\'s renderer.\n'
         '[target.\'cfg(%s)\'.dependencies]\n' % NA +
         'eframe = { workspace = true, features = ["wgpu"] }\n\n'
         '[target.\'cfg(%s)\'.dependencies]\n' % A +
         'eframe = { workspace = true, features = ["glow"] }\n'
         'glutin = { version = "0.32", default-features = false }   # EGL only (eframe patch 0001); RT has no WGL\n\n'
         '[target.\'cfg(not(target_arch = "wasm32"))\'.dependencies]\n', 1),
    ])
    edit('apps/deckcraft/build.rs', [
        ('    let mut res = winresource::WindowsResource::new();\n',
         '    // DeckCraft RT: Windows RT 8.1 programs at subsystem 6.02 (32-bit Arm), as 7-Zip RT, MDM RT and PdfCraft RT;\n'
         '    // this comes after the build config\'s /SUBSYSTEM:CONSOLE,6.02 for console programs, so the GUI keeps its own.\n'
         '    if std::env::var("CARGO_CFG_TARGET_ARCH").as_deref() == Ok("arm") {\n'
         '        println!("cargo:rustc-link-arg-bins=/SUBSYSTEM:WINDOWS,6.02");\n'
         '    }\n'
         '    let mut res = winresource::WindowsResource::new();\n', 1),
    ])
    edit('apps/deckcraft/src/main.rs', [
        ('#[cfg(any(target_os = "windows", test))]\nmod graphics;\n',
         '// DeckCraft RT: wgpu\'s setup; no wgpu on 32-bit Arm (eframe\'s glow renderer there).\n'
         '#[cfg(all(any(target_os = "windows", test), %s))]\nmod graphics;\n' % NA, 1),
        ('mod profile_root;\n\nuse deckcraft_engine::Session;\n',
         'mod profile_root;\n\n'
         '/// DeckCraft RT: set once eframe has made the window and its OpenGL ES context (the app creator ran); a failure\n'
         '/// before that is ANGLE\'s renderer not starting, which main tries once more with its Direct3D 11 renderer.\n'
         '#[cfg(%s)]\n' % A +
         'static CRAFT_RT_APP_CREATED: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);\n\n'
         'use deckcraft_engine::Session;\n', 1),
        ('    fn on_exit(&mut self) {\n',
         '    // DeckCraft RT: with eframe\'s glow renderer (32-bit Arm, x86 test build) on_exit also gets the GL context.\n'
         '    fn on_exit(&mut self, #[cfg(%s)] _gl: Option<&eframe::glow::Context>) {\n' % A, 1),
        ('    #[cfg(target_os = "windows")]\n    graphics::configure(&mut options, eframe::wgpu::Backends::from_env(), eframe::wgpu::Dx12Compiler::from_env());\n',
         '    #[cfg(all(target_os = "windows", %s))]\n' % NA +
         '    graphics::configure(&mut options, eframe::wgpu::Backends::from_env(), eframe::wgpu::Dx12Compiler::from_env());\n'
         '    // DeckCraft RT: no wgpu on 32-bit Arm: eframe\'s glow renderer, OpenGL ES through ANGLE (Craft RT\'s glutin\n'
         '    // patch: Direct3D 9 first there, the Tegra tablets\' renderer; Direct3D 11 in a fresh process below).\n'
         '    #[cfg(%s)]\n' % A +
         '    {\n'
         '        options.renderer = eframe::Renderer::Glow;\n'
         '    }\n', 1),
        ('        Box::new(move |cc| {\n            deckcraft_ui_egui::framework::install(&cc.egui_ctx, x11)?;\n',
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
         '            deckcraft_ui_egui::framework::install(&cc.egui_ctx, x11)?;\n', 1),
        ('    nightly_session::finish_once(&session, notice_shown.load(std::sync::atomic::Ordering::Relaxed));\n    result\n}\n',
         '    nightly_session::finish_once(&session, notice_shown.load(std::sync::atomic::Ordering::Relaxed));\n'
         '    // DeckCraft RT: OpenGL ES on ANGLE\'s Direct3D 9 renderer didn\'t start (the app was never created: not a\n'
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
        ('        LaunchIdentity::Stable => "DeckCraft",\n',
         '        // DeckCraft RT: the unofficial build\'s own name (window titles, eframe\'s app name).\n'
         '        LaunchIdentity::Stable => "DeckCraft RT",\n', 1),
    ])
    edit('crates/ui-egui/src/flavor.rs', [
        ('    if is_nightly() { "DeckCraft Nightly" } else { "DeckCraft" }\n',
         '    // DeckCraft RT: the unofficial build\'s own name (About, titles).\n'
         '    if is_nightly() { "DeckCraft Nightly" } else { "DeckCraft RT" }\n', 1),
    ])
    edit('apps/deckcraft/src/app_dirs.rs', [
        ('        env("APPDATA").map(|a| PathBuf::from(a).join("DeckCraft"))\n',
         '        // DeckCraft RT: its own folder, so it never mixes with an official DeckCraft\'s settings.\n'
         '        env("APPDATA").map(|a| PathBuf::from(a).join("DeckCraft RT"))\n', 1),
    ])
    edit('crates/ui-egui/src/lib.rs', [
        ('    accent: Some([0xf0, 0x7a, 0x1e]),\n    ..craft_update::suite::DECKCRAFT\n',
         '    accent: Some([0xf0, 0x7a, 0x1e]),\n'
         '    // DeckCraft RT: updates come from the fork\'s releases, never the official builds (no 32-bit Arm ones).\n'
         '    name: "DeckCraft RT",\n'
         '    developer: "Hamed Ghorbani (unofficial build)",\n'
         '    repo: "hamed7ir/craft-rt",\n'
         '    ..craft_update::suite::DECKCRAFT\n', 1),
    ])
    edit('apps/deckcraft/build.rs', [
        ('.set("ProductName", if nightly { "DeckCraft Nightly" } else { "DeckCraft" })',
         '.set("ProductName", if nightly { "DeckCraft Nightly" } else { "DeckCraft RT" })', 1),
        ('.set("FileDescription", if nightly { "DeckCraft Nightly presentations" } else { "DeckCraft presentations" })',
         '.set("FileDescription", if nightly { "DeckCraft Nightly presentations" } else { "DeckCraft RT presentations" })', 1),
        ('.set("CompanyName", "Learning Machines LLC")', '.set("CompanyName", "DeckCraft RT (unofficial build)")', 1),
    ])
    edit('apps/deckcraft/src/main.rs', [
        ('writeln!(std::io::stdout(), "DeckCraft {}", build_flavor::version(',
         'writeln!(std::io::stdout(), "DeckCraft RT {}", build_flavor::version(', 1),
    ])


def debrand():
    edit('crates/engine/src/links.rs', [
        ('pub const DISCORD: &str = "https://discord.gg/artcraft";\n'
         'pub const WEBSITE: &str = "https://getartcraft.com/";\n'
         'pub const APPS: &str = "https://getartcraft.com/apps";\n'
         'pub const APP_PAGE: &str = "https://getartcraft.com/apps/deckcraft";\n',
         '// DeckCraft RT: the fork\'s page instead of ArtCraft\'s site and community (no ArtCraft marks in a changed build,\n'
         '// docs/brand/LICENSE-brand.txt); GITHUB and ISSUES below stay upstream\'s.\n'
         'pub const DISCORD: &str = "%s/issues";\n' % FORK +
         'pub const WEBSITE: &str = "%s";\n' % FORK +
         'pub const APPS: &str = "%s";\n' % FORK +
         'pub const APP_PAGE: &str = "%s";\n' % FORK, 1),
    ])
    edit('crates/ui-egui/src/backstage/files.rs', [
        ('    ui.add_space(30.0);\n    ui.hyperlink_to("Join the ArtCraft community on Discord", deckcraft_engine::links::DISCORD);\n',
         '    ui.add_space(30.0);\n'
         '    // DeckCraft RT: the fork\'s page, not ArtCraft\'s Discord (brand license).\n'
         '    ui.hyperlink_to("DeckCraft RT on GitHub", deckcraft_engine::links::APP_PAGE);\n', 1),
    ])
    edit('crates/ui-egui/src/backstage/info.rs', [
        ('            ui.hyperlink_to("Join our community on Discord", deckcraft_engine::links::DISCORD);\n',
         '            // DeckCraft RT: an unofficial build, not ArtCraft\'s community (brand license); plain text only.\n'
         '            dim(ui, "DeckCraft RT is an unofficial build of DeckCraft for Windows RT 8.1 and Windows 10 on 32-bit Arm, not made by storytold. Based on DeckCraft by the ArtCraft team.");\n'
         '            ui.hyperlink_to("Report problems: github.com/hamed7ir/craft-rt", deckcraft_engine::links::APP_PAGE);\n', 1),
    ])
    edit('crates/ui-egui/src/dialogs/about.rs', [
        ('        ui.hyperlink_to("Join our community on Discord", deckcraft_engine::links::DISCORD);\n'
         '        ui.hyperlink_to("getartcraft.com/apps/deckcraft", deckcraft_engine::links::APP_PAGE);\n',
         '        // DeckCraft RT: no ArtCraft marks (brand license): plain text and the fork\'s page. The copyright line stays.\n'
         '        ui.label("DeckCraft RT is an unofficial build of DeckCraft for Windows RT 8.1 and Windows 10 on 32-bit Arm, not made by storytold. Based on DeckCraft by the ArtCraft team.");\n'
         '        ui.hyperlink_to("Report problems: github.com/hamed7ir/craft-rt", deckcraft_engine::links::APP_PAGE);\n', 1),
    ])
    edit('crates/mcp/src/server.rs', [
        ('Community: {} (Discord), {} (app page), {} (source).', 'Unofficial build (DeckCraft RT): {} (problems), {} (the fork), {} (upstream source).', 1),
    ])
    edit('apps/deckcraft-cli/src/main.rs', [
        ('outln!("Discord   {DISCORD}\\nWebsite   {WEBSITE}\\nApp page  {APP_PAGE}\\nGitHub    {GITHUB}");',
         'let _ = (DISCORD, WEBSITE);   // DeckCraft RT: no ArtCraft community links (brand license)\n'
         '            outln!("DeckCraft RT  {APP_PAGE}\\nUpstream      {GITHUB}");', 1),
        ('eprintln!("\\nCommunity: {}  ·  {}", deckcraft_engine::links::DISCORD, deckcraft_engine::links::APP_PAGE);',
         'eprintln!("\\nDeckCraft RT (unofficial build): {}", deckcraft_engine::links::APP_PAGE);', 1),
    ])


for step in STEPS:
    {'arm32': arm32, 'identity': identity, 'debrand': debrand}[step]()
print('deckcraft rt: ' + ', '.join(STEPS) + ' ok')
