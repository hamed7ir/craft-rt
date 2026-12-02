# WordCraft RT changes to upstream's WordCraft v0.19.1, in three steps (each also usable alone, in this order):
#   arm32     eframe's glow renderer (OpenGL ES through ANGLE) on 32-bit Arm and in the x86 test build (`--cfg
#             craft_rt_angle`) instead of wgpu (Windows RT has no Direct3D 12 or Vulkan, and ANGLE gives the tablets
#             OpenGL ES 2.0, below wgpu's minimum); wgpu is only set up in apps/wordcraft (graphics.rs, main.rs), pages
#             are drawn by vello_cpu. Direct3D 9 first (glutin patch); when ANGLE doesn't start before the app exists,
#             once more in a fresh process with its Direct3D 11 renderer. Printing's DLLs delay-loaded with a check
#             before the first call. Windows RT 8.1 programs at subsystem 6.02.
#   identity  WordCraft RT: its own name, data folder (%APPDATA%\WordCraft RT: settings, logs, recovery), version info
#             and update source (github.com/hamed7ir/craft-rt releases).
#   debrand   no ArtCraft marks (docs/brand/LICENSE-brand.txt: a published changed version must remove them): the
#             About text and links, the Discord button and link, the MCP server's links, the sample's link. Plain text
#             "Based on WordCraft by the ArtCraft team." and the copyright notice stay.
#   python -I wordcraft-rt.py <tree> [arm32] [identity] [debrand]   (no step names = all three)
import os, sys
T = sys.argv[1]
STEPS = sys.argv[2:] or ['arm32', 'identity', 'debrand']
A = 'any(target_arch = "arm", craft_rt_angle)'
NA = 'not(%s)' % A
FORK = 'https://github.com/hamed7ir/craft-rt'


def edit(path, pairs):
    p = os.path.join(T, path)
    s = open(p, encoding='utf-8', newline='').read()
    for old, new, n in pairs:
        k = s.count(old)
        assert k == n, (path, old[:70], k)
        s = s.replace(old, new)
    open(p, 'w', encoding='utf-8', newline='').write(s)


