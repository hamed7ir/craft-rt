# LightCraft RT changes to upstream's LightCraft v0.22.0, in three steps (each also usable alone, in this order):
#   arm32     the window on eframe's glow renderer (OpenGL ES through ANGLE) on 32-bit Arm and in the x86 test build
#             (`--cfg craft_rt_angle`): Windows RT has no Direct3D 12 or Vulkan, and ANGLE gives the tablets OpenGL
#             ES 2.0, below wgpu's minimum. Upstream already ships glow as the last window renderer of its chain
#             (window_gpu.rs); here it is the only one. GPU compute is off there too: photos develop on the CPU
#             pipeline, which upstream keeps as the reference. wgpu stays built (with no backend on 32-bit Arm, the
#             wgpu patches in rt\build\build.py). Direct3D 9 first (glutin patch); when ANGLE doesn't start before the
#             window came up, once more in a fresh process with its Direct3D 11 renderer (before upstream's relaunch
#             with the next renderer, of which there is none here). No AI masks there (SAM 3 through candle: the
#             model doesn't fit a 32-bit tablet, and candle-core's NEON code is aarch64-only). Windows RT 8.1
#             programs at subsystem 6.02.
#   identity  LightCraft RT: its own name, settings folder (%APPDATA%\LightCraft RT: settings, logs, models), version
#             info and update source (github.com/hamed7ir/craft-rt releases); Edit in PhotoCraft also finds
#             PhotoCraft RT where its Setup puts it.
#   debrand   no ArtCraft marks (docs/brand/LICENSE-brand.txt: a published changed version must remove them): the
#             Discord buttons (About, top bar) are gone, About says what this build is, the community links (Help,
#             About) point at the fork, and the ArtCraft website items are gone.
#   python -I lightcraft-rt.py <tree> [arm32] [identity] [debrand]   (no step names = all three)
import os, sys
T = sys.argv[1]
STEPS = sys.argv[2:] or ['arm32', 'identity', 'debrand']
A = 'any(target_arch = "arm", craft_rt_angle)'
NA = 'not(%s)' % A
FORK = 'https://github.com/hamed7ir/craft-rt'
ABOUT = ('LightCraft RT is an unofficial build of LightCraft for Windows RT 8.1 and Windows 10 on 32-bit Arm, not made '
         'by storytold. Based on LightCraft by the ArtCraft team.')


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
        ('[workspace.lints.rust]\nunsafe_code = "deny"\n',
         '[workspace.lints.rust]\nunsafe_code = "deny"\n'
         '# LightCraft RT: the build\'s own cfg (craft_rt_angle: the x86 test build of the 32-bit Arm drawing path).\n'
         'unexpected_cfgs = { level = "warn", check-cfg = [\'cfg(craft_rt_angle)\'] }\n', 1),
    ])
    edit('apps/lightcraft/Cargo.toml', [
        ('lightcraft-engine = { workspace = true, features = ["sam"] }\n',
         'lightcraft-engine = { workspace = true }\n', 1),
        ('[target.\'cfg(windows)\'.dependencies]\ncraft-update = { workspace = true }\n',
         '# LightCraft RT: AI masks (SAM 3, through candle) only where upstream builds them: on 32-bit Arm the model is\n'
         '# larger than the tablets\' memory and the address space, and candle-core 0.11\'s NEON code is aarch64-only.\n'
         '# The engine runs without them as in upstream\'s web and CLI builds.\n'
         '[target.\'cfg(%s)\'.dependencies]\n' % NA +
         'lightcraft-engine = { workspace = true, features = ["sam"] }\n\n'
         '# LightCraft RT: glutin for Craft RT\'s patch (which ANGLE renderer started) on 32-bit Arm and in the x86 test\n'
         '# build of that path, where eframe\'s glow renderer draws the window.\n'
         '[target.\'cfg(%s)\'.dependencies]\n' % A +
         'glutin = { version = "0.32", default-features = false }   # EGL only (eframe patch 0001); RT has no WGL\n\n'
         '[target.\'cfg(windows)\'.dependencies]\ncraft-update = { workspace = true }\n', 1),
    ])
    edit('crates/wincolor/src/lib.rs', [
        ('        match monitor_id(&device) {\n'
         '            Some(id) => wcs_profile(&id),\n'
         '            None => icm_profile(&device).map_or(MonitorColor::Unknown, MonitorColor::Profile),\n',
         '        match monitor_id(&device) {\n'
         '            // LightCraft RT: Windows Color System only where its DLL is (delay-loaded, see mscms_present)\n'
         '            Some(id) if mscms_present() => wcs_profile(&id),\n'
         '            _ => icm_profile(&device).map_or(MonitorColor::Unknown, MonitorColor::Profile),\n', 1),
        ('    /// The GDI device name (`\\\\.\\DISPLAY1`) of the monitor showing `hwnd`, NUL-terminated.\n',
         '    /// LightCraft RT: mscms.dll (Windows Color System) is delay-loaded (apps/lightcraft/build.rs) because the\n'
         '    /// Windows RT 8.1 DLLs it was checked against don\'t list it, and a delay-loaded DLL that is missing ends the\n'
         '    /// program at its first call. Without it the profile comes from GDI\'s ICM, as when no monitor id is known.\n'
         '    fn mscms_present() -> bool {\n'
         '        std::env::var_os("SystemRoot").is_some_and(|root| std::path::Path::new(&root).join("System32").join("mscms.dll").is_file())\n'
         '    }\n\n'
         '    /// The GDI device name (`\\\\.\\DISPLAY1`) of the monitor showing `hwnd`, NUL-terminated.\n', 1),
    ])
    edit('apps/lightcraft/build.rs', [
        ('    let mut res = winresource::WindowsResource::new();\n',
         '    // LightCraft RT: Windows Color System (mscms.dll: the screen\'s colour profile) delay-loaded, as the printing\n'
         '    // DLLs in PdfCraft RT: the Windows RT 8.1 DLLs it was checked against don\'t list it (wincolor checks first).\n'
         '    if std::env::var("CARGO_CFG_TARGET_ENV").as_deref() == Ok("msvc") {\n'
         '        println!("cargo:rustc-link-arg-bins=/DELAYLOAD:mscms.dll");\n'
         '        println!("cargo:rustc-link-arg-bins=delayimp.lib");\n'
         '    }\n'
         '    // LightCraft RT: Windows RT 8.1 programs at subsystem 6.02 (32-bit Arm), as 7-Zip RT, MDM RT and PdfCraft RT;\n'
         '    // this comes after the build config\'s /SUBSYSTEM:CONSOLE,6.02 for console programs, so the GUI keeps its own.\n'
         '    if std::env::var("CARGO_CFG_TARGET_ARCH").as_deref() == Ok("arm") {\n'
         '        println!("cargo:rustc-link-arg-bins=/SUBSYSTEM:WINDOWS,6.02");\n'
         '    }\n'
         '    let mut res = winresource::WindowsResource::new();\n', 1),
    ])
    edit('apps/lightcraft/src/window_gpu.rs', [
        ('pub fn choose(files: &Files, compose_window: bool) -> Chosen {\n',
         'pub fn choose(files: &Files, compose_window: bool) -> Chosen {\n'
         '    // LightCraft RT: on 32-bit Arm (no Direct3D 12 or Vulkan; ANGLE\'s OpenGL ES 2.0 is below wgpu\'s minimum)\n'
         '    // and in the x86 test build of that path the window is always drawn by eframe\'s glow renderer, OpenGL\n'
         '    // ES through ANGLE: no chain to probe. A marker a failed start left is cleared (main starts the next try).\n'
         '    #[cfg(%s)]\n' % A +
         '    {\n'
         '        let _ = (files.take_failed(), compose_window);\n'
         '        log::info!("window: renderer glow (OpenGL ES through ANGLE)");\n'
         '        return Chosen { renderer: eframe::Renderer::Glow, wgpu_options: base_options(), which: WindowRenderer::Glow, notice: None };\n'
         '    }\n', 1),
    ])
    edit('apps/lightcraft/src/main.rs', [
        ('    let gpu_on = prefs.as_ref().is_none_or(|u| u.settings.gpu) && gpu_crash.is_none();\n',
         '    // LightCraft RT: no GPU compute on 32-bit Arm (no wgpu backend there) or in its x86 test build: the CPU\n'
         '    // pipeline develops every photo.\n'
         '    let gpu_on = prefs.as_ref().is_none_or(|u| u.settings.gpu) && gpu_crash.is_none() && !cfg!(%s);\n' % A, 1),
        ('                if let Some(ui) = prefs {\n                    app.ui = ui;\n                }\n',
         '                if let Some(ui) = prefs {\n                    app.ui = ui;\n                }\n'
         '                // LightCraft RT: GPU rendering off as a setting too (the UI applies it at start-up): photos develop\n'
         '                // on the CPU without a wgpu adapter search, so no "no graphics processor found" notice each start.\n'
         '                #[cfg(%s)]\n' % A +
         '                {\n'
         '                    app.ui.settings.gpu = false;\n'
         '                }\n', 1),
        ('                win_files_app.started(window_renderer);\n',
         '                win_files_app.started(window_renderer);\n'
         '                #[cfg(%s)]\n' % A +
         '                log::info!("renderer: OpenGL ES (glow) on ANGLE, {}", match glutin::api::egl::display::craft_rt_angle() {\n'
         '                    glutin::api::egl::display::CRAFT_RT_ANGLE_D3D9 => "Direct3D 9",\n'
         '                    glutin::api::egl::display::CRAFT_RT_ANGLE_D3D11 => "Direct3D 11",\n'
         '                    glutin::api::egl::display::CRAFT_RT_ANGLE_D3D11_9_3 => "Direct3D 11 at feature level 9_3",\n'
         '                    _ => "its default renderer",\n'
         '                });\n', 1),
        ('        let finish = || nightly_session::finish_once(&session_state, notice_shown.load(std::sync::atomic::Ordering::Relaxed));\n',
         '        let finish = || nightly_session::finish_once(&session_state, notice_shown.load(std::sync::atomic::Ordering::Relaxed));\n'
         '        // LightCraft RT: OpenGL ES on ANGLE\'s Direct3D 9 renderer didn\'t start (not a Tegra?): once more, in a\n'
         '        // fresh process (winit makes one event loop per process), on its Direct3D 11 renderer (feature level 9_3\n'
         '        // GPUs such as Adreno), unless CRAFT_ANGLE picked one by hand.\n'
         '        #[cfg(%s)]\n' % A +
         '        if std::env::var_os("CRAFT_ANGLE").is_none()\n'
         '            && glutin::api::egl::display::craft_rt_angle() == glutin::api::egl::display::CRAFT_RT_ANGLE_D3D9\n'
         '        {\n'
         '            log::error!("graphics: OpenGL ES on ANGLE\'s Direct3D 9 renderer didn\'t start ({e}); trying its Direct3D 11 renderer");\n'
         '            if let Ok(exe) = std::env::current_exe() {\n'
         '                finish();\n'
         '                match std::process::Command::new(exe).args(std::env::args_os().skip(1)).env("CRAFT_ANGLE", "d3d11").spawn() {\n'
         '                    Ok(_) => return Ok(()),\n'
         '                    Err(error) => log::error!("could not start again with Direct3D 11: {error}"),\n'
         '                }\n'
         '            }\n'
         '        }\n', 1),
    ])


