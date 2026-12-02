# FigCraft RT changes to upstream's FigCraft v0.19.0, in three steps (each also usable alone, in this order):
#   arm32     eframe's glow renderer (OpenGL ES through ANGLE) on 32-bit Arm and in the x86 test build (`--cfg
#             craft_rt_angle`): Windows RT has no Direct3D 12 or Vulkan, and ANGLE gives the tablets OpenGL ES 2.0,
#             below wgpu's minimum. wgpu stays built (with no backend on 32-bit Arm: the wgpu patches in
#             rt\build\build.py) for upstream's graphics plan (graphics.rs), which only restarts on wgpu errors; the
#             canvas is drawn on the CPU (figcraft-render). Direct3D 9 first (glutin patch); when ANGLE doesn't start
#             before the app exists, once more in a fresh process with its Direct3D 11 renderer, before the plan's own
#             error report. Live sessions' TLS and certificate (collab-net) on aws-lc-rs instead of ring there: ring
#             has no ARM32 Windows assembly. Windows RT 8.1 programs at subsystem 6.02. (craft-window's
#             GetDpiForWindow at craft-libs d00725a: the git patch in rt\build\build.py.)
#   identity  FigCraft RT: its own name, settings folder (%APPDATA%\FigCraft RT: preferences, recovery copies,
#             plugins; FIGCRAFT_CONFIG_DIR still overrides), version info and update source (github.com/hamed7ir/
#             figcraft-rt releases).
#   debrand   no ArtCraft marks (docs/brand/LICENSE-brand.txt: a published changed version must remove them): About
#             says what this build is and points at the fork instead of ArtCraft's site and Discord; Help opens
#             upstream's documentation instead of ArtCraft's app page.
#   python -I figcraft-rt.py <tree> [arm32] [identity] [debrand]   (no step names = all three)
import os, sys
T = sys.argv[1]
STEPS = sys.argv[2:] or ['arm32', 'identity', 'debrand']
A = 'any(target_arch = "arm", craft_rt_angle)'
NA = 'not(%s)' % A
FORK = 'https://github.com/hamed7ir/craft-rt'
ABOUT = ('FigCraft RT is an unofficial build of FigCraft for Windows RT 8.1 and Windows 10 on 32-bit Arm, not made '
         'by storytold. Based on FigCraft by the ArtCraft team.')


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
         '# FigCraft RT: the build\'s own cfg (craft_rt_angle: the x86 test build of the 32-bit Arm drawing path).\n'
         'unexpected_cfgs = { level = "warn", check-cfg = [\'cfg(craft_rt_angle)\'] }\n', 1),
    ])
    edit('apps/figcraft/Cargo.toml', [
        ('[target.\'cfg(windows)\'.dependencies]\ncraft-update = { workspace = true }\n',
         '# FigCraft RT: on 32-bit Arm (Windows RT: no Direct3D 12 or Vulkan, and ANGLE gives the tablets OpenGL ES 2.0,\n'
         '# below wgpu\'s minimum) and in the x86 test build of that path, eframe\'s glow renderer draws: OpenGL ES\n'
         '# through ANGLE; wgpu stays built for the graphics plan. glutin: Craft RT\'s patch picks ANGLE\'s renderer.\n'
         '[target.\'cfg(%s)\'.dependencies]\n' % A +
         'eframe = { workspace = true, features = ["glow"] }\n'
         'glutin = { version = "0.32", default-features = false }   # EGL only (eframe patch 0001); RT has no WGL\n\n'
         '[target.\'cfg(windows)\'.dependencies]\ncraft-update = { workspace = true }\n', 1),
    ])
    edit('crates/collab-net/Cargo.toml', [
        ('# reader/writer stream (`tls.rs`), so not tungstenite\'s single-owner TLS stream.\n'
         'rustls = { version = "0.23", default-features = false, features = ["std", "ring", "tls12", "logging"] }\n',
         '# reader/writer stream (`tls.rs`), so not tungstenite\'s single-owner TLS stream. (FigCraft RT: rustls and\n'
         '# its provider are in the target tables below.)\n', 1),
        ('# A hosting app\'s own Ed25519 certificate (`cert.rs`): the provider rustls already uses.\nring = "0.17"\n',
         '\n# FigCraft RT: ring wherever upstream builds; on 32-bit Arm (ring has no ARM32 Windows assembly: undefined\n'
         '# ring_core_* symbols at link time) and in its x86 test build, aws-lc-rs, whose API is ring\'s (cert.rs names it\n'
         '# `ring`), as craft-update\'s ureq is patched to.\n'
         '[target.\'cfg(all(not(target_arch = "wasm32"), %s))\'.dependencies]\n' % NA +
         'rustls = { version = "0.23", default-features = false, features = ["std", "ring", "tls12", "logging"] }\n'
         '# A hosting app\'s own Ed25519 certificate (`cert.rs`): the provider rustls already uses.\n'
         'ring = "0.17"\n\n'
         '[target.\'cfg(%s)\'.dependencies]\n' % A +
         'rustls = { version = "0.23", default-features = false, features = ["std", "aws_lc_rs", "tls12", "logging"] }\n'
         'aws-lc-rs = "1"\n', 1),
    ])
    edit('crates/collab-net/src/cert.rs', [
        ('use std::sync::Arc;\n\nuse ring::rand::{SecureRandom, SystemRandom};\n',
         'use std::sync::Arc;\n\n'
         '// FigCraft RT: aws-lc-rs (ring\'s API) on 32-bit Arm and in its x86 test build (see Cargo.toml).\n'
         '#[cfg(%s)]\n' % A +
         'use aws_lc_rs as ring;\n'
         'use ring::rand::{SecureRandom, SystemRandom};\n', 1),
        ('ServerConfig::builder_with_provider(Arc::new(rustls::crypto::ring::default_provider()))',
         'ServerConfig::builder_with_provider(crate::tls::provider())', 1),
    ])
    edit('crates/collab-net/src/tls.rs', [
        ('/// The ring provider every connection uses.\nfn provider() -> Arc<CryptoProvider> {\n'
         '    Arc::new(rustls::crypto::ring::default_provider())\n}\n',
         '/// The ring provider every connection uses (and the session certificate\'s server, `cert.rs`). FigCraft RT:\n'
         '/// aws-lc-rs\'s on 32-bit Arm and in its x86 test build (ring has no ARM32 Windows assembly).\n'
         'pub(crate) fn provider() -> Arc<CryptoProvider> {\n'
         '    #[cfg(%s)]\n' % NA +
         '    let provider = rustls::crypto::ring::default_provider();\n'
         '    #[cfg(%s)]\n' % A +
         '    let provider = rustls::crypto::aws_lc_rs::default_provider();\n'
         '    Arc::new(provider)\n}\n', 1),
    ])
    edit('apps/figcraft/build.rs', [
        ('        let mut res = winresource::WindowsResource::new();\n',
         '        // FigCraft RT: Windows RT 8.1 programs at subsystem 6.02 (32-bit Arm), as 7-Zip RT, MDM RT and PdfCraft RT;\n'
         '        // this comes after the build config\'s /SUBSYSTEM:CONSOLE,6.02 for console programs, so the GUI keeps its own.\n'
         '        if std::env::var("CARGO_CFG_TARGET_ARCH").as_deref() == Ok("arm") {\n'
         '            println!("cargo:rustc-link-arg-bins=/SUBSYSTEM:WINDOWS,6.02");\n'
         '        }\n'
         '        let mut res = winresource::WindowsResource::new();\n', 1),
    ])
    edit('apps/figcraft/src/main.rs', [
        ('mod startup;\nmod window_frame;\n',
         'mod startup;\nmod window_frame;\n\n'
         '/// FigCraft RT: set once eframe has made the window and its OpenGL ES context (the app creator ran); a failure\n'
         '/// before that is ANGLE\'s renderer not starting, which main tries once more with its Direct3D 11 renderer.\n'
         '#[cfg(%s)]\n' % A +
         'static CRAFT_RT_APP_CREATED: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);\n', 1),
        ('    fn on_exit(&mut self) {\n',
         '    // FigCraft RT: with eframe\'s glow renderer (32-bit Arm, x86 test build) on_exit also gets the GL context.\n'
         '    fn on_exit(&mut self, #[cfg(%s)] _gl: Option<&eframe::glow::Context>) {\n' % A, 1),
        ('    let graphics = graphics::Plan::configure(&mut options.wgpu_options);\n',
         '    let graphics = graphics::Plan::configure(&mut options.wgpu_options);\n'
         '    // FigCraft RT: eframe\'s glow renderer, OpenGL ES through ANGLE (Craft RT\'s glutin patch: Direct3D 9 first\n'
         '    // there, the Tegra tablets\' renderer; Direct3D 11 in a fresh process below). The wgpu plan above goes unused.\n'
         '    #[cfg(%s)]\n' % A +
         '    {\n'
         '        options.renderer = eframe::Renderer::Glow;\n'
         '    }\n', 1),
        ('            figcraft_ui_egui::framework::install(&cc.egui_ctx)?;\n',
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
         '            figcraft_ui_egui::framework::install(&cc.egui_ctx)?;\n', 1),
        ('    graphics.finish(result, frames, port.is_some())\n}\n',
         '    // FigCraft RT: OpenGL ES on ANGLE\'s Direct3D 9 renderer didn\'t start (the app was never created: not a\n'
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
         '    graphics.finish(result, frames, port.is_some())\n}\n', 1),
    ])


