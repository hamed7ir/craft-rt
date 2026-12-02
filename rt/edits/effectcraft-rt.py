# EffectCraft RT changes to upstream's EffectCraft v0.26.0, in three steps (each also usable alone, in this order):
#   arm32     eframe's glow renderer (OpenGL ES through ANGLE) on 32-bit Arm and in the x86 test build (`--cfg
#             craft_rt_angle`): Windows RT has no Direct3D 12 or Vulkan, and ANGLE gives the tablets OpenGL ES 2.0,
#             below wgpu's minimum. wgpu stays built (with no backend on 32-bit Arm: the wgpu patches in
#             rt\build\build.py) for the code that names it; with glow no wgpu render state reaches the app, so the
#             viewer, previews and exports composite on EffectCraft's CPU renderer, which upstream keeps as the
#             reference for its GPU compositor. The glow switch is in the UI crate too, so effectcraft-cli (it links
#             that crate, and PGO builds compile it alone) gets the same eframe. Direct3D 9 first (glutin patch); when
#             ANGLE doesn't start before the app exists, once more in a fresh process with its Direct3D 11
#             renderer, before upstream's failure message. The SAM 2 Roto Brush model (candle, whose NEON code is
#             64-bit Arm only) is left out there, as upstream does for the web: the classical engine and MobileSAM
#             stay. Windows RT 8.1 programs at subsystem 6.02. (sysinfo 0.37's ntapi reads and craft-window's
#             GetDpiForWindow at craft-libs 8fa4db6: the patches in rt\build\build.py.)
#   identity  EffectCraft RT: its own name, folders (%APPDATA%\EffectCraft RT: settings, logs, crash recovery;
#             %LOCALAPPDATA%\EffectCraft RT: the disk cache), version info and update source
#             (github.com/hamed7ir/craft-rt releases).
#   debrand   no ArtCraft marks (docs/brand/LICENSE-brand.txt: a published changed version must remove them): the
#             ArtCraft mark (the Tools bar's About button, About) is EffectCraft's own app icon instead, nothing of the
#             mark embedded; the header's Discord pill is gone; About says what this build is; the community links
#             (Help, About, the start screen) point at the fork, the other apps at their Craft RT pages.
#   python -I effectcraft-rt.py <tree> [arm32] [identity] [debrand]   (no step names = all three)
import os, sys
T = sys.argv[1]
STEPS = sys.argv[2:] or ['arm32', 'identity', 'debrand']
A = 'any(target_arch = "arm", craft_rt_angle)'
NA = 'not(%s)' % A
FORK = 'https://github.com/hamed7ir/craft-rt'
ABOUT = ('EffectCraft RT is an unofficial build of EffectCraft for Windows RT 8.1 and Windows 10 on 32-bit Arm, not '
         'made by storytold. Based on EffectCraft by the ArtCraft team.')
