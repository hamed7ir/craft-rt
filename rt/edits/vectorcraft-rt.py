# VectorCraft RT changes to upstream's VectorCraft v0.24.1, in three steps (each also usable alone, in this order):
#   arm32     upstream already builds without wgpu (`--no-default-features --features accessibility`: build.py passes
#             that for this app); eframe's glow renderer (OpenGL ES through ANGLE) is added on 32-bit Arm and in the x86
#             test build (`--cfg craft_rt_angle`): Windows RT has no Direct3D 12 or Vulkan, and ANGLE gives the tablets
#             OpenGL ES 2.0, below wgpu's minimum; the canvas is rasterized by vello_cpu. Direct3D 9 first (glutin
#             patch); when ANGLE doesn't start before the app exists, once more in a fresh process with its Direct3D
#             11 renderer. Printing's DLLs delay-loaded with a check before the first call. Subsystem 6.02.
#   identity  VectorCraft RT: its own name, settings folder (%APPDATA%\VectorCraft RT; a portable copy keeps
#             VectorCraftData beside the exe), version info and update source (github.com/hamed7ir/craft-rt).
#   debrand   no ArtCraft marks (docs/brand/LICENSE-brand.txt: a published changed version must remove them): the
#             Discord button (app bar, About, Home), the Help links to ArtCraft's site and Discord, "Part of ArtCraft"
#             in About. Plain text "Based on VectorCraft by the ArtCraft team." and the license line stay.
#   python -I vectorcraft-rt.py <tree> [arm32] [identity] [debrand]   (no step names = all three)
import os, sys
T = sys.argv[1]
STEPS = sys.argv[2:] or ['arm32', 'identity', 'debrand']
A = 'any(target_arch = "arm", craft_rt_angle)'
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
        ('[workspace.lints.rust]\nunsafe_code = "deny"\n',
         '[workspace.lints.rust]\nunsafe_code = "deny"\n'
         '# VectorCraft RT: the build\'s own cfg (craft_rt_angle: the x86 test build of the 32-bit Arm drawing path).\n'
         'unexpected_cfgs = { level = "warn", check-cfg = [\'cfg(craft_rt_angle)\'] }\n', 1),
    ])
    edit('apps/vectorcraft/Cargo.toml', [
        ('[target.\'cfg(windows)\'.dependencies]\n',
         '# VectorCraft RT: on 32-bit Arm (Windows RT: no Direct3D 12 or Vulkan, and ANGLE gives the tablets OpenGL ES 2.0,\n'
         '# below wgpu\'s minimum) and in the x86 test build of that path, eframe\'s glow renderer draws: OpenGL ES through\n'
         '# ANGLE, built without the default `wgpu` feature (build.py). glutin: Craft RT\'s patch picks ANGLE\'s renderer.\n'
         '[target.\'cfg(%s)\'.dependencies]\n' % A +
         'eframe = { workspace = true, features = ["glow"] }\n'
         'glutin = { version = "0.32", default-features = false }   # EGL only (eframe patch 0001); RT has no WGL\n\n'
         '[target.\'cfg(windows)\'.dependencies]\n', 1),
    ])
    edit('apps/vectorcraft/build.rs', [
        ('    let mut res = winresource::WindowsResource::new();\n',
         '    // VectorCraft RT: printing\'s in-box DLLs delay-loaded, as PdfCraft and PhotoCraft do: Windows.Data.Pdf and\n'
         '    // prntvpt aren\'t on every Windows (printing.rs checks before the first call), and a load-time import of a\n'
         '    // missing DLL stops the program before main.\n'
         '    if std::env::var("CARGO_CFG_TARGET_ENV").as_deref() == Ok("msvc") {\n'
         '        println!("cargo:rustc-link-arg-bins=/DELAYLOAD:windows.data.pdf.dll");\n'
         '        println!("cargo:rustc-link-arg-bins=/DELAYLOAD:prntvpt.dll");\n'
         '        println!("cargo:rustc-link-arg-bins=delayimp.lib");\n'
         '    }\n'
         '    // VectorCraft RT: Windows RT 8.1 programs at subsystem 6.02 (32-bit Arm), as 7-Zip RT, MDM RT and PdfCraft RT;\n'
         '    // this comes after the build config\'s /SUBSYSTEM:CONSOLE,6.02 for console programs, so the GUI keeps its own.\n'
         '    if std::env::var("CARGO_CFG_TARGET_ARCH").as_deref() == Ok("arm") {\n'
         '        println!("cargo:rustc-link-arg-bins=/SUBSYSTEM:WINDOWS,6.02");\n'
         '    }\n'
         '    let mut res = winresource::WindowsResource::new();\n', 1),
    ])
    edit('apps/vectorcraft/src/main.rs', [
        ('mod prefs;\n',
         'mod prefs;\n\n'
         '/// VectorCraft RT: set once eframe has made the window and its OpenGL ES context (the app creator ran); a failure\n'
         '/// before that is ANGLE\'s renderer not starting, which main tries once more with its Direct3D 11 renderer.\n'
         '#[cfg(%s)]\n' % A +
         'static CRAFT_RT_APP_CREATED: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);\n', 1),
        ('            Box::new(move |cc| {\n                VectorcraftApp::install_ime_reset_hooks(&cc.egui_ctx);\n',
         '            Box::new(move |cc| {\n'
         '                #[cfg(%s)]\n' % A +
         '                {\n'
         '                    CRAFT_RT_APP_CREATED.store(true, std::sync::atomic::Ordering::Relaxed);\n'
         '                    log::info!("renderer: OpenGL ES (glow) on ANGLE, {}", match glutin::api::egl::display::craft_rt_angle() {\n'
         '                        glutin::api::egl::display::CRAFT_RT_ANGLE_D3D9 => "Direct3D 9",\n'
         '                        glutin::api::egl::display::CRAFT_RT_ANGLE_D3D11 => "Direct3D 11",\n'
         '                        glutin::api::egl::display::CRAFT_RT_ANGLE_D3D11_9_3 => "Direct3D 11 at feature level 9_3",\n'
         '                        _ => "its default renderer",\n'
         '                    });\n'
         '                }\n'
         '                VectorcraftApp::install_ime_reset_hooks(&cc.egui_ctx);\n', 1),
        ('''        Err(e) => {
            log::error!("VectorCraft stopped: {e}");
            std::process::ExitCode::FAILURE
        }
''', '''        Err(e) => {
            log::error!("VectorCraft stopped: {e}");
            // VectorCraft RT: OpenGL ES on ANGLE's Direct3D 9 renderer didn't start (the app was never created: not a
            // Tegra?): once more, in a fresh process (the single-instance claim was given up above), on its Direct3D 11
            // renderer (feature level 9_3 GPUs such as Adreno), unless CRAFT_ANGLE picked one by hand.
            #[cfg(%s)]
            if !CRAFT_RT_APP_CREATED.load(std::sync::atomic::Ordering::Relaxed)
                && std::env::var_os("CRAFT_ANGLE").is_none()
                && glutin::api::egl::display::craft_rt_angle() == glutin::api::egl::display::CRAFT_RT_ANGLE_D3D9
                && let Ok(exe) = std::env::current_exe()
            {
                log::error!("graphics: OpenGL ES on ANGLE's Direct3D 9 renderer didn't start; trying its Direct3D 11 renderer");
                match std::process::Command::new(exe).args(std::env::args_os().skip(1)).env("CRAFT_ANGLE", "d3d11").spawn() {
                    Ok(_) => return std::process::ExitCode::SUCCESS,
                    Err(error) => log::error!("could not start again with Direct3D 11: {error}"),
                }
            }
            std::process::ExitCode::FAILURE
        }
''' % A, 1),
    ])
    edit('apps/vectorcraft/src/app.rs', [
        ('    fn on_exit(&mut self) {\n',
         '    // VectorCraft RT: with eframe\'s glow renderer (32-bit Arm, x86 test build) on_exit also gets the GL context.\n'
         '    fn on_exit(&mut self, #[cfg(%s)] _gl: Option<&eframe::glow::Context>) {\n' % A, 1),
    ])
    edit('apps/vectorcraft/src/printing.rs', [
        ('''mod system {
    use super::{Command, PrintJob, Printer};
    pub fn printers() -> Vec<Printer> {
        craft_print::printers().into_iter().map(|p| Printer { name: p.name, default: p.default }).collect()
    }
    pub fn print(job: &PrintJob) -> Result<String, String> {
''', '''mod system {
    use super::{Command, PrintJob, Printer};
    /// VectorCraft RT: printing's in-box DLLs are delay-loaded (build.rs), and a delay-loaded DLL that is missing
    /// ends the program at its first call: Windows.Data.Pdf draws the job, prntvpt handles print tickets, and a
    /// trimmed Windows (or Windows RT) may lack either. The first one missing from System32, if any.
    fn missing_print_dll() -> Option<&'static str> {
        if !cfg!(windows) {
            return None;
        }
        let system = std::path::PathBuf::from(std::env::var_os("SystemRoot")?).join("System32");
        ["windows.data.pdf.dll", "prntvpt.dll"].into_iter().find(|dll| !system.join(dll).is_file())
    }
    pub fn printers() -> Vec<Printer> {
        // VectorCraft RT: no printers listed when printing's delay-loaded DLLs aren't there.
        if let Some(dll) = missing_print_dll() {
            log::warn!("printing: {dll} isn't on this Windows, so no printers are listed");
            return Vec::new();
        }
        craft_print::printers().into_iter().map(|p| Printer { name: p.name, default: p.default }).collect()
    }
    pub fn print(job: &PrintJob) -> Result<String, String> {
        // VectorCraft RT: an error message instead of a crash when printing's delay-loaded DLLs aren't there.
        if let Some(dll) = missing_print_dll() {
            return Err(format!("Printing needs {dll}, which this Windows doesn't have."));
        }
''', 1),
    ])


