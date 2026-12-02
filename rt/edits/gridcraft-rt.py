# GridCraft RT changes to upstream's GridCraft v0.20.0, in three steps (each also usable alone, in this order):
#   arm32     eframe's glow renderer (OpenGL ES through ANGLE) on 32-bit Arm and in the x86 test build (`--cfg
#             craft_rt_angle`) instead of wgpu (Windows RT has no Direct3D 12 or Vulkan, and ANGLE gives the tablets
#             OpenGL ES 2.0, below wgpu's minimum). wgpu only ever appears in apps/gridcraft (graphics.rs, main.rs): the
#             spreadsheet itself is egui's own drawing. Direct3D 9 first (glutin patch), Direct3D 11 once when that
#             doesn't start. Windows RT 8.1 programs at subsystem 6.02.
#   identity  GridCraft RT: its own name, data folder (%APPDATA%\GridCraft RT), version info and update source
#             (github.com/hamed7ir/craft-rt releases).
#   debrand   no ArtCraft marks (docs/brand/LICENSE-brand.txt: a published changed version must remove them): the About
#             text and links, the macOS Help menu links. Plain text "Based on GridCraft by the ArtCraft team." stays.
#   python -I gridcraft-rt.py <tree> [arm32] [identity] [debrand]   (no step names = all three)
import os, sys
T = sys.argv[1]
STEPS = sys.argv[2:] or ['arm32', 'identity', 'debrand']
A = 'any(target_arch = "arm", craft_rt_angle)'
NA = 'not(%s)' % A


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
        ('[workspace.lints.rust]\nunsafe_code = "forbid"\n',
         '[workspace.lints.rust]\nunsafe_code = "forbid"\n'
         '# GridCraft RT: the build\'s own cfg (craft_rt_angle: the x86 test build of the 32-bit Arm drawing path).\n'
         'unexpected_cfgs = { level = "warn", check-cfg = [\'cfg(craft_rt_angle)\'] }\n', 1),
    ])
    edit('apps/gridcraft/Cargo.toml', [
        ('eframe = { workspace = true, features = ["default_fonts", "wgpu", "accesskit", "wayland", "x11", "clipboard"] }\n',
         'eframe = { workspace = true, features = ["default_fonts", "accesskit", "wayland", "x11", "clipboard"] }\n', 1),
        ('[target.\'cfg(target_os = "linux")\'.dependencies]\n',
         '# GridCraft RT: wgpu draws wherever upstream builds; on 32-bit Arm (Windows RT: no Direct3D 12 or Vulkan, and\n'
         '# ANGLE gives the tablets OpenGL ES 2.0, below wgpu\'s minimum) and in the x86 test build of that path, eframe\'s\n'
         '# glow renderer draws: OpenGL ES through ANGLE. glutin: Craft RT\'s patch picks ANGLE\'s renderer.\n'
         '[target.\'cfg(%s)\'.dependencies]\n' % NA +
         'eframe = { workspace = true, features = ["wgpu"] }\n\n'
         '[target.\'cfg(%s)\'.dependencies]\n' % A +
         'eframe = { workspace = true, features = ["glow"] }\n'
         'glutin = { version = "0.32", default-features = false }   # EGL only (eframe patch 0001); RT has no WGL\n\n'
         '[target.\'cfg(target_os = "linux")\'.dependencies]\n', 1),
    ])
    edit('apps/gridcraft/build.rs', [
        ('    let mut res = winresource::WindowsResource::new();\n',
         '    // GridCraft RT: printing\'s in-box DLLs delay-loaded, as PdfCraft and PhotoCraft do: Windows.Data.Pdf and\n'
         '    // prntvpt aren\'t on every Windows (print.rs checks before the first call), and a load-time import of a\n'
         '    // missing DLL stops the program before main.\n'
         '    if std::env::var("CARGO_CFG_TARGET_ENV").as_deref() == Ok("msvc") {\n'
         '        println!("cargo:rustc-link-arg-bins=/DELAYLOAD:windows.data.pdf.dll");\n'
         '        println!("cargo:rustc-link-arg-bins=/DELAYLOAD:prntvpt.dll");\n'
         '        println!("cargo:rustc-link-arg-bins=delayimp.lib");\n'
         '    }\n'
         '    // GridCraft RT: Windows RT 8.1 programs at subsystem 6.02 (32-bit Arm), as 7-Zip RT, MDM RT and PdfCraft RT;\n'
         '    // this comes after the build config\'s /SUBSYSTEM:CONSOLE,6.02 for console programs, so the GUI keeps its own.\n'
         '    if std::env::var("CARGO_CFG_TARGET_ARCH").as_deref() == Ok("arm") {\n'
         '        println!("cargo:rustc-link-arg-bins=/SUBSYSTEM:WINDOWS,6.02");\n'
         '    }\n'
         '    let mut res = winresource::WindowsResource::new();\n', 1),
    ])
    edit('apps/gridcraft/src/print.rs', [
        ('use gridcraft_ui_egui::printing::{Destination, Discover, Duplex, Printer, Settings, Submit};\n',
         'use gridcraft_ui_egui::printing::{Destination, Discover, Duplex, Printer, Settings, Submit};\n\n'
         '/// GridCraft RT: printing\'s in-box DLLs are delay-loaded (build.rs), and a delay-loaded DLL that is missing ends\n'
         '/// the program at its first call: Windows.Data.Pdf draws the job, prntvpt handles print tickets, and a trimmed\n'
         '/// Windows (or Windows RT) may lack either. The first one missing from System32, if any.\n'
         'fn missing_print_dll() -> Option<&\'static str> {\n'
         '    if !cfg!(windows) {\n'
         '        return None;\n'
         '    }\n'
         '    let system = std::path::PathBuf::from(std::env::var_os("SystemRoot")?).join("System32");\n'
         '    ["windows.data.pdf.dll", "prntvpt.dll"].into_iter().find(|dll| !system.join(dll).is_file())\n'
         '}\n', 1),
        ('            let printers = craft_print::printers().into_iter().map(Printer::from).collect();\n',
         '            // GridCraft RT: no printers listed when printing\'s delay-loaded DLLs aren\'t there.\n'
         '            let printers = match missing_print_dll() {\n'
         '                Some(dll) => {\n'
         '                    log::warn!("printing: {dll} isn\'t on this Windows, so no printers are listed");\n'
         '                    Vec::new()\n'
         '                }\n'
         '                None => craft_print::printers().into_iter().map(Printer::from).collect(),\n'
         '            };\n', 1),
        ('            let _ = sender.send(craft_print::submit(&bytes, &job).map_err(|error| error.to_string()));\n',
         '            // GridCraft RT: an error message instead of a crash when printing\'s delay-loaded DLLs aren\'t there.\n'
         '            let result = match missing_print_dll() {\n'
         '                Some(dll) => Err(format!("Printing needs {dll}, which this Windows doesn\'t have.")),\n'
         '                None => craft_print::submit(&bytes, &job).map_err(|error| error.to_string()),\n'
         '            };\n'
         '            let _ = sender.send(result);\n', 1),
    ])
    wcfg = '#[cfg(target_os = "windows")]\n'
    wcfg_rt = '#[cfg(all(target_os = "windows", %s))]\n' % NA
    edit('apps/gridcraft/src/main.rs', [
        ('#[cfg(any(target_os = "windows", target_os = "macos", test))]\nmod graphics;\n',
         '// GridCraft RT: wgpu\'s setup; no wgpu on 32-bit Arm (eframe\'s glow renderer there).\n'
         '#[cfg(all(any(target_os = "windows", target_os = "macos", test), %s))]\nmod graphics;\n' % NA, 1),
        ('    ' + wcfg + '    let backend_override = eframe::wgpu::Backends::from_env();\n'
         '    ' + wcfg + '    let (options, first_backends) = {\n',
         '    ' + wcfg_rt + '    let backend_override = eframe::wgpu::Backends::from_env();\n'
         '    ' + wcfg_rt + '    let (options, first_backends) = {\n', 1),
        ('    ' + wcfg + '    let retry_options = options.clone();\n',
         '    ' + wcfg_rt + '    let retry_options = options.clone();\n'
         '    // GridCraft RT: no wgpu on 32-bit Arm: eframe\'s glow renderer, OpenGL ES through ANGLE (Craft RT\'s glutin\n'
         '    // patch: Direct3D 9 first there, the Tegra tablets\' renderer; Direct3D 11 once more below).\n'
         '    #[cfg(%s)]\n' % A +
         '    let options = eframe::NativeOptions { renderer: eframe::Renderer::Glow, ..options };\n'
         '    #[cfg(%s)]\n' % A +
         '    let retry_options = options.clone();\n', 1),
        ('    fn on_exit(&mut self) {\n',
         '    // GridCraft RT: with eframe\'s glow renderer (32-bit Arm, x86 test build) on_exit also gets the GL context.\n'
         '    fn on_exit(&mut self, #[cfg(%s)] _gl: Option<&eframe::glow::Context>) {\n' % A, 1),
        ('                gridcraft_ui_egui::framework::install(&cc.egui_ctx)?;\n',
         '                gridcraft_ui_egui::framework::install(&cc.egui_ctx)?;\n'
         '                #[cfg(%s)]\n' % A +
         '                log::info!("renderer: OpenGL ES (glow) on ANGLE, {}", match glutin::api::egl::display::craft_rt_angle() {\n'
         '                    glutin::api::egl::display::CRAFT_RT_ANGLE_D3D9 => "Direct3D 9",\n'
         '                    glutin::api::egl::display::CRAFT_RT_ANGLE_D3D11 => "Direct3D 11",\n'
         '                    glutin::api::egl::display::CRAFT_RT_ANGLE_D3D11_9_3 => "Direct3D 11 at feature level 9_3",\n'
         '                    _ => "its default renderer",\n'
         '                });\n', 1),
        ('    ' + wcfg + '    let result = if let Err(eframe::Error::Wgpu(e)) = &result\n',
         '    ' + wcfg_rt + '    let result = if let Err(eframe::Error::Wgpu(e)) = &result\n', 1),
        ('''        graphics::configure_backends(&mut options, backends);
        run(options)
    } else {
        result
    };
''', '''        graphics::configure_backends(&mut options, backends);
        run(options)
    } else {
        result
    };
    // GridCraft RT: OpenGL ES on ANGLE's Direct3D 9 renderer didn't start before the app existed (not a Tegra?): once
    // more on its Direct3D 11 renderer (feature level 9_3 GPUs such as Adreno), unless CRAFT_ANGLE picked one by hand.
    #[cfg(%s)]
    let result = if let Err(e) = &result
        && std::env::var_os("CRAFT_ANGLE").is_none()
        && glutin::api::egl::display::craft_rt_angle() == glutin::api::egl::display::CRAFT_RT_ANGLE_D3D9
        && let Some(app) = pending.take()
    {
        log::error!("graphics: OpenGL ES on ANGLE's Direct3D 9 renderer didn't start ({e}); trying its Direct3D 11 renderer");
        pending.set(Some(app));
        glutin::api::egl::display::craft_rt_set_angle(glutin::api::egl::display::CRAFT_RT_ANGLE_D3D11);
        run(retry_options)
    } else {
        result
    };
''' % A, 1),
    ])