NO_SAM2 = 'not(any(target_arch = "wasm32", target_arch = "arm", craft_rt_angle))'
SAM2_OFF = 'any(target_arch = "wasm32", target_arch = "arm", craft_rt_angle)'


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
         '# EffectCraft RT: the build\'s own cfg (craft_rt_angle: the x86 test build of the 32-bit Arm drawing path).\n'
         'unexpected_cfgs = { level = "warn", check-cfg = [\'cfg(craft_rt_angle)\'] }\n', 1),
    ])
    edit('apps/effectcraft/Cargo.toml', [
        ('[target.\'cfg(windows)\'.dependencies]\ncraft-update = { workspace = true }\n',
         '# EffectCraft RT: on 32-bit Arm (Windows RT: no Direct3D 12 or Vulkan, and ANGLE gives the tablets OpenGL ES\n'
         '# 2.0, below wgpu\'s minimum) and in the x86 test build of that path, eframe\'s glow renderer draws: OpenGL ES\n'
         '# through ANGLE; wgpu stays built. glutin: Craft RT\'s patch picks ANGLE\'s renderer.\n'
         '[target.\'cfg(%s)\'.dependencies]\n' % A +
         'eframe = { workspace = true, features = ["glow"] }\n'
         'glutin = { version = "0.32", default-features = false }   # EGL only (eframe patch 0001); RT has no WGL\n\n'
         '[target.\'cfg(windows)\'.dependencies]\ncraft-update = { workspace = true }\n', 1),
    ])
    edit('crates/ui-egui/Cargo.toml', [
        ('sys-locale = { workspace = true }\n\n[features]\n',
         'sys-locale = { workspace = true }\n\n'
         '# EffectCraft RT: eframe\'s glow renderer on 32-bit Arm and in the x86 test build, here too: effectcraft-cli\n'
         '# links this crate and PGO builds compile it alone, so it must get the same eframe as the app.\n'
         '[target.\'cfg(%s)\'.dependencies]\n' % A +
         'eframe = { workspace = true, features = ["glow"] }\n\n'
         '[features]\n', 1),
    ])
    edit('apps/effectcraft/build.rs', [
        ('    let mut res = winresource::WindowsResource::new();\n',
         '    // EffectCraft RT: Windows RT 8.1 programs at subsystem 6.02 (32-bit Arm), as 7-Zip RT, MDM RT and PdfCraft RT;\n'
         '    // this comes after the build config\'s /SUBSYSTEM:CONSOLE,6.02 for console programs, so the GUI keeps its own.\n'
         '    if std::env::var("CARGO_CFG_TARGET_ARCH").as_deref() == Ok("arm") {\n'
         '        println!("cargo:rustc-link-arg-bins=/SUBSYSTEM:WINDOWS,6.02");\n'
         '    }\n'
         '    let mut res = winresource::WindowsResource::new();\n', 1),
    ])
    edit('crates/ui-egui/src/app.rs', [
        ('    fn on_exit(&mut self) {\n',
         '    // EffectCraft RT: with eframe\'s glow renderer (32-bit Arm, x86 test build) on_exit also gets the GL context.\n'
         '    fn on_exit(&mut self, #[cfg(%s)] _gl: Option<&eframe::glow::Context>) {\n' % A, 1),
    ])
    edit('apps/effectcraft/src/main.rs', [
        ('const ICON_PNG: &[u8] = include_bytes!("../../../assets/app-icon/hicolor/256x256/apps/ai.storyteller.effectcraft.png");\n',
         'const ICON_PNG: &[u8] = include_bytes!("../../../assets/app-icon/hicolor/256x256/apps/ai.storyteller.effectcraft.png");\n\n'
         '/// EffectCraft RT: set once eframe has made the window and its OpenGL ES context (the app creator ran); a failure\n'
         '/// before that is ANGLE\'s renderer not starting, which run_desktop tries once more with its Direct3D 11 renderer.\n'
         '#[cfg(%s)]\n' % A +
         'static CRAFT_RT_APP_CREATED: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);\n', 1),
        ('        wgpu_options: wgpu_options(launch.backends),\n        ..Default::default()\n    };\n',
         '        wgpu_options: wgpu_options(launch.backends),\n'
         '        // EffectCraft RT: eframe\'s glow renderer, OpenGL ES through ANGLE (Craft RT\'s glutin patch: Direct3D 9 first\n'
         '        // there, the Tegra tablets\' renderer; Direct3D 11 in a fresh process below). No wgpu render state reaches\n'
         '        // the app, so frames composite on the CPU renderer.\n'
         '        #[cfg(%s)]\n' % A +
         '        renderer: eframe::Renderer::Glow,\n'
         '        ..Default::default()\n    };\n', 1),
        ('            log::info!("app created; the window shows after its first frame");\n',
         '            log::info!("app created; the window shows after its first frame");\n'
         '            #[cfg(%s)]\n' % A +
         '            {\n'
         '                CRAFT_RT_APP_CREATED.store(true, std::sync::atomic::Ordering::Relaxed);\n'
         '                log::info!("renderer: OpenGL ES (glow) on ANGLE, {}", match glutin::api::egl::display::craft_rt_angle() {\n'
         '                    glutin::api::egl::display::CRAFT_RT_ANGLE_D3D9 => "Direct3D 9",\n'
         '                    glutin::api::egl::display::CRAFT_RT_ANGLE_D3D11 => "Direct3D 11",\n'
         '                    glutin::api::egl::display::CRAFT_RT_ANGLE_D3D11_9_3 => "Direct3D 11 at feature level 9_3",\n'
         '                    _ => "its default renderer",\n'
         '                });\n'
         '            }\n', 1),
        ('    if let Err(e) = &result {\n        if on_gl {\n',
         '    // EffectCraft RT: OpenGL ES on ANGLE\'s Direct3D 9 renderer didn\'t start (the app was never created: not a\n'
         '    // Tegra?): once more, in a fresh process (winit makes one event loop per process), on its Direct3D 11\n'
         '    // renderer (feature level 9_3 GPUs such as Adreno), unless CRAFT_ANGLE picked one by hand. That launch is no\n'
         '    // crash, so the launch guard\'s marker goes first (else the new process would say it switched to OpenGL).\n'
         '    #[cfg(%s)]\n' % A +
         '    if let Err(e) = &result\n'
         '        && !CRAFT_RT_APP_CREATED.load(std::sync::atomic::Ordering::Relaxed)\n'
         '        && std::env::var_os("CRAFT_ANGLE").is_none()\n'
         '        && glutin::api::egl::display::craft_rt_angle() == glutin::api::egl::display::CRAFT_RT_ANGLE_D3D9\n'
         '    {\n'
         '        log::error!("graphics: OpenGL ES on ANGLE\'s Direct3D 9 renderer didn\'t start ({e}); trying its Direct3D 11 renderer");\n'
         '        launch_guard::opengl_failed(effectcraft_host::config_dir().as_deref());\n'
         '        if let Ok(exe) = std::env::current_exe() {\n'
         '            match std::process::Command::new(exe).args(arguments).env("CRAFT_ANGLE", "d3d11").spawn() {\n'
         '                Ok(_) => {\n'
         '                    nightly_session::finish_once(&session_after_loop, unclean_notice_shown.load(std::sync::atomic::Ordering::Relaxed));\n'
         '                    return Ok(());\n'
         '                }\n'
         '                Err(error) => log::error!("could not start again with Direct3D 11: {error}"),\n'
         '            }\n'
         '        }\n'
         '    }\n'
         '    if let Err(e) = &result {\n        if on_gl {\n', 1),
        ('    fn on_exit(&mut self) {\n        // macOS terminates after this hook without returning from run_native (#341).\n',
         '    // EffectCraft RT: with eframe\'s glow renderer (32-bit Arm, x86 test build) on_exit also gets the GL context.\n'
         '    fn on_exit(&mut self, #[cfg(%s)] _gl: Option<&eframe::glow::Context>) {\n' % A +
         '        // macOS terminates after this hook without returning from run_native (#341).\n', 1),
        ('            self.app.on_exit();\n',
         '            #[cfg(%s)]\n' % A +
         '            self.app.on_exit(None);\n'
         '            #[cfg(%s)]\n' % NA +
         '            self.app.on_exit();\n', 1),
    ])
    # SAM 2 (candle): empty on 32-bit Arm, as upstream makes it for wasm32
    edit('crates/sam2/Cargo.toml', [
        ('[target.\'cfg(not(target_arch = "wasm32"))\'.dependencies]\n',
         '# EffectCraft RT: and on 32-bit Arm (and the x86 test build of it): candle\'s NEON code is 64-bit Arm only.\n'
         '[target.\'cfg(%s)\'.dependencies]\n' % NO_SAM2, 1),
    ])
    edit('crates/sam2/src/lib.rs', [
        ('#![cfg(not(target_arch = "wasm32"))]\n',
         '// EffectCraft RT: empty on 32-bit Arm too (candle\'s NEON code is 64-bit Arm only).\n'
         '#![cfg(%s)]\n' % NO_SAM2, 1),
    ])
    edit('crates/engine/src/analysis/models.rs', [
        ('    // SAM 2 runs on candle and is native only; every other model loads through the registry.\n'
         '    #[cfg(not(target_arch = "wasm32"))]\n',
         '    // SAM 2 runs on candle and is native only; every other model loads through the registry.\n'
         '    // EffectCraft RT: not on 32-bit Arm (no SAM 2 there: candle\'s NEON code is 64-bit Arm only).\n'
         '    #[cfg(%s)]\n' % NO_SAM2, 1),
        ('    models_for_platform(task, cfg!(target_arch = "wasm32"))\n',
         '    // EffectCraft RT: no SAM 2 sizes listed on 32-bit Arm either (as on the web).\n'
         '    models_for_platform(task, cfg!(%s))\n' % SAM2_OFF, 1),
        ('        #[cfg(not(target_arch = "wasm32"))]\n'
         '        let (recommended, hint) = (effectcraft_sam2::mask::recommended().id == m.id, effectcraft_sam2::mask::hint(m.id));\n'
         '        #[cfg(target_arch = "wasm32")]\n'
         '        let (recommended, hint) = (false, None::<String>);\n',
         '        #[cfg(%s)]\n' % NO_SAM2 +
         '        let (recommended, hint) = (effectcraft_sam2::mask::recommended().id == m.id, effectcraft_sam2::mask::hint(m.id));\n'
         '        #[cfg(%s)]\n' % SAM2_OFF +
         '        let (recommended, hint) = (false, None::<String>);\n', 1),
    ])
    edit('apps/effectcraft-cli/src/main.rs', [
        ('    let installed_sam2 = effectcraft_sam2::mask::SIZES.iter().find_map(|m| session.model_path(m));\n'
         '    let sam2: Option<std::sync::Arc<dyn MaskModel>> =\n'
         '        bench_weights("--sam2", args.opt("--sam2"), installed_sam2, |bytes| effectcraft_sam2::mask::load(bytes).map(|m| m as std::sync::Arc<dyn MaskModel>))?;\n',
         '    #[cfg(%s)]\n' % NA +
         '    let installed_sam2 = effectcraft_sam2::mask::SIZES.iter().find_map(|m| session.model_path(m));\n'
         '    #[cfg(%s)]\n' % NA +
         '    let sam2: Option<std::sync::Arc<dyn MaskModel>> =\n'
         '        bench_weights("--sam2", args.opt("--sam2"), installed_sam2, |bytes| effectcraft_sam2::mask::load(bytes).map(|m| m as std::sync::Arc<dyn MaskModel>))?;\n'
         '    // EffectCraft RT: no SAM 2 on 32-bit Arm (candle\'s NEON code is 64-bit Arm only).\n'
         '    #[cfg(%s)]\n' % A +
         '    let sam2: Option<std::sync::Arc<dyn MaskModel>> = None;\n', 1),
    ])