def identity():
    edit('crates/ui-egui/src/channel.rs', [
        ('pub const APP_NAME: &str = "LightCraft";\n',
         '// LightCraft RT: the unofficial build\'s own name (window title, About, eframe\'s app name).\n'
         'pub const APP_NAME: &str = "LightCraft RT";\n', 1),
    ])
    edit('crates/engine/src/config.rs', [
        ('        Platform::Windows => env("APPDATA").map(|a| PathBuf::from(a).join("LightCraft")),\n',
         '        // LightCraft RT: its own folder, so it never mixes with an official LightCraft\'s settings.\n'
         '        Platform::Windows => env("APPDATA").map(|a| PathBuf::from(a).join("LightCraft RT")),\n', 1),
    ])
    edit('crates/ui-egui/src/lib.rs', [
        ('    accent: Some([0xf2, 0xa5, 0x16]),\n    ..craft_update::suite::LIGHTCRAFT\n',
         '    accent: Some([0xf2, 0xa5, 0x16]),\n'
         '    // LightCraft RT: updates come from the fork\'s releases, never the official builds (no 32-bit Arm ones).\n'
         '    name: "LightCraft RT",\n'
         '    developer: "Hamed Ghorbani (unofficial build)",\n'
         '    repo: "hamed7ir/craft-rt",\n'
         '    ..craft_update::suite::LIGHTCRAFT\n', 1),
    ])
    edit('apps/lightcraft/build.rs', [
        ('.set("ProductName", if nightly { "LightCraft Nightly" } else { "LightCraft" })',
         '.set("ProductName", if nightly { "LightCraft Nightly" } else { "LightCraft RT" })\n'
         '        .set("CompanyName", "LightCraft RT (unofficial build)")', 1),
        ('if nightly { "LightCraft Nightly photo library and raw developer" } else { "LightCraft photo library and raw developer" },',
         'if nightly { "LightCraft Nightly photo library and raw developer" } else { "LightCraft RT photo library and raw developer" },', 1),
    ])
    edit('apps/lightcraft/src/main.rs', [
        ('writeln!(std::io::stdout(), "LightCraft {}", build_flavor::version(',
         'writeln!(std::io::stdout(), "LightCraft RT {}", build_flavor::version(', 1),
    ])
    edit('apps/lightcraft/src/editors.rs', [
        ('    let mut out: Vec<PathBuf> = Vec::new();\n'
         '    out.extend(install_dir.map(|d| Path::new(&d).join("photocraft.exe")));\n',
         '    let mut out: Vec<PathBuf> = Vec::new();\n'
         '    // LightCraft RT: PhotoCraft RT first, where its per-user Setup puts it (the 32-bit Arm PhotoCraft).\n'
         '    out.extend(env("LOCALAPPDATA").map(|d| Path::new(&d).join("Programs").join("PhotoCraft RT").join("photocraft.exe")));\n'
         '    out.extend(install_dir.map(|d| Path::new(&d).join("photocraft.exe")));\n', 1),
        ('"PhotoCraft isn\'t installed. Get it from getartcraft.com/apps/photocraft, or give where it is in Settings → External Editing."',
         '"PhotoCraft isn\'t installed. PhotoCraft RT is at github.com/hamed7ir/craft-rt, or give where PhotoCraft is in Settings → External Editing."', 1),
    ])