def identity():
    edit('crates/ui-egui/src/channel.rs', [
        ('        Channel::Stable => "GridCraft",\n',
         '        // GridCraft RT: the unofficial build\'s own name (window titles, About, eframe\'s app name).\n'
         '        Channel::Stable => "GridCraft RT",\n', 1),
        ('assert_eq!(name_for(Channel::Stable), "GridCraft");', 'assert_eq!(name_for(Channel::Stable), "GridCraft RT");', 1),
    ])
    edit('apps/gridcraft/src/app_dirs.rs', [
        ('        "windows" => env("APPDATA").map(|a| PathBuf::from(a).join("GridCraft")),\n',
         '        // GridCraft RT: its own folder, so it never mixes with an official GridCraft\'s settings.\n'
         '        "windows" => env("APPDATA").map(|a| PathBuf::from(a).join("GridCraft RT")),\n', 1),
        ('appdata.join("GridCraft"))', 'appdata.join("GridCraft RT"))', 1),
    ])
    edit('crates/ui-egui/src/lib.rs', [
        ('    accent: Some([0x1f, 0x9d, 0x55]),\n    ..craft_update::suite::GRIDCRAFT\n',
         '    accent: Some([0x1f, 0x9d, 0x55]),\n'
         '    // GridCraft RT: updates come from the fork\'s releases, never the official builds (no 32-bit Arm ones).\n'
         '    name: "GridCraft RT",\n'
         '    developer: "Hamed Ghorbani (unofficial build)",\n'
         '    repo: "hamed7ir/craft-rt",\n'
         '    ..craft_update::suite::GRIDCRAFT\n', 1),
    ])
    edit('apps/gridcraft/build.rs', [
        ('.set("ProductName", if nightly { "GridCraft Nightly" } else { "GridCraft" })',
         '.set("ProductName", if nightly { "GridCraft Nightly" } else { "GridCraft RT" })', 1),
        ('.set("FileDescription", if nightly { "GridCraft Nightly spreadsheet" } else { "GridCraft spreadsheet" })',
         '.set("FileDescription", if nightly { "GridCraft Nightly spreadsheet" } else { "GridCraft RT spreadsheet" })', 1),
        ('.set("CompanyName", "Learning Machines LLC")', '.set("CompanyName", "GridCraft RT (unofficial build)")', 1),
    ])
    edit('apps/gridcraft/src/main.rs', [
        ('println!("GridCraft {}", gridcraft_ui_egui::channel::version());',
         'println!("GridCraft RT {}", gridcraft_ui_egui::channel::version());', 1),
    ])
    # message box titles: the channel's name (GridCraft RT) instead of a fixed "GridCraft"
    for f, n, m in (('commands.rs', 2, 0), ('editing.rs', 10, 1), ('files.rs', 2, 0)):
        pairs = [('("GridCraft".into(), ', '(crate::channel::name().into(), ', n)]
        if m:
            pairs.append(('"GridCraft".to_string()', 'crate::channel::name().to_string()', m))
        edit('crates/ui-egui/src/app/' + f, pairs)