def identity():
    edit('crates/ui-egui/src/channel.rs', [
        ('        LaunchIdentity::Stable => "EffectCraft",\n',
         '        // EffectCraft RT: the unofficial build\'s own name (window title, About, eframe\'s app name).\n'
         '        LaunchIdentity::Stable => "EffectCraft RT",\n', 1),
    ])
    edit('crates/ui-egui/src/framework.rs', [
        ('Host::builder(AppInfo { id: "effectcraft", name: "EffectCraft", version: env!("CARGO_PKG_VERSION") })',
         'Host::builder(AppInfo { id: "effectcraft", name: "EffectCraft RT", version: env!("CARGO_PKG_VERSION") })', 1),
    ])
    edit('crates/host/src/app_dirs.rs', [
        ('        return env("APPDATA").map(|a| PathBuf::from(a).join("EffectCraft"));\n',
         '        // EffectCraft RT: its own folder, so it never mixes with an official EffectCraft\'s settings.\n'
         '        return env("APPDATA").map(|a| PathBuf::from(a).join("EffectCraft RT"));\n', 1),
    ])
    edit('crates/render/src/disk_cache.rs', [
        ('        return PathBuf::from(l).join("EffectCraft").join("Disk Cache");\n',
         '        // EffectCraft RT: its own folder, beside its own settings.\n'
         '        return PathBuf::from(l).join("EffectCraft RT").join("Disk Cache");\n', 1),
    ])
    edit('crates/ui-egui/src/lib.rs', [
        ('    accent: Some([0xe0, 0x36, 0x8f]),\n    ..craft_update::suite::EFFECTCRAFT\n',
         '    accent: Some([0xe0, 0x36, 0x8f]),\n'
         '    // EffectCraft RT: updates come from the fork\'s releases, never the official builds (no 32-bit Arm ones).\n'
         '    name: "EffectCraft RT",\n'
         '    developer: "Hamed Ghorbani (unofficial build)",\n'
         '    repo: "hamed7ir/craft-rt",\n'
         '    ..craft_update::suite::EFFECTCRAFT\n', 1),
    ])
    edit('apps/effectcraft/build.rs', [
        ('.set("ProductName", if nightly { "EffectCraft Nightly" } else { "EffectCraft" })',
         '.set("ProductName", if nightly { "EffectCraft Nightly" } else { "EffectCraft RT" })\n'
         '        .set("CompanyName", "EffectCraft RT (unofficial build)")', 1),
        ('.set("FileDescription", if nightly { "EffectCraft Nightly motion graphics" } else { "EffectCraft motion graphics and visual effects" })',
         '.set("FileDescription", if nightly { "EffectCraft Nightly motion graphics" } else { "EffectCraft RT motion graphics and visual effects" })', 1),
    ])
    edit('apps/effectcraft/src/main.rs', [
        ('            println!("effectcraft {}", env!("CARGO_PKG_VERSION"));\n',
         '            println!("EffectCraft RT {}", env!("CARGO_PKG_VERSION"));\n', 1),
        # the start-up failure says where this build's problems go
        ('"EffectCraft couldn\'t start its window: {e}\\n\\n{next}Updating the graphics driver often helps. If it keeps happening, please report it at https://github.com/storytold/effectcraft/issues with this message."',
         '"EffectCraft RT couldn\'t start its window: {e}\\n\\n{next}Updating the graphics driver often helps. If it keeps happening, please report it at %s/issues with this message."' % FORK, 1),
        ('    file_dialogs::message("EffectCraft", message);\n',
         '    file_dialogs::message("EffectCraft RT", message);\n', 1),
    ])


