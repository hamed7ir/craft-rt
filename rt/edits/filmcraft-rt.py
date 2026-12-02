# FilmCraft RT changes to upstream's FilmCraft v0.21.0, in three steps (each also usable alone, in this order):
#   arm32     eframe's glow renderer (OpenGL ES through ANGLE) on 32-bit Arm and in the x86 test build (`--cfg
#             craft_rt_angle`): Windows RT has no Direct3D 12 or Vulkan, and ANGLE gives the tablets OpenGL ES 2.0,
#             below wgpu's minimum. wgpu stays built (with no backend on 32-bit Arm: the wgpu patches in
#             rt\build\build.py) for the code that names it; with glow no wgpu render state reaches the app, so frames
#             composite on FilmCraft's own CPU compositor, which upstream keeps as the reference. The graphics test
#             start (a child process that creates a wgpu device, graphics/probe.rs) and the GPU export renderer are
#             left out there. Direct3D 9 first (glutin patch); when ANGLE doesn't start before the app exists, once
#             more in a fresh process with its Direct3D 11 renderer, before upstream's failure message. Speech to text
#             (Whisper) and the neural voices stay off (optional features; the models don't fit the tablets).
#             Windows RT 8.1 programs at subsystem 6.02. (craft-window's GetDpiForWindow at craft-libs a4db799: the
#             git patch in rt\build\build.py.)
#   identity  FilmCraft RT: its own name, data folder (%APPDATA%\FilmCraft RT: settings, autosave, logs), version info
#             and update source (github.com/hamed7ir/craft-rt releases).
#   debrand   no ArtCraft marks (docs/brand/LICENSE-brand.txt: a published changed version must remove them): the
#             ArtCraft wordmark (About, the import screen) is gone, nothing of it embedded; the header's Discord
#             button is gone; About says what this build is; the community links (Help, About, the import screen)
#             point at the fork.
#   python -I filmcraft-rt.py <tree> [arm32] [identity] [debrand]   (no step names = all three)
import os, sys
T = sys.argv[1]
STEPS = sys.argv[2:] or ['arm32', 'identity', 'debrand']
A = 'any(target_arch = "arm", craft_rt_angle)'
NA = 'not(%s)' % A
FORK = 'https://github.com/hamed7ir/craft-rt'
ABOUT = ('FilmCraft RT is an unofficial build of FilmCraft for Windows RT 8.1 and Windows 10 on 32-bit Arm, not made '
         'by storytold. Based on FilmCraft by the ArtCraft team.')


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
         '# FilmCraft RT: the build\'s own cfg (craft_rt_angle: the x86 test build of the 32-bit Arm drawing path).\n'
         'unexpected_cfgs = { level = "warn", check-cfg = [\'cfg(craft_rt_angle)\'] }\n', 1),
    ])
    edit('apps/filmcraft/Cargo.toml', [
        ('[target.\'cfg(windows)\'.dependencies]\ncraft-update = { workspace = true }\n',
         '# FilmCraft RT: on 32-bit Arm (Windows RT: no Direct3D 12 or Vulkan, and ANGLE gives the tablets OpenGL ES 2.0,\n'
         '# below wgpu\'s minimum) and in the x86 test build of that path, eframe\'s glow renderer draws: OpenGL ES\n'
         '# through ANGLE; wgpu stays built. glutin: Craft RT\'s patch picks ANGLE\'s renderer.\n'
         '[target.\'cfg(%s)\'.dependencies]\n' % A +
         'eframe = { workspace = true, features = ["glow"] }\n'
         'glutin = { version = "0.32", default-features = false }   # EGL only (eframe patch 0001); RT has no WGL\n\n'
         '[target.\'cfg(windows)\'.dependencies]\ncraft-update = { workspace = true }\n', 1),
    ])
    edit('apps/filmcraft/build.rs', [
        ('    windows::embed_resources(nightly, &built_version);\n',
         '    // FilmCraft RT: Windows RT 8.1 programs at subsystem 6.02 (32-bit Arm), as 7-Zip RT, MDM RT and PdfCraft RT;\n'
         '    // this comes after the build config\'s /SUBSYSTEM:CONSOLE,6.02 for console programs, so the GUI keeps its own.\n'
         '    if std::env::var("CARGO_CFG_TARGET_ARCH").as_deref() == Ok("arm") {\n'
         '        println!("cargo:rustc-link-arg-bins=/SUBSYSTEM:WINDOWS,6.02");\n'
         '    }\n'
         '    windows::embed_resources(nightly, &built_version);\n', 1),
    ])
    edit('crates/ui-egui/src/app.rs', [
        ('    fn on_exit(&mut self) {\n',
         '    // FilmCraft RT: with eframe\'s glow renderer (32-bit Arm, x86 test build) on_exit also gets the GL context.\n'
         '    fn on_exit(&mut self, #[cfg(%s)] _gl: Option<&eframe::glow::Context>) {\n' % A, 1),
    ])
    edit('apps/filmcraft/src/main.rs', [
        ('mod window_raise;\n',
         'mod window_raise;\n\n'
         '/// FilmCraft RT: set once eframe has made the window and its OpenGL ES context (the app creator ran); a failure\n'
         '/// before that is ANGLE\'s renderer not starting, which main tries once more with its Direct3D 11 renderer.\n'
         '#[cfg(%s)]\n' % A +
         'static CRAFT_RT_APP_CREATED: AtomicBool = AtomicBool::new(false);\n', 1),
        ('    if let Err(msg) = graphics::probe::choose(&mut graphics, launch.graphics.is_some(), backend_override.is_some(), log_file.as_deref()) {\n',
         '    // FilmCraft RT: no graphics test start on 32-bit Arm: it creates a wgpu device, and there is no wgpu backend there.\n'
         '    #[cfg(%s)]\n' % NA +
         '    if let Err(msg) = graphics::probe::choose(&mut graphics, launch.graphics.is_some(), backend_override.is_some(), log_file.as_deref()) {\n', 1),
        ('    if graphics.mode() == graphics::Mode::Default {\n        register_gpu_frame_renderer();\n    }\n',
         '    // FilmCraft RT: no GPU export renderer on 32-bit Arm (no wgpu backend): exports composite on the CPU.\n'
         '    #[cfg(%s)]\n' % NA +
         '    if graphics.mode() == graphics::Mode::Default {\n        register_gpu_frame_renderer();\n    }\n', 1),
        ('        graphics::apply(&mut options, graphics.mode(), backend_override);\n',
         '        graphics::apply(&mut options, graphics.mode(), backend_override);\n'
         '        // FilmCraft RT: eframe\'s glow renderer, OpenGL ES through ANGLE (Craft RT\'s glutin patch: Direct3D 9 first\n'
         '        // there, the Tegra tablets\' renderer; Direct3D 11 in a fresh process below). No wgpu render state reaches\n'
         '        // the app, so frames composite on the CPU compositor.\n'
         '        #[cfg(%s)]\n' % A +
         '        {\n'
         '            options.renderer = eframe::Renderer::Glow;\n'
         '        }\n', 1),
        ('        created.store(true, Ordering::Relaxed);\n',
         '        created.store(true, Ordering::Relaxed);\n'
         '        #[cfg(%s)]\n' % A +
         '        {\n'
         '            CRAFT_RT_APP_CREATED.store(true, Ordering::Relaxed);\n'
         '            log::info!("renderer: OpenGL ES (glow) on ANGLE, {}", match glutin::api::egl::display::craft_rt_angle() {\n'
         '                glutin::api::egl::display::CRAFT_RT_ANGLE_D3D9 => "Direct3D 9",\n'
         '                glutin::api::egl::display::CRAFT_RT_ANGLE_D3D11 => "Direct3D 11",\n'
         '                glutin::api::egl::display::CRAFT_RT_ANGLE_D3D11_9_3 => "Direct3D 11 at feature level 9_3",\n'
         '                _ => "its default renderer",\n'
         '            });\n'
         '        }\n', 1),
        ('    if let Err(e) = &started {\n',
         '    // FilmCraft RT: OpenGL ES on ANGLE\'s Direct3D 9 renderer didn\'t start (the app was never created: not a\n'
         '    // Tegra?): once more, in a fresh process (winit makes one event loop per process), on its Direct3D 11\n'
         '    // renderer (feature level 9_3 GPUs such as Adreno), unless CRAFT_ANGLE picked one by hand.\n'
         '    #[cfg(%s)]\n' % A +
         '    if let Err(e) = &started\n'
         '        && !CRAFT_RT_APP_CREATED.load(Ordering::Relaxed)\n'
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
         '    if let Err(e) = &started {\n', 1),
    ])