def debrand():
    edit('crates/ui-egui/src/dialogs/about.rs', [
        ('''            ui.label("A clean-room, open-source, Rust-native spreadsheet. Part of ArtCraft.");
            ui.hyperlink_to("getartcraft.com/apps/gridcraft", "https://getartcraft.com/apps/gridcraft");
            ui.hyperlink_to("Join the ArtCraft Discord", "https://discord.gg/artcraft");
''', '''            // GridCraft RT: not translated on purpose (the fork's text), and no ArtCraft marks: plain text only
            // (docs/brand/LICENSE-brand.txt).
            ui.label("GridCraft RT is an unofficial build of GridCraft for Windows RT 8.1 and Windows 10 on 32-bit Arm, not made by storytold. Based on GridCraft by the ArtCraft team.");
            ui.hyperlink_to("Report problems: github.com/hamed7ir/craft-rt", "https://github.com/hamed7ir/craft-rt");
''', 1),
    ])
    edit('apps/gridcraft/src/native_menu.rs', [
        ('''                ("GridCraft on getartcraft.com", "url:https://getartcraft.com/apps/gridcraft", None),
                ("Join the ArtCraft Discord…", "url:https://discord.gg/artcraft", None),
''', '''                // GridCraft RT: the fork's page instead of ArtCraft's site and community (no ArtCraft marks).
                ("GridCraft RT on GitHub", "url:https://github.com/hamed7ir/craft-rt", None),
''', 1),
    ])


for step in STEPS:
    {'arm32': arm32, 'identity': identity, 'debrand': debrand}[step]()
print('gridcraft rt: ' + ', '.join(STEPS) + ' ok')