def identity():
    edit('apps/vectorcraft/src/profile.rs', [
        ('    let (name, lower) = if legacy { ("DrawCraft", "drawcraft") } else { ("VectorCraft", "vectorcraft") };\n',
         '    // VectorCraft RT: its own folder, so it never mixes with an official VectorCraft\'s settings.\n'
         '    let (name, lower) = if legacy { ("DrawCraft", "drawcraft") } else { ("VectorCraft RT", "vectorcraft") };\n', 1),
    ])
    edit('apps/vectorcraft/src/main.rs', [
        ('linux_stylus::run_native("VectorCraft", options, app_creator)', 'linux_stylus::run_native("VectorCraft RT", options, app_creator)', 1),
        ('eframe::run_native("VectorCraft", options, app_creator)', 'eframe::run_native("VectorCraft RT", options, app_creator)', 1),
    ])
    edit('apps/vectorcraft/src/titlebar.rs', [
        ('            .with_title("VectorCraft")\n', '            .with_title("VectorCraft RT")\n', 1),
    ])
    edit('crates/ui-egui/src/chrome.rs', [
        ('.map(|d| format!("{}{} \\u{2014} VectorCraft", if d.is_dirty()', '.map(|d| format!("{}{} \\u{2014} VectorCraft RT", if d.is_dirty()', 1),
        ('        .unwrap_or_else(|| "VectorCraft".into());\n', '        .unwrap_or_else(|| "VectorCraft RT".into());\n', 1),
        ('layout_no_wrap("VectorCraft".into(), ', 'layout_no_wrap("VectorCraft RT".into(), ', 1),
        ('text.galley.job.text == "VectorCraft"', 'text.galley.job.text == "VectorCraft RT"', 1),
        ('text.galley.job.text != "VectorCraft"', 'text.galley.job.text != "VectorCraft RT"', 1),
    ])
    edit('crates/ui-egui/src/lib.rs', [
        ('    accent: Some([0xe8, 0x57, 0x3f]),\n    ..craft_update::suite::VECTORCRAFT\n',
         '    accent: Some([0xe8, 0x57, 0x3f]),\n'
         '    // VectorCraft RT: updates come from the fork\'s releases, never the official builds (no 32-bit Arm ones).\n'
         '    name: "VectorCraft RT",\n'
         '    developer: "Hamed Ghorbani (unofficial build)",\n'
         '    repo: "hamed7ir/craft-rt",\n'
         '    ..craft_update::suite::VECTORCRAFT\n', 1),
    ])
    edit('apps/vectorcraft/build.rs', [
        ('.set("ProductName", "VectorCraft")', '.set("ProductName", "VectorCraft RT")', 1),
        ('.set("FileDescription", "VectorCraft vector illustration editor")', '.set("FileDescription", "VectorCraft RT vector illustration editor")', 1),
        ('.set("CompanyName", "Learning Machines LLC")', '.set("CompanyName", "VectorCraft RT (unofficial build)")', 1),
    ])
    edit('crates/ui-egui/src/dialogs/about.rs', [
        ('ui.label(egui::RichText::new("VectorCraft").font(theme::semibold(22.0)));',
         'ui.label(egui::RichText::new("VectorCraft RT").font(theme::semibold(22.0)));', 1),
    ])