def identity():
    edit('crates/ui-egui/src/os_window.rs', [
        ('        LaunchIdentity::Stable => "FilmCraft",\n',
         '        // FilmCraft RT: the unofficial build\'s own name (window title, About, eframe\'s app name).\n'
         '        LaunchIdentity::Stable => "FilmCraft RT",\n', 1),
    ])
    edit('crates/ui-egui/src/framework.rs', [
        ('Host::builder(AppInfo { id: "filmcraft", name: "FilmCraft", version: env!("CARGO_PKG_VERSION") })',
         'Host::builder(AppInfo { id: "filmcraft", name: "FilmCraft RT", version: env!("CARGO_PKG_VERSION") })', 1),
    ])
    edit('crates/engine/src/autosave.rs', [
        ('        return env("APPDATA").map(|h| h.join("FilmCraft"));\n',
         '        // FilmCraft RT: its own folder, so it never mixes with an official FilmCraft\'s settings.\n'
         '        return env("APPDATA").map(|h| h.join("FilmCraft RT"));\n', 1),
    ])
    edit('crates/ui-egui/src/lib.rs', [
        ('    accent: Some([0x8b, 0x5c, 0xf6]),\n    ..craft_update::suite::FILMCRAFT\n',
         '    accent: Some([0x8b, 0x5c, 0xf6]),\n'
         '    // FilmCraft RT: updates come from the fork\'s releases, never the official builds (no 32-bit Arm ones).\n'
         '    name: "FilmCraft RT",\n'
         '    developer: "Hamed Ghorbani (unofficial build)",\n'
         '    repo: "hamed7ir/craft-rt",\n'
         '    ..craft_update::suite::FILMCRAFT\n', 1),
    ])
    edit('apps/filmcraft/build.rs', [
        ('.set("ProductName", if nightly { "FilmCraft Nightly" } else { "FilmCraft" })',
         '.set("ProductName", if nightly { "FilmCraft Nightly" } else { "FilmCraft RT" })\n'
         '            .set("CompanyName", "FilmCraft RT (unofficial build)")', 1),
        ('.set("FileDescription", if nightly { "FilmCraft Nightly video editor" } else { "FilmCraft video editor" })',
         '.set("FileDescription", if nightly { "FilmCraft Nightly video editor" } else { "FilmCraft RT video editor" })', 1),
    ])
    edit('apps/filmcraft/src/main.rs', [
        ('tell(&format!("filmcraft {}\\n", version_text()), false);',
         'tell(&format!("FilmCraft RT {}\\n", version_text()), false);', 1),
    ])