def identity():
    edit('crates/ui-egui/src/channel.rs', [
        ('    if is_nightly() { "FigCraft Nightly" } else { "FigCraft" }\n',
         '    // FigCraft RT: the unofficial build\'s own name (window title, About, eframe\'s app name).\n'
         '    if is_nightly() { "FigCraft Nightly" } else { "FigCraft RT" }\n', 1),
    ])
    edit('crates/ui-egui/src/framework.rs', [
        ('Host::builder(AppInfo { id: "figcraft", name: "FigCraft", version: env!("CARGO_PKG_VERSION") })',
         'Host::builder(AppInfo { id: "figcraft", name: "FigCraft RT", version: env!("CARGO_PKG_VERSION") })', 1),
    ])
    edit('apps/figcraft/src/services.rs', [
        ('    let resolved = craft_settings::paths::resolve(APP_ID, &Portable::DEFAULT, &Location::Auto, probe);\n',
         '    // FigCraft RT: its own folder name, so it never mixes with an official FigCraft\'s settings; the app id (and\n'
         '    // with it FIGCRAFT_CONFIG_DIR) stays.\n'
         '    let resolved = craft_settings::paths::resolve_named(APP_ID, "FigCraft RT", &Portable::DEFAULT, &Location::Auto, probe);\n', 1),
        ('        (Rule::Portable, Some(dir), Some(platform)) => seed(dir, &platform.join(APP_ID)),\n',
         '        (Rule::Portable, Some(dir), Some(platform)) => seed(dir, &platform.join("FigCraft RT")),\n', 1),
    ])
    edit('crates/ui-egui/src/lib.rs', [
        ('    accent: Some([0x02, 0xda, 0x96]),\n    ..craft_update::suite::FIGCRAFT\n',
         '    accent: Some([0x02, 0xda, 0x96]),\n'
         '    // FigCraft RT: updates come from the fork\'s releases, never the official builds (no 32-bit Arm ones).\n'
         '    name: "FigCraft RT",\n'
         '    developer: "Hamed Ghorbani (unofficial build)",\n'
         '    repo: "hamed7ir/craft-rt",\n'
         '    ..craft_update::suite::FIGCRAFT\n', 1),
    ])
    edit('apps/figcraft/build.rs', [
        ('res.set("ProductName", if nightly { "FigCraft Nightly" } else { "FigCraft" })',
         'res.set("ProductName", if nightly { "FigCraft Nightly" } else { "FigCraft RT" })', 1),
        ('if nightly { "FigCraft Nightly interface design and prototyping" } else { "FigCraft" })',
         'if nightly { "FigCraft Nightly interface design and prototyping" } else { "FigCraft RT interface design and prototyping" })', 1),
        ('.set("CompanyName", "ArtCraft")', '.set("CompanyName", "FigCraft RT (unofficial build)")', 1),
    ])
    edit('apps/figcraft/src/main.rs', [
        ('writeln!(std::io::stdout(), "FigCraft {}", build_flavor::version(',
         'writeln!(std::io::stdout(), "FigCraft RT {}", build_flavor::version(', 1),
    ])