def debrand():
    edit('crates/engine/src/cmd/help.rs', [
        ('pub const DISCORD_URL: &str = "https://discord.gg/artcraft";\npub const WEBSITE_URL: &str = "https://getartcraft.com";\n',
         '// VectorCraft RT: the fork\'s pages instead of ArtCraft\'s site and community (no ArtCraft marks in a changed build,\n'
         '// docs/brand/LICENSE-brand.txt); "help.github" stays upstream\'s source.\n'
         'pub const DISCORD_URL: &str = "%s/issues";\n' % FORK +
         'pub const WEBSITE_URL: &str = "%s";\n' % FORK, 1),
        ('    format!("{WEBSITE_URL}/apps/{APP_ID}")\n', '    format!("{WEBSITE_URL}/releases")\n', 1),
        ('cmd!(query "help.discord", "Join Our Discord", ["Help"], None, "{} → {url} the ArtCraft community Discord",',
         'cmd!(query "help.discord", "Report a Problem", ["Help"], None, "{} → {url} VectorCraft RT\'s issues",', 1),
        ('cmd!(query "help.website", "ArtCraft Website", ["Help"], None,', 'cmd!(query "help.website", "VectorCraft RT on GitHub", ["Help"], None,', 1),
        ('cmd!(query "help.appPage", "VectorCraft on getartcraft.com", ["Help"], None, "{} → {url} this app\'s page",',
         'cmd!(query "help.appPage", "VectorCraft RT Releases", ["Help"], None, "{} → {url} this build\'s releases",', 1),
    ])
    edit('crates/ui-egui/src/community.rs', [
        ('    let resp = resp.on_hover_text(tl!("Join the ArtCraft community on Discord (discord.gg/artcraft)"));\n',
         '    // VectorCraft RT: the button is never shown (no ArtCraft Discord, brand license); it would open the fork\'s issues.\n'
         '    let resp = resp.on_hover_text("Report a problem with VectorCraft RT");\n', 1),
        ('''fn links_in(app: &mut VectorcraftApp, ui: &mut Ui, centered: bool) {
    discord_button(app, ui, true);
    ui.add_space(8.0);
    let l = app.session.execute("help.links", &serde_json::json!({})).unwrap_or_default();
    let s = |k: &str| l[k].as_str().unwrap_or("").to_string();
    link(app, ui, "globe", tl!("ArtCraft website"), "help.website", &s("website"), centered);
    link(app, ui, "external-link", tl!("VectorCraft on getartcraft.com"), "help.appPage", &s("appPage"), centered);
''', '''fn links_in(app: &mut VectorcraftApp, ui: &mut Ui, centered: bool) {
    // VectorCraft RT: no ArtCraft Discord button or site (brand license): the unofficial build's note and the
    // fork's pages, plain text; upstream's source link stays.
    ui.label(egui::RichText::new("VectorCraft RT is an unofficial build of VectorCraft for Windows RT 8.1 and Windows 10 on 32-bit Arm, not made by storytold. Based on VectorCraft by the ArtCraft team.").size(12.0));
    ui.add_space(8.0);
    let l = app.session.execute("help.links", &serde_json::json!({})).unwrap_or_default();
    let s = |k: &str| l[k].as_str().unwrap_or("").to_string();
    link(app, ui, "globe", "VectorCraft RT on GitHub", "help.website", &s("website"), centered);
    link(app, ui, "external-link", "Report a problem", "help.discord", &s("discord"), centered);
''', 1),
    ])
    edit('crates/ui-egui/src/menus/tree.rs', [
        ('                c("Join Our Discord", "help.discord"),\n'
         '                c("ArtCraft Website", "help.website"),\n'
         '                c("VectorCraft on getartcraft.com", "help.appPage"),\n',
         '                // VectorCraft RT: the fork\'s pages, not ArtCraft\'s Discord and site (brand license).\n'
         '                c("Report a Problem", "help.discord"),\n'
         '                c("VectorCraft RT on GitHub", "help.website"),\n'
         '                c("VectorCraft RT Releases", "help.appPage"),\n', 1),
    ])
    # the tests follow the new links and labels
    edit('crates/engine/src/cmd/help.rs', [
        ('.unwrap()["url"], "https://discord.gg/artcraft");', '.unwrap()["url"], "%s/issues");' % FORK, 1),
        ('.unwrap()["url"], "https://getartcraft.com/apps/vectorcraft");', '.unwrap()["url"], "%s/releases");' % FORK, 1),
        ('.unwrap()["website"], "https://getartcraft.com");', '.unwrap()["website"], "%s");' % FORK, 1),
    ])
    edit('crates/ui-egui/src/tests/home.rs', [
        ('"Community", "ArtCraft website", "VectorCraft on getartcraft.com", "Source code on GitHub"]',
         '"Community", "VectorCraft RT on GitHub", "Report a problem", "Source code on GitHub"]', 1),
    ])
    edit('crates/ui-egui/src/community.rs', [
        ('                "https://discord.gg/artcraft",\n                "https://getartcraft.com",\n'
         '                "https://getartcraft.com/apps/vectorcraft",\n',
         '                "%s/issues",\n                "%s",\n                "%s/releases",\n' % (FORK, FORK, FORK), 1),
        ('assert_eq!(v["url"], "https://discord.gg/artcraft");', 'assert_eq!(v["url"], "%s/issues");' % FORK, 1),
    ])
    edit('crates/ui-egui/src/chrome.rs', [
        ('            let discord = search && room >= ws_w + 8.0 + gap + icon + 10.0 + gap + crate::community::discord_width(ui, false);\n',
         '            // VectorCraft RT: no ArtCraft Discord button in the app bar (brand license).\n'
         '            let discord = false;\n', 1),
    ])
    edit('crates/ui-egui/src/dialogs/about.rs', [
        ('"Part of ArtCraft. MIT OR Apache-2.0. Fonts:', '"MIT OR Apache-2.0. Fonts:', 1),
    ])


for step in STEPS:
    {'arm32': arm32, 'identity': identity, 'debrand': debrand}[step]()
print('vectorcraft rt: ' + ', '.join(STEPS) + ' ok')