def debrand():
    edit('crates/ui-egui/src/brand.rs', [
        ('const LOGO_LIGHT_INK: &[u8] = include_bytes!("../../../docs/brand/artcraft-logo-white.png");\n'
         'const LOGO_DARK_INK: &[u8] = include_bytes!("../../../docs/brand/artcraft-logo.png");\n\n',
         '', 1),
        ('pub fn wordmark(ctx: &egui::Context, dark: bool) -> Option<egui::TextureHandle> {\n'
         '    let id = egui::Id::unique(("artcraft-wordmark", dark));\n'
         '    if let Some(t) = ctx.data(|d| d.get_temp::<egui::TextureHandle>(id)) {\n'
         '        return Some(t);\n'
         '    }\n'
         '    let bytes = if dark { LOGO_LIGHT_INK } else { LOGO_DARK_INK };\n'
         '    let img = image::load_from_memory_with_format(bytes, image::ImageFormat::Png).ok()?;\n'
         '    // Large enough to stay sharp at 2x for the sizes we draw (≤ 320 pt wide).\n'
         '    let img = img.resize(1024, 1024, image::imageops::FilterType::Lanczos3).to_rgba8();\n'
         '    let color = egui::ColorImage::from_rgba_unmultiplied([img.width() as usize, img.height() as usize], img.as_raw());\n'
         '    let tex = ctx.load_texture("artcraft-wordmark", color, egui::TextureOptions::LINEAR);\n'
         '    ctx.data_mut(|d| d.insert_temp(id, tex.clone()));\n'
         '    Some(tex)\n'
         '}\n',
         '/// FilmCraft RT: no ArtCraft wordmark in a changed build (docs/brand/LICENSE-brand.txt): nothing is drawn and\n'
         '/// nothing of it is embedded.\n'
         'pub fn wordmark(_ctx: &egui::Context, _dark: bool) -> Option<egui::TextureHandle> {\n'
         '    None\n'
         '}\n', 1),
    ])
    edit('crates/ui-egui/src/links.rs', [
        ('/// The ArtCraft community Discord.\n'
         'pub const DISCORD: &str = "https://discord.gg/artcraft";\n'
         '/// The ArtCraft website.\n'
         'pub const WEBSITE: &str = "https://getartcraft.com";\n'
         '/// FilmCraft\'s page on the ArtCraft website.\n'
         'pub const APP_PAGE: &str = "https://getartcraft.com/apps/filmcraft";\n',
         '// FilmCraft RT: the fork\'s pages instead of ArtCraft\'s site and community (no ArtCraft marks in a changed build,\n'
         '// docs/brand/LICENSE-brand.txt); GITHUB and ISSUES below stay upstream\'s. The command ids stay.\n'
         '/// Problems with FilmCraft RT.\n'
         'pub const DISCORD: &str = "%s/issues";\n' % FORK +
         '/// Craft RT, every app.\n'
         'pub const WEBSITE: &str = "%s";\n' % FORK +
         '/// FilmCraft RT\'s page.\n'
         'pub const APP_PAGE: &str = "%s/tree/main/apps/filmcraft";\n' % FORK, 1),
        ('    ("help.discord", "Join the ArtCraft Discord…", DISCORD),\n'
         '    ("help.website", "ArtCraft Website", WEBSITE),\n'
         '    ("help.appPage", "FilmCraft on getartcraft.com", APP_PAGE),\n',
         '    ("help.discord", "Report a FilmCraft RT Problem…", DISCORD),\n'
         '    ("help.website", "Craft RT on GitHub", WEBSITE),\n'
         '    ("help.appPage", "FilmCraft RT", APP_PAGE),\n', 1),
    ])
    edit('crates/ui-egui/src/menus.rs', [
        ('    uic!("help.discord", "Join the ArtCraft Discord…", ["Help"], None),\n'
         '    uic!("help.website", "ArtCraft Website", ["Help"], None),\n'
         '    uic!("help.appPage", "FilmCraft on getartcraft.com", ["Help"], None),\n',
         '    // FilmCraft RT: the fork\'s links (no ArtCraft marks: brand license); the command ids stay.\n'
         '    uic!("help.discord", "Report a FilmCraft RT Problem…", ["Help"], None),\n'
         '    uic!("help.website", "Craft RT on GitHub", ["Help"], None),\n'
         '    uic!("help.appPage", "FilmCraft RT", ["Help"], None),\n', 1),
    ])
    edit('crates/ui-egui/src/panels/dialogs.rs', [
        ('    // ArtCraft wordmark (first-party trademark, docs/brand/).\n'
         '    let (r, _) = ui.allocate_exact_size(egui::vec2(ui.available_width(), 30.0), egui::Sense::hover());\n'
         '    crate::brand::paint_wordmark(ui, egui::pos2(r.min.x, r.center().y), 20.0, app.ui.dark);\n'
         '    ui.add_space(6.0);\n',
         '    // FilmCraft RT: no ArtCraft wordmark (brand license).\n', 1),
        ('    ui.label(tl!("A clean-room, pure-Rust non-linear video editor. Part of the ArtCraft family."));\n',
         '    ui.label(tl!("A clean-room, pure-Rust non-linear video editor."));\n'
         '    // FilmCraft RT: what this build is, instead of the ArtCraft family line (brand license).\n'
         '    ui.label("%s");\n' % ABOUT, 1),
        ('    link(ui, "discord", Icon::Chat, tl!("Join the ArtCraft Discord"), links::DISCORD, true);\n'
         '    ui.add_space(6.0);\n'
         '    link(ui, "website", Icon::Globe, "getartcraft.com", links::WEBSITE, false);\n'
         '    link(ui, "appPage", Icon::Globe, tl!("FilmCraft on getartcraft.com"), links::APP_PAGE, false);\n',
         '    // FilmCraft RT: the fork\'s links, not ArtCraft\'s Discord and site (brand license).\n'
         '    link(ui, "discord", Icon::Chat, "Report a problem with FilmCraft RT", links::DISCORD, true);\n'
         '    ui.add_space(6.0);\n'
         '    link(ui, "website", Icon::Globe, "Craft RT on GitHub", links::WEBSITE, false);\n'
         '    link(ui, "appPage", Icon::Globe, "FilmCraft RT", links::APP_PAGE, false);\n', 1),
    ])
    edit('crates/ui-egui/src/panels/import_mode.rs', [
        ('        let label = if primary { tl!("Join us on Discord") } else { crate::i18n::t(label) };\n',
         '        // FilmCraft RT: the first link reports a problem with this build (brand license: no ArtCraft Discord).\n'
         '        let label = if primary { tl!("Report a problem") } else { crate::i18n::t(label) };\n', 1),
    ])
    edit('crates/ui-egui/src/header.rs', [
        ('    // Community: a labelled Discord button, always one click away.\n'
         '    {\n'
         '        let label = "Discord";\n'
         '        let g = p.layout_no_wrap(label.to_string(), Tokens::ui(12.0), Color32::WHITE);\n'
         '        let w = g.size().x + 34.0;\n'
         '        let r = Rect::from_min_size(pos2(wr.min.x - w - 14.0, rect.center().y - 12.0), vec2(w, 24.0));\n'
         '        let resp = ui.interact(r, egui::Id::unique("hdr-discord"), Sense::click()).on_hover_text(tl!("Join the ArtCraft Discord (discord.gg/artcraft)"));\n'
         '        app.auto.add("header.discord", r, "Join the ArtCraft Discord");\n'
         '        ui.painter().rect_filled(r, 12.0, if resp.hovered() { t.accent_hover } else { t.accent });\n'
         '        icons::paint(ui.painter(), Rect::from_center_size(pos2(r.min.x + 14.0, r.center().y), vec2(14.0, 14.0)), Icon::Chat, Color32::WHITE);\n'
         '        ui.painter().galley(pos2(r.min.x + 25.0, r.center().y - g.size().y / 2.0), g, Color32::WHITE);\n',
         '    // FilmCraft RT: no ArtCraft Discord button here (brand license); the title keeps the room it had.\n'
         '    {\n'
         '        let r = Rect::from_min_size(pos2(wr.min.x - 14.0, rect.center().y - 12.0), vec2(0.0, 24.0));\n', 1),
        ('\n        if resp.clicked() {\n            crate::links::open(app, ui.ctx(), crate::links::DISCORD);\n        }\n',
         '\n', 1),
    ])


for step in STEPS:
    {'arm32': arm32, 'identity': identity, 'debrand': debrand}[step]()
print('filmcraft rt: ' + ', '.join(STEPS) + ' ok')