def debrand():
    edit('crates/engine/src/home/links.rs', [
        ('pub const DISCORD: &str = "https://discord.gg/artcraft";\n'
         'pub const WEBSITE: &str = "https://getartcraft.com";\n'
         'pub const APP_PAGE: &str = "https://getartcraft.com/apps/effectcraft";\n',
         '// EffectCraft RT: the fork\'s pages instead of ArtCraft\'s site and community (no ArtCraft marks in a changed\n'
         '// build, docs/brand/LICENSE-brand.txt); GITHUB and ISSUES stay upstream\'s. The command ids stay.\n'
         'pub const DISCORD: &str = "%s/issues";\n' % FORK +
         'pub const WEBSITE: &str = "%s";\n' % FORK +
         'pub const APP_PAGE: &str = "%s/tree/main/apps/effectcraft";\n' % FORK, 1),
        ('    format!("https://getartcraft.com/apps/{slug}")\n',
         '    // EffectCraft RT: the other apps\' Craft RT pages.\n'
         '    format!("%s/tree/main/apps/{slug}")\n' % FORK, 1),
    ])
    edit('crates/engine/src/cmd/help.rs', [
        ('cmd!("help.discord", "Join the ArtCraft Discord...", ["Help"]',
         'cmd!("help.discord", "Report an EffectCraft RT Problem...", ["Help"]', 1),
        ('cmd!("help.website", "ArtCraft Website", ["Help"]', 'cmd!("help.website", "Craft RT on GitHub", ["Help"]', 1),
        ('cmd!("help.appPage", "EffectCraft Home Page", ["Help"]', 'cmd!("help.appPage", "EffectCraft RT Page", ["Help"]', 1),
        # upstream's tutorials are on ArtCraft's site: its docs on GitHub instead
        ('cmd!("help.onlineTutorials", "Online Tutorials...", ["Help"], None, "{}", always, |s, _| open(s, links::APP_PAGE.into())),',
         'cmd!("help.onlineTutorials", "Online Tutorials...", ["Help"], None, "{}", always, |s, _| open(s, format!("{}/tree/main/docs", links::GITHUB))),', 1),
        ('            "Other ArtCraft Apps",\n', '            "Other Craft RT Apps",\n', 1),
    ])
    edit('crates/engine/src/menus.rs', [
        ('  Join the ArtCraft Discord... | help.discord\n', '  Report an EffectCraft RT Problem... | help.discord\n', 1),
        ('  ArtCraft Website | help.website\n  EffectCraft Home Page | help.appPage\n',
         '  Craft RT on GitHub | help.website\n  EffectCraft RT Page | help.appPage\n', 1),
    ])
    edit('crates/ui-egui/src/header.rs', [
        ('/// The ArtCraft mark as supplied in `docs/brand` (the README\'s and getartcraft.com\'s logo; used\n'
         '/// unmodified, see `docs/brand/LICENSE-brand.txt`).\n'
         'static ARTCRAFT_MARK: &[u8] = include_bytes!("../../../docs/brand/artcraft-mark.png");\n',
         '/// EffectCraft RT: EffectCraft\'s own app icon (assets/app-icon, MIT OR Apache-2.0) where upstream draws the ArtCraft\n'
         '/// mark: a changed build carries no ArtCraft marks (docs/brand/LICENSE-brand.txt).\n'
         'static LOGO: &[u8] = include_bytes!("../../../assets/app-icon/hicolor/256x256/apps/ai.storyteller.effectcraft.png");\n', 1),
        ('image::load_from_memory_with_format(ARTCRAFT_MARK, image::ImageFormat::Png)',
         'image::load_from_memory_with_format(LOGO, image::ImageFormat::Png)', 1),
        ('    // The pill fits its label (icon, gap, text) with even padding: it was a fixed 104 px with the\n'
         '    // text at its left, which left a wide gap on the right (#581).\n'
         '    let label = p.layout_no_wrap(tr("Discord").to_string(), Tokens::semibold(12.0), Color32::WHITE);\n'
         '    let discord = Rect::from_min_max(pos2(rx - (10.0 + 14.0 + 6.0 + label.size().x + 12.0), cy - 13.0), pos2(rx, cy + 13.0));\n'
         '    let dresp = ui.interact(discord, egui::Id::unique("hdr-discord"), Sense::click());\n'
         '    let dc = Color32::from_rgb(0x58, 0x65, 0xf2);\n'
         '    p.rect_filled(discord, 13.0, if dresp.hovered() { dc.gamma_multiply(1.2) } else { dc });\n'
         '    icons::paint(p, Rect::from_center_size(pos2(discord.min.x + 17.0, cy), vec2(14.0, 14.0)), Icon::Chat, Color32::WHITE);\n'
         '    p.galley(pos2(discord.min.x + 30.0, cy - label.size().y / 2.0), label, Color32::WHITE);\n'
         '    app.auto.add("header.discord", discord, "Join the ArtCraft Discord");\n'
         '    if dresp.on_hover_text(tr("Join the ArtCraft community on Discord")).clicked() {\n'
         '        let _ = app.session.execute("help.discord", json!({}));\n'
         '    }\n'
         '    rx = discord.min.x - 6.0;\n',
         '    // EffectCraft RT: no ArtCraft Discord pill (brand license); the GitHub and page buttons stay.\n'
         '    let _ = p;\n', 1),
        ('("hdr-web", Icon::Globe, "EffectCraft on getartcraft.com", "help.appPage")',
         '("hdr-web", Icon::Globe, "EffectCraft RT", "help.appPage")', 1),
    ])
    edit('crates/ui-egui/src/panels/dialogs.rs', [
        ('    ui.label(tr("A clean-room, open-source compositor for motion graphics and visual effects: native on macOS, Windows and Linux, and in the browser. Part of the ArtCraft family of creative apps."));\n',
         '    ui.label(tr("A clean-room, open-source compositor for motion graphics and visual effects: native on macOS, Windows and Linux, and in the browser."));\n'
         '    // EffectCraft RT: what this build is, instead of the ArtCraft family line (brand license).\n'
         '    ui.label("%s");\n' % ABOUT, 1),
        ('        (Icon::Chat, "Join the ArtCraft Discord", effectcraft_engine::links::DISCORD, "help.discord"),\n'
         '        (Icon::Globe, "ArtCraft website", effectcraft_engine::links::WEBSITE, "help.website"),\n'
         '        (Icon::Sparkle, "EffectCraft home page", effectcraft_engine::links::APP_PAGE, "help.appPage"),\n',
         '        // EffectCraft RT: the fork\'s links, not ArtCraft\'s Discord and site (brand license).\n'
         '        (Icon::Chat, "Report a problem with EffectCraft RT", effectcraft_engine::links::DISCORD, "help.discord"),\n'
         '        (Icon::Globe, "Craft RT on GitHub", effectcraft_engine::links::WEBSITE, "help.website"),\n'
         '        (Icon::Sparkle, "EffectCraft RT", effectcraft_engine::links::APP_PAGE, "help.appPage"),\n', 1),
    ])
    edit('crates/ui-egui/src/panels/home.rs', [
        ('        (Icon::Chat, "Join the ArtCraft Discord", "help.discord"),\n'
         '        (Icon::Globe, "getartcraft.com", "help.website"),\n'
         '        (Icon::Globe, "EffectCraft home page", "help.appPage"),\n',
         '        // EffectCraft RT: the fork\'s links (brand license); the command ids stay.\n'
         '        (Icon::Chat, "Report a problem", "help.discord"),\n'
         '        (Icon::Globe, "Craft RT on GitHub", "help.website"),\n'
         '        (Icon::Globe, "EffectCraft RT", "help.appPage"),\n', 1),
        ('tr("More ArtCraft apps")', 'tr("More Craft RT apps")', 1),
    ])


for step in STEPS:
    {'arm32': arm32, 'identity': identity, 'debrand': debrand}[step]()
print('effectcraft rt: ' + ', '.join(STEPS) + ' ok')