def debrand():
    edit('crates/ui-egui/src/links.rs', [
        ('/// The ArtCraft community Discord.\n'
         'pub const DISCORD: &str = "https://discord.gg/artcraft";\n'
         '/// The ArtCraft website.\n'
         'pub const WEBSITE: &str = "https://getartcraft.com";\n'
         '/// This app\'s page on the ArtCraft website.\n'
         'pub const APP_PAGE: &str = "https://getartcraft.com/apps/lightcraft";\n',
         '// LightCraft RT: the fork\'s page instead of ArtCraft\'s site and community (no ArtCraft marks in a changed\n'
         '// build, docs/brand/LICENSE-brand.txt); GITHUB, HELP and FEEDBACK stay upstream\'s. The command ids stay.\n'
         '/// Problems with LightCraft RT.\n'
         'pub const DISCORD: &str = "%s/issues";\n' % FORK +
         '/// LightCraft RT\'s page.\n'
         'pub const WEBSITE: &str = "%s";\n' % FORK +
         '/// LightCraft RT\'s page.\n'
         'pub const APP_PAGE: &str = "%s";\n' % FORK, 1),
        ('    ("app.discord", "Join the ArtCraft Discord…", DISCORD),\n'
         '    ("app.website", "LightCraft Website", APP_PAGE),\n'
         '    ("app.github", "LightCraft on GitHub", GITHUB),\n'
         '    ("app.artcraft", "ArtCraft Website", WEBSITE),\n',
         '    ("app.discord", "Report a LightCraft RT Problem…", DISCORD),\n'
         '    ("app.website", "LightCraft RT on GitHub", APP_PAGE),\n'
         '    ("app.github", "LightCraft on GitHub", GITHUB),\n'
         '    ("app.artcraft", "LightCraft RT Website", WEBSITE),\n', 1),
    ])
    edit('crates/ui-egui/src/menus/ui_commands.rs', [
        ('    ("app.discord", "Join the ArtCraft Discord…", None, "Help"),\n',
         '    ("app.discord", "Report a LightCraft RT Problem…", None, "Help"),\n', 1),
        ('    ("app.artcraft", "ArtCraft Website", None, "Help"),\n',
         '    ("app.artcraft", "LightCraft RT Website", None, "Help"),\n', 1),
    ])
    edit('crates/ui-egui/src/menus/menubar.rs', [
        ('            "app.discord",\n'
         '            "app.feedback",\n'
         '            "---",\n'
         '            "app.website",\n'
         '            "app.github",\n'
         '            "app.artcraft",\n'
         '            "---",\n',
         '            // LightCraft RT: the fork\'s page and problems, upstream\'s feedback and source; no ArtCraft\n'
         '            // Discord or website items (brand license).\n'
         '            "app.website",\n'
         '            "app.discord",\n'
         '            "---",\n'
         '            "app.feedback",\n'
         '            "app.github",\n'
         '            "---",\n', 1),
    ])
    edit('crates/ui-egui/src/panels/topbar.rs', [
        ('        ("discord", Icon::Chat, "Join the ArtCraft community on Discord", "app.discord"),\n',
         '        // LightCraft RT: no ArtCraft Discord button in the bar (brand license).\n', 1),
    ])
    edit('crates/ui-egui/src/dialogs.rs', [
        ('            let r = crate::button::Button::new("Join the ArtCraft Discord")\n'
         '                .primary()\n'
         '                .large()\n'
         '                .min_width(260.0)\n'
         '                .widget("button:aboutDiscord")\n'
         '                .tooltip(crate::links::DISCORD)\n'
         '                .show(ui);\n'
         '            if r.clicked() {\n'
         '                let _ = crate::links::open(app, crate::links::DISCORD);\n'
         '            }\n'
         '            ui.add_space(6.0);\n'
         '            for (label, url) in [\n'
         '                ("LightCraft website", crate::links::APP_PAGE),\n'
         '                ("Source code on GitHub", crate::links::GITHUB),\n'
         '                ("ArtCraft — more creative apps", crate::links::WEBSITE),\n'
         '            ] {\n'
         '                let r = ui.link(crate::i18n::tr(label)).on_hover_text(url);\n',
         '            // LightCraft RT: what this build is and the fork\'s page instead of ArtCraft\'s Discord and site (no\n'
         '            // ArtCraft marks in a changed build: brand license).\n'
         '            ui.label("%s");\n' % ABOUT +
         '            ui.add_space(6.0);\n'
         '            for (label, url) in [\n'
         '                ("LightCraft RT on GitHub (report problems)", crate::links::APP_PAGE),\n'
         '                ("Source code on GitHub", crate::links::GITHUB),\n'
         '            ] {\n'
         '                let r = ui.link(crate::i18n::tr(label)).on_hover_text(url);\n', 1),
    ])


for step in STEPS:
    {'arm32': arm32, 'identity': identity, 'debrand': debrand}[step]()
print('lightcraft rt: ' + ', '.join(STEPS) + ' ok')