def arm32():
    edit('Cargo.toml', [
        ('unexpected_cfgs = { level = "warn", check-cfg = ["cfg(coverage)"] }\n',
         '# WordCraft RT: also the build\'s own cfg (craft_rt_angle: the x86 test build of the 32-bit Arm drawing path).\n'
         'unexpected_cfgs = { level = "warn", check-cfg = ["cfg(coverage)", "cfg(craft_rt_angle)"] }\n', 1),
    ])
    edit('apps/wordcraft/Cargo.toml', [
        ('eframe = { workspace = true, features = ["default_fonts", "wgpu", "accesskit", "clipboard", "wayland", "x11", "links"] }\n',
         'eframe = { workspace = true, features = ["default_fonts", "accesskit", "clipboard", "wayland", "x11", "links"] }\n', 1),
        ('[target.\'cfg(target_os = "macos")\'.dependencies]\n',
         '# WordCraft RT: wgpu draws wherever upstream builds; on 32-bit Arm (Windows RT: no Direct3D 12 or Vulkan, and\n'
         '# ANGLE gives the tablets OpenGL ES 2.0, below wgpu\'s minimum) and in the x86 test build of that path, eframe\'s\n'
         '# glow renderer draws: OpenGL ES through ANGLE. glutin: Craft RT\'s patch picks ANGLE\'s renderer.\n'
         '[target.\'cfg(%s)\'.dependencies]\n' % NA +
         'eframe = { workspace = true, features = ["wgpu"] }\n\n'
         '[target.\'cfg(%s)\'.dependencies]\n' % A +
         'eframe = { workspace = true, features = ["glow"] }\n'
         'glutin = { version = "0.32", default-features = false }   # EGL only (eframe patch 0001); RT has no WGL\n\n'
         '[target.\'cfg(target_os = "macos")\'.dependencies]\n', 1),
    ])
    edit('apps/wordcraft/build.rs', [
        ('    let mut res = winresource::WindowsResource::new();\n',
         '    // WordCraft RT: printing\'s in-box DLLs delay-loaded, as PdfCraft and PhotoCraft do: Windows.Data.Pdf and\n'
         '    // prntvpt aren\'t on every Windows (print.rs checks before the first call), and a load-time import of a\n'
         '    // missing DLL stops the program before main.\n'
         '    if std::env::var("CARGO_CFG_TARGET_ENV").as_deref() == Ok("msvc") {\n'
         '        println!("cargo:rustc-link-arg-bins=/DELAYLOAD:windows.data.pdf.dll");\n'
         '        println!("cargo:rustc-link-arg-bins=/DELAYLOAD:prntvpt.dll");\n'
         '        println!("cargo:rustc-link-arg-bins=delayimp.lib");\n'
         '    }\n'
         '    // WordCraft RT: Windows RT 8.1 programs at subsystem 6.02 (32-bit Arm), as 7-Zip RT, MDM RT and PdfCraft RT;\n'
         '    // this comes after the build config\'s /SUBSYSTEM:CONSOLE,6.02 for console programs, so the GUI keeps its own.\n'
         '    if std::env::var("CARGO_CFG_TARGET_ARCH").as_deref() == Ok("arm") {\n'
         '        println!("cargo:rustc-link-arg-bins=/SUBSYSTEM:WINDOWS,6.02");\n'
         '    }\n'
         '    let mut res = winresource::WindowsResource::new();\n', 1),
    ])
    edit('apps/wordcraft/src/main.rs', [
        ('#[cfg(any(target_os = "windows", target_os = "macos", test))]\nmod graphics;\n',
         '// WordCraft RT: wgpu\'s setup; no wgpu on 32-bit Arm (eframe\'s glow renderer there).\n'
         '#[cfg(all(any(target_os = "windows", target_os = "macos", test), %s))]\nmod graphics;\n' % NA, 1),
        ('#[cfg(target_os = "macos")]\nmod traffic_lights;\n',
         '#[cfg(target_os = "macos")]\nmod traffic_lights;\n\n'
         '/// WordCraft RT: set once eframe has made the window and its OpenGL ES context (the app creator ran); a failure\n'
         '/// before that is ANGLE\'s renderer not starting, which main tries once more with its Direct3D 11 renderer.\n'
         '#[cfg(%s)]\n' % A +
         'static CRAFT_RT_APP_CREATED: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);\n', 1),
        ('    fn on_exit(&mut self) {\n',
         '    // WordCraft RT: with eframe\'s glow renderer (32-bit Arm, x86 test build) on_exit also gets the GL context.\n'
         '    fn on_exit(&mut self, #[cfg(%s)] _gl: Option<&eframe::glow::Context>) {\n' % A, 1),
        ('    #[cfg(target_os = "windows")]\n    graphics::configure(&mut options, eframe::wgpu::Backends::from_env());\n',
         '    #[cfg(all(target_os = "windows", %s))]\n' % NA +
         '    graphics::configure(&mut options, eframe::wgpu::Backends::from_env());\n'
         '    // WordCraft RT: no wgpu on 32-bit Arm: eframe\'s glow renderer, OpenGL ES through ANGLE (Craft RT\'s glutin\n'
         '    // patch: Direct3D 9 first there, the Tegra tablets\' renderer; Direct3D 11 in a fresh process below).\n'
         '    #[cfg(%s)]\n' % A +
         '    {\n'
         '        options.renderer = eframe::Renderer::Glow;\n'
         '    }\n', 1),
        ('    eframe::run_native(\n        "WordCraft",\n', '    let result = eframe::run_native(\n        "WordCraft",\n', 1),
        ('        Box::new(move |cc| {\n            // The system region picks the new document\'s paper, the units and the decimal\n',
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
         '            // The system region picks the new document\'s paper, the units and the decimal\n', 1),
        ('            )))\n        }),\n    )\n}\n',
         '            )))\n        }),\n    );\n'
         '    // WordCraft RT: OpenGL ES on ANGLE\'s Direct3D 9 renderer didn\'t start (the app was never created: not a\n'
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
    edit('apps/wordcraft/src/print.rs', [
        ('use wordcraft_ui_egui::printing::{Discover, Duplex, Printer, Settings, Submit};\n',
         'use wordcraft_ui_egui::printing::{Discover, Duplex, Printer, Settings, Submit};\n\n'
         '/// WordCraft RT: printing\'s in-box DLLs are delay-loaded (build.rs), and a delay-loaded DLL that is missing ends\n'
         '/// the program at its first call: Windows.Data.Pdf draws the job, prntvpt handles print tickets, and a trimmed\n'
         '/// Windows (or Windows RT) may lack either. The first one missing from System32, if any.\n'
         'fn missing_print_dll() -> Option<&\'static str> {\n'
         '    if !cfg!(windows) {\n'
         '        return None;\n'
         '    }\n'
         '    let system = std::path::PathBuf::from(std::env::var_os("SystemRoot")?).join("System32");\n'
         '    ["windows.data.pdf.dll", "prntvpt.dll"].into_iter().find(|dll| !system.join(dll).is_file())\n'
         '}\n', 1),
        ('''            let printers = craft_print::printer_queues()
                .into_iter()
                .map(|printer| Printer { name: printer.name, label: printer.description, default: printer.default })
                .collect();
''', '''            // WordCraft RT: no printers listed when printing's delay-loaded DLLs aren't there.
            let printers: Vec<Printer> = match missing_print_dll() {
                Some(dll) => {
                    log::warn!("printing: {dll} isn't on this Windows, so no printers are listed");
                    Vec::new()
                }
                None => craft_print::printer_queues()
                    .into_iter()
                    .map(|printer| Printer { name: printer.name, label: printer.description, default: printer.default })
                    .collect(),
            };
''', 1),
        ('        let worker = std::thread::Builder::new().name("print-submit".into()).spawn(move || {\n            let job = craft_print::Job {\n',
         '        let worker = std::thread::Builder::new().name("print-submit".into()).spawn(move || {\n'
         '            // WordCraft RT: an error message instead of a crash when printing\'s delay-loaded DLLs aren\'t there.\n'
         '            if let Some(dll) = missing_print_dll() {\n'
         '                let _ = sender.send(Err(format!("Printing needs {dll}, which this Windows doesn\'t have.")));\n'
         '                return;\n'
         '            }\n'
         '            let job = craft_print::Job {\n', 1),
    ])


def identity():
    edit('crates/control-key/src/lib.rs', [
        ('std::env::var_os("APPDATA").map(|a| PathBuf::from(a).join("WordCraft"))',
         '// WordCraft RT: its own folder (settings, logs, recovery), never an official WordCraft\'s\n'
         '        std::env::var_os("APPDATA").map(|a| PathBuf::from(a).join("WordCraft RT"))', 1),
    ])
    edit('crates/ui-egui/src/lib.rs', [
        ('    accent: Some([0x3f, 0x5f, 0xe0]),\n    ..craft_update::suite::WORDCRAFT\n',
         '    accent: Some([0x3f, 0x5f, 0xe0]),\n'
         '    // WordCraft RT: updates come from the fork\'s releases, never the official builds (no 32-bit Arm ones).\n'
         '    name: "WordCraft RT",\n'
         '    developer: "Hamed Ghorbani (unofficial build)",\n'
         '    repo: "hamed7ir/craft-rt",\n'
         '    ..craft_update::suite::WORDCRAFT\n', 1),
    ])
    edit('apps/wordcraft/build.rs', [
        ('.set("ProductName", "WordCraft")', '.set("ProductName", "WordCraft RT")', 1),
        ('.set("FileDescription", "WordCraft word processor")', '.set("FileDescription", "WordCraft RT word processor")', 1),
        ('.set("CompanyName", "Learning Machines LLC")', '.set("CompanyName", "WordCraft RT (unofficial build)")', 1),
    ])
    edit('apps/wordcraft/src/main.rs', [
        ('            .with_title("WordCraft")\n', '            .with_title("WordCraft RT")\n', 1),
        ('run_native(\n        "WordCraft",\n', 'run_native(\n        "WordCraft RT",\n', 1),
    ])
    edit('crates/ui-egui/src/chrome.rs', [
        ('                "WordCraft".to_string()\n', '                "WordCraft RT".to_string()\n', 1),
    ])
    edit('crates/ui-egui/src/windows.rs', [
        ('format!("{name}{} - WordCraft", if dirty', 'format!("{name}{} - WordCraft RT", if dirty', 1),
        ('            return "WordCraft".to_string();\n', '            return "WordCraft RT".to_string();\n', 1),
        ('None => base.clone().with_title("WordCraft"),', 'None => base.clone().with_title("WordCraft RT"),', 1),
    ])
    edit('crates/ui-egui/src/dialogs/chrome.rs', [
        ('Dialog::About { .. } => "About WordCraft",', 'Dialog::About { .. } => "About WordCraft RT",', 1),
        ('Dialog::SaveChanges { .. } => "WordCraft",', 'Dialog::SaveChanges { .. } => "WordCraft RT",', 1),
    ])
    edit('crates/ui-egui/src/dialogs/dispatch.rs', [
        ('ui.label(egui::RichText::new(tl!("WordCraft")).font(semibold(22.0)));',
         'ui.label(egui::RichText::new("WordCraft RT").font(semibold(22.0)));', 1),
    ])


def debrand():
    edit('crates/ui-egui/src/dialogs/dispatch.rs', [
        ('''            ui.label(tl!("A free, open-source word processor written from scratch in Rust.\\nPart of the Crafting Apps from the ArtCraft team."));
            ui.add_space(6.0);
            ui.hyperlink_to(tl!("getartcraft.com/apps/wordcraft"), "https://getartcraft.com/apps/wordcraft");
            ui.hyperlink_to(tl!("Join us on Discord: discord.gg/artcraft"), "https://discord.gg/artcraft");
''', '''            // WordCraft RT: not translated on purpose (the fork's text), and no ArtCraft marks: plain text only
            // (docs/brand/LICENSE-brand.txt). The copyright notice below stays.
            ui.label("WordCraft RT is an unofficial build of WordCraft for Windows RT 8.1 and Windows 10 on 32-bit Arm, not made by storytold. Based on WordCraft by the ArtCraft team.");
            ui.add_space(6.0);
            ui.hyperlink_to("Report problems: github.com/hamed7ir/craft-rt", "%s");
''' % FORK, 1),
    ])
    edit('crates/ui-egui/src/chrome.rs', [
        ('let fit = TitleBarFit::new(room, app.ui.show_discord, control_h);',
         '// WordCraft RT: no ArtCraft Discord button (brand license), whatever the setting says.\n'
         '                        let fit = TitleBarFit::new(room, false, control_h);', 1),
        ('                        if app.ui.show_discord {\n', '                        if false {\n', 1),
    ])
    edit('crates/ui-egui/src/backstage.rs', [
        ('    if app.ui.show_discord {\n        links.push(("Discord community", "discord"));\n    }\n',
         '    // WordCraft RT: no link to ArtCraft\'s Discord (brand license).\n', 1),
    ])
    edit('crates/ui-egui/src/app/commands.rs', [
        ('self.canvas.open_url = Some("https://discord.gg/artcraft".into());',
         '// WordCraft RT: the fork\'s page, not ArtCraft\'s community (brand license)\n'
         '                self.canvas.open_url = Some("%s".into());' % FORK, 1),
    ])
    edit('crates/ui-egui/src/lib.rs', [
        ('            show_discord: true,\n', '            show_discord: false,   // WordCraft RT: no ArtCraft Discord button\n', 1),
    ])
    community = 'Community: https://discord.gg/artcraft · https://getartcraft.com/apps/wordcraft · https://github.com/storytold/wordcraft'
    unofficial = 'Unofficial build (WordCraft RT): %s · upstream: https://github.com/storytold/wordcraft' % FORK
    for f in ('crates/mcp/src/server.rs', 'crates/mcp/src/tests/oracle.rs'):
        edit(f, [(community, unofficial, 1), ('https://getartcraft.com/apps/wordcraft', FORK, 1)])
    edit('crates/engine/src/sample.rs', [
        ('link: Some("https://getartcraft.com/".into())', 'link: Some("%s".into())' % FORK, 1),
    ])


for step in STEPS:
    {'arm32': arm32, 'identity': identity, 'debrand': debrand}[step]()
print('wordcraft rt: ' + ', '.join(STEPS) + ' ok')