def debrand():
    edit('crates/ui-egui/src/dialogs.rs', [
        ('    ui.label(tr(\n'
         '        "Interface design and prototyping. A free, open-source, clean-room design tool written from scratch in Rust, part of the ArtCraft Crafting Apps.",\n'
         '    ));\n'
         '    ui.add_space(8.0);\n'
         '    ui.hyperlink_to("getartcraft.com/apps/figcraft", "https://getartcraft.com/apps/figcraft");\n'
         '    ui.hyperlink_to(tr("Join us on Discord"), "https://discord.gg/artcraft");\n',
         '    // FigCraft RT: what this build is and the fork\'s page instead of ArtCraft\'s suite line, site and Discord (no\n'
         '    // ArtCraft marks in a changed build: brand license). The licence line below stays.\n'
         '    ui.label("%s");\n' % ABOUT +
         '    ui.add_space(8.0);\n'
         '    ui.hyperlink_to("Report problems: github.com/hamed7ir/craft-rt", "%s");\n' % FORK +
         '    ui.hyperlink_to("Upstream source: github.com/storytold/figcraft", "https://github.com/storytold/figcraft");\n', 1),
    ])
    edit('crates/ui-egui/src/app/commands.rs', [
        ('                "open.help" => self.services.open_url("https://getartcraft.com/apps/figcraft"),\n',
         '                // FigCraft RT: upstream\'s documentation, not its ArtCraft app page (brand license).\n'
         '                "open.help" => self.services.open_url("https://github.com/storytold/figcraft/tree/main/docs"),\n', 1),
    ])


for step in STEPS:
    {'arm32': arm32, 'identity': identity, 'debrand': debrand}[step]()
print('figcraft rt: ' + ', '.join(STEPS) + ' ok')
