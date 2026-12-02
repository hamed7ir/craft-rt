# DesignCraft RT changes to upstream's DesignCraft v0.22.0, in three steps (each also usable alone, in this order):
#   arm32     eframe's glow renderer (OpenGL ES through ANGLE) on 32-bit Arm and in the x86 test build (`--cfg
#             craft_rt_angle`) instead of wgpu (Windows RT has no Direct3D 12 or Vulkan, and ANGLE gives the tablets
#             OpenGL ES 2.0, below wgpu's minimum). DesignCraft's own wgpu start (gpu.rs: adapter choice, backend
#             fallback file, first-frame watch and restarts; gpu_limits.rs) is left out there; pages are drawn by
#             vello_cpu. Direct3D 9 first (glutin patch); when ANGLE doesn't start before the app exists, once more in
#             a fresh process with its Direct3D 11 renderer. Printing's in-box DLLs (Windows.Data.Pdf, prntvpt)
#             delay-loaded in both programs and checked before use. Windows RT 8.1 programs at subsystem 6.02.
#   identity  DesignCraft RT: its own name, data folder (%APPDATA%\DesignCraft RT: settings, recovery, logs), version
#             info and update source (github.com/hamed7ir/craft-rt releases).
#   debrand   no ArtCraft marks (docs/brand/LICENSE-brand.txt: a published changed version must remove them): the
#             ArtCraft mark's outline (about.rs) is gone, About and the start screen say what this build is, the
#             Discord buttons (About, start screen, application bar) are gone, the community links (engine
#             links.rs: Help, About, start screen, CLI, MCP) point at the fork, and "More ArtCraft apps" is gone.
#   python -I designcraft-rt.py <tree> [arm32] [identity] [debrand]   (no step names = all three)
import os, re, sys
T = sys.argv[1]
STEPS = sys.argv[2:] or ['arm32', 'identity', 'debrand']
A = 'any(target_arch = "arm", craft_rt_angle)'
NA = 'not(%s)' % A
FORK = 'https://github.com/hamed7ir/craft-rt'
ABOUT = ('DesignCraft RT is an unofficial build of DesignCraft for Windows RT 8.1 and Windows 10 on 32-bit Arm, not '
         'made by storytold. Based on DesignCraft by the ArtCraft team.')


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


def edit_re(path, pattern, repl, n):
    """One regular-expression replacement, matched exactly `n` times (an LF file)."""
    p = os.path.join(T, path)
    s = open(p, encoding='utf-8', newline='').read()
    assert '\r\n' not in s, path
    s, k = re.subn(pattern, repl, s)
    assert k == n, (path, pattern[:70], k)
    open(p, 'w', encoding='utf-8', newline='').write(s)


def new_file(path, text):
    """A file upstream doesn't have. Already there with this text (a tree regenerated with `git checkout -- .`, which
    leaves untracked files) is fine; anything else is an error."""
    p = os.path.join(T, path)
    if os.path.exists(p):
        assert open(p, encoding='utf-8', newline='').read() == text, p
        return
    open(p, 'w', encoding='utf-8', newline='').write(text)


def gate(text, indent):
    """`text` (whole statements at `indent` spaces) behind cfg(not 32-bit Arm)."""
    return '%s#[cfg(%s)]\n%s' % (' ' * indent, NA, text)


DELAYLOAD = (
    '    if std::env::var("CARGO_CFG_TARGET_ENV").as_deref() == Ok("msvc") {\n'
    '        println!("cargo:rustc-link-arg-bins=/DELAYLOAD:windows.data.pdf.dll");\n'
    '        println!("cargo:rustc-link-arg-bins=/DELAYLOAD:prntvpt.dll");\n'
    '        println!("cargo:rustc-link-arg-bins=delayimp.lib");\n'
    '    }\n')


def arm32():
    edit('Cargo.toml', [
        ('[workspace.lints.rust]\nunsafe_code = "forbid"\n',
         '[workspace.lints.rust]\nunsafe_code = "forbid"\n'
         '# DesignCraft RT: the build\'s own cfg (craft_rt_angle: the x86 test build of the 32-bit Arm drawing path).\n'
         'unexpected_cfgs = { level = "warn", check-cfg = [\'cfg(craft_rt_angle)\'] }\n', 1),
    ])
    edit('apps/designcraft/Cargo.toml', [
        ('eframe = { workspace = true, features = ["default_fonts", "wgpu", "accesskit", "wayland", "x11", "links", "clipboard"] }\n',
         'eframe = { workspace = true, features = ["default_fonts", "accesskit", "wayland", "x11", "links", "clipboard"] }\n', 1),
        ('[target.\'cfg(not(target_arch = "wasm32"))\'.dependencies]\n',
         '# DesignCraft RT: wgpu draws wherever upstream builds; on 32-bit Arm (Windows RT: no Direct3D 12 or Vulkan, and\n'
         '# ANGLE gives the tablets OpenGL ES 2.0, below wgpu\'s minimum) and in the x86 test build of that path, eframe\'s\n'
         '# glow renderer draws: OpenGL ES through ANGLE. glutin: Craft RT\'s patch picks ANGLE\'s renderer;\n'
         '# raw-window-handle: the window frame\'s handle traits, which eframe otherwise gives through wgpu.\n'
         '[target.\'cfg(%s)\'.dependencies]\n' % NA +
         'eframe = { workspace = true, features = ["wgpu"] }\n\n'
         '[target.\'cfg(%s)\'.dependencies]\n' % A +
         'eframe = { workspace = true, features = ["glow"] }\n'
         'glutin = { version = "0.32", default-features = false }   # EGL only (eframe patch 0001); RT has no WGL\n'
         'raw-window-handle = { workspace = true }\n\n'
         '[target.\'cfg(not(target_arch = "wasm32"))\'.dependencies]\n', 1),
    ])
    edit('apps/designcraft/build.rs', [
        ('    let mut res = winresource::WindowsResource::new();\n',
         '    // DesignCraft RT: printing\'s in-box DLLs delay-loaded, as PdfCraft and GridCraft do: Windows.Data.Pdf and\n'
         '    // prntvpt aren\'t on every Windows (the engine\'s print.rs checks before the first call), and a load-time\n'
         '    // import of a missing DLL stops the program before main.\n' + DELAYLOAD +
         '    // DesignCraft RT: Windows RT 8.1 programs at subsystem 6.02 (32-bit Arm), as 7-Zip RT, MDM RT and PdfCraft RT;\n'
         '    // this comes after the build config\'s /SUBSYSTEM:CONSOLE,6.02 for console programs, so the GUI keeps its own.\n'
         '    if std::env::var("CARGO_CFG_TARGET_ARCH").as_deref() == Ok("arm") {\n'
         '        println!("cargo:rustc-link-arg-bins=/SUBSYSTEM:WINDOWS,6.02");\n'
         '    }\n'
         '    let mut res = winresource::WindowsResource::new();\n', 1),
    ])
    new_file('apps/designcraft-cli/build.rs',
             '//! DesignCraft RT: the CLI links the engine\'s printing too (`file.print` is an engine command), so printing\'s\n'
             '//! in-box DLLs are delay-loaded here as in the app (apps/designcraft/build.rs): a load-time import of a DLL\n'
             '//! that Windows lacks would stop the CLI before main.\n'
             'fn main() {\n' + DELAYLOAD + '}\n')
    edit('crates/engine/src/cmd/print.rs', [
        ('fn printers() -> Value {\n    let printers = craft_print::printers();\n',
         '/// DesignCraft RT: printing\'s in-box DLLs are delay-loaded (the programs\' build.rs), and a delay-loaded DLL that\n'
         '/// is missing ends the program at its first call: Windows.Data.Pdf draws the job, prntvpt handles print tickets,\n'
         '/// and a trimmed Windows (or Windows RT) may lack either. The first one missing from System32, if any.\n'
         'fn missing_print_dll() -> Option<&\'static str> {\n'
         '    if !cfg!(windows) {\n'
         '        return None;\n'
         '    }\n'
         '    let system = std::path::PathBuf::from(std::env::var_os("SystemRoot")?).join("System32");\n'
         '    ["windows.data.pdf.dll", "prntvpt.dll"].into_iter().find(|dll| !system.join(dll).is_file())\n'
         '}\n\n'
         'fn printers() -> Value {\n'
         '    // DesignCraft RT: no printers listed when printing\'s delay-loaded DLLs aren\'t there.\n'
         '    let printers = match missing_print_dll() {\n'
         '        Some(dll) => {\n'
         '            log::warn!("printing: {dll} isn\'t on this Windows, so no printers are listed");\n'
         '            Vec::new()\n'
         '        }\n'
         '        None => craft_print::printers(),\n'
         '    };\n', 1),
        ('    print_with(s, p, craft_print::submit)\n',
         '    print_with(s, p, |pdf: &[u8], job: &craft_print::Job| match missing_print_dll() {\n'
         '        // DesignCraft RT: an error message instead of a crash when printing\'s delay-loaded DLLs aren\'t there.\n'
         '        Some(dll) => Err(craft_print::Error::Spool(format!("Printing needs {dll}, which this Windows doesn\'t have."))),\n'
         '        None => craft_print::submit(pdf, job),\n'
         '    })\n', 1),
    ])
    edit('apps/designcraft/src/window_frame.rs', [
        ('    use eframe::wgpu::rwh::{HasWindowHandle, RawWindowHandle};\n',
         '    #[cfg(%s)]\n' % NA +
         '    use eframe::wgpu::rwh::{HasWindowHandle, RawWindowHandle};\n'
         '    // DesignCraft RT: no wgpu on 32-bit Arm; the same raw-window-handle 0.6 traits, directly.\n'
         '    #[cfg(%s)]\n' % A +
         '    use raw_window_handle::{HasWindowHandle, RawWindowHandle};\n', 1),
    ])
    ui_watch = (
        '            if let Some(note) = self.startup.take_notice() {\n'
        '                self.app.status(note);\n'
        '            }\n'
        '            // The third UI callback: two frames went through `ui`, so the first was presented and\n'
        '            // the driver survived it (a fault at the first present is what `gpu` falls back for).\n'
        '            if self.frames == 2 {\n'
        '                self.startup.presented();\n'
        '            }\n'
        '            self.frames = self.frames.saturating_add(1);\n'
        '            if u64::from(self.frames) >= gpu::STARTUP_FRAMES\n'
        '                && let Some(device) = self.log_errors_after_startup.take()\n'
        '            {\n'
        '                gpu_limits::log_uncaptured_errors(&device);\n'
        '            }\n')
    wgpu_start = (
        '    // The adapter\'s largest texture side and buffer instead of eframe\'s 8192 and wgpu\'s 256 MiB, so a\n'
        '    // window across several monitors keeps its surface and a large frame its vertex buffer (see `gpu_limits`).\n'
        '    gpu_limits::request_adapter_sizes(&mut options);\n'
        '    // The graphics backend, decided before the window exists: a driver that faults takes the\n'
        '    // process down before any Rust code can catch it (see `gpu::backend`).\n'
        '    let fallback = gpu::backend::Fallback::begin(\n'
        '        if no_prefs() { None } else { profile::config_dir().map(|d| d.join(gpu::backend::FILE)) },\n'
        '        env!("CARGO_PKG_VERSION"),\n'
        '        &gpu::backend::skipped_backends(&skip),\n'
        '    );\n'
        '    let instance_backends = fallback.as_ref().map(gpu::backend::Fallback::backends);\n'
        '    let startup = std::sync::Arc::new(gpu::Startup::new(fallback, skip.clone()));\n'
        '    // The adapter: the GPU that drives the (primary) display unless `WGPU_POWER_PREF` chooses a\n'
        '    // kind; a GPU without a monitor reset its driver and took every monitor down. Logged first:\n'
        '    // the first question in every black-window report.\n'
        '    let power_env = eframe::wgpu::PowerPreference::from_env();\n'
        '    let power = gpu::power_preference(power_env);\n'
        '    let displays = gpu::preferred_displays(power_env);\n'
        '    let chosen_gpu = !gpu::automatic(power_env);\n'
        '    if chosen_gpu {\n'
        '        log::info!("graphics processor chosen by WGPU_POWER_PREF ({power:?}): which GPU drives the display isn\'t considered");\n'
        '    } else {\n'
        '        let listed: Vec<String> = displays.iter().map(ToString::to_string).collect();\n'
        '        log::info!("display GPUs (PCI vendor:device): {}", if listed.is_empty() { "unknown".to_string() } else { listed.join(", ") });\n'
        '    }\n'
        '    if let eframe::egui_wgpu::WgpuSetup::CreateNew(create) = &mut options.wgpu_options.wgpu_setup {\n'
        '        if let Some(backends) = instance_backends {\n'
        '            create.instance_descriptor.backends = backends;\n'
        '        }\n'
        '        create.instance_descriptor.flags = gpu::instance_flags();\n'
        '        // Only adapters that can show the window, in the order `gpu` gives.\n'
        '        create.native_adapter_selector = Some(gpu::selector(power, displays, startup.clone()));\n'
        '    }\n'
        '    gpu::watch_panics();\n'
        '    gpu::watch_first_frame(startup.clone());\n')
    wgpu_start_rt = (
        '    // DesignCraft RT: from here to watch_first_frame is wgpu\'s start (gpu.rs, gpu_limits.rs). On 32-bit Arm and\n'
        '    // in the x86 test build of that path eframe\'s glow renderer draws instead: OpenGL ES through ANGLE (Craft\n'
        '    // RT\'s glutin patch: Direct3D 9 first there, the Tegra tablets\' renderer; Direct3D 11 in a fresh process\n'
        '    // when that doesn\'t start, see craft_rt_finish).\n'
        '    #[cfg(%s)]\n' % A +
        '    {\n'
        '        options.renderer = eframe::Renderer::Glow;\n'
        '    }\n')
    # every statement of wgpu's start behind cfg(not 32-bit Arm), comments kept
    gated, out = [], []
    lines = wgpu_start.splitlines(keepends=True)
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith('    //'):
            out.append(line)
            i += 1
            continue
        stmt = [line]
        if not line.rstrip().endswith(';'):
            while not (lines[i].startswith('    }') or lines[i].startswith('    );')) or lines[i].startswith('    } else {'):
                i += 1
                stmt.append(lines[i])
        out.append('    #[cfg(%s)]\n' % NA)
        out.extend(stmt)
        i += 1
    edit('apps/designcraft/src/main.rs', [
        ('mod control_server;\nmod gpu;\nmod gpu_limits;\n',
         'mod control_server;\n'
         '// DesignCraft RT: wgpu\'s start (adapter choice, restarts, limits); none on 32-bit Arm (eframe\'s glow renderer there).\n'
         '#[cfg(%s)]\nmod gpu;\n#[cfg(%s)]\nmod gpu_limits;\n' % (NA, NA), 1),
        ('mod window_frame;\n\nuse designcraft_engine::Session;\n',
         'mod window_frame;\n\n'
         '/// DesignCraft RT: set once eframe has made the window and its OpenGL ES context (the app creator ran); a failure\n'
         '/// before that is ANGLE\'s renderer not starting, which main tries once more with its Direct3D 11 renderer.\n'
         '#[cfg(%s)]\n' % A +
         'static CRAFT_RT_APP_CREATED: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);\n\n'
         'use designcraft_engine::Session;\n', 1),
        ('    startup: std::sync::Arc<gpu::Startup>,\n', gate('    startup: std::sync::Arc<gpu::Startup>,\n', 4), 1),
        ('    frames: u32,\n', gate('    frames: u32,\n', 4), 1),
        ('    log_errors_after_startup: Option<eframe::wgpu::Device>,\n', gate('    log_errors_after_startup: Option<eframe::wgpu::Device>,\n', 4), 1),
        ('        self.startup.enter();\n', gate('        self.startup.enter();\n', 8), 2),
        ('        self.startup.leave();\n', gate('        self.startup.leave();\n', 8), 2),
        (ui_watch,
         '            // DesignCraft RT: wgpu\'s start-up watch (gpu.rs); none with eframe\'s glow renderer.\n'
         '            #[cfg(%s)]\n' % NA +
         '            {\n' + ''.join('    ' + l if l.strip() else l for l in ui_watch.splitlines(keepends=True)) +
         '            }\n', 1),
        ('    fn on_exit(&mut self) {\n        // A normal exit before the third frame is not a crash.\n        self.startup.presented();\n',
         '    // DesignCraft RT: with eframe\'s glow renderer (32-bit Arm, x86 test build) on_exit also gets the GL context.\n'
         '    fn on_exit(&mut self, #[cfg(%s)] _gl: Option<&eframe::glow::Context>) {\n' % A +
         '        // A normal exit before the third frame is not a crash.\n' + gate('        self.startup.presented();\n', 8), 1),
        ('            _ => match gpu::skip_arg(&text) {\n'
         '                Some(list) => command.skip = list,\n'
         '                None => command.files.push(text),\n'
         '            },\n',
         gate('            _ => match gpu::skip_arg(&text) {\n'
              '                Some(list) => command.skip = list,\n'
              '                None => command.files.push(text),\n'
              '            },\n', 12) +
         '            // DesignCraft RT: no wgpu restart option on 32-bit Arm: any other argument is a document.\n'
         '            #[cfg(%s)]\n' % A +
         '            _ => command.files.push(text),\n', 1),
        ('    let AppCommand { sample, files, skip, .. } = command;\n',
         '    let AppCommand { sample, files, skip, .. } = command;\n'
         '    #[cfg(%s)]\n' % A +
         '    let _ = &skip; // DesignCraft RT: wgpu\'s restart list, unused with eframe\'s glow renderer\n', 1),
        (wgpu_start, wgpu_start_rt + ''.join(out), 1),
        ('    let created = startup.clone();\n', gate('    let created = startup.clone();\n', 4), 1),
        ('            Box::new(move |cc| {\n'
         '                let mut restarted = None;\n'
         '                let mut device = None;\n'
         '                if let Some(rs) = &cc.wgpu_render_state {\n',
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
         '                }\n' +
         gate('                let mut restarted = None;\n', 16) +
         gate('                let mut device = None;\n', 16) +
         gate('                if let Some(rs) = &cc.wgpu_render_state {\n', 16), 1),
        ('                if let Some(line) = restarted.or_else(|| created.status_line()) {\n',
         gate('                if let Some(line) = restarted.or_else(|| created.status_line()) {\n', 16), 1),
        ('                created.ready();\n', gate('                created.ready();\n', 16), 1),
        ('                    startup: created,\n', gate('                    startup: created,\n', 20), 1),
        ('                    frames: 0,\n', gate('                    frames: 0,\n', 20), 1),
        ('                    log_errors_after_startup: device,\n', gate('                    log_errors_after_startup: device,\n', 20), 1),
        ('    match gpu::finish(run, &startup) {\n',
         gate('    let finished = gpu::finish(run, &startup);\n', 4) +
         '    #[cfg(%s)]\n' % A +
         '    let finished = craft_rt_finish(run);\n'
         '    match finished {\n', 1),
        ('fn main() -> std::process::ExitCode {\n',
         '/// DesignCraft RT: the end of a start on eframe\'s glow renderer (no wgpu restarts here). When OpenGL ES on\n'
         '/// ANGLE\'s Direct3D 9 renderer didn\'t start (the app was never created: not a Tegra?), once more in a fresh\n'
         '/// process (winit makes one event loop per process) on its Direct3D 11 renderer (feature level 9_3 GPUs such as\n'
         '/// Adreno), unless CRAFT_ANGLE picked one by hand.\n'
         '#[cfg(%s)]\n' % A +
         'fn craft_rt_finish(run: Result<eframe::Result, String>) -> Result<(), String> {\n'
         '    let error = match run {\n'
         '        Ok(Ok(())) => return Ok(()),\n'
         '        Ok(Err(e)) => e.to_string(),\n'
         '        Err(panic) => panic,\n'
         '    };\n'
         '    if !CRAFT_RT_APP_CREATED.load(std::sync::atomic::Ordering::Relaxed)\n'
         '        && std::env::var_os("CRAFT_ANGLE").is_none()\n'
         '        && glutin::api::egl::display::craft_rt_angle() == glutin::api::egl::display::CRAFT_RT_ANGLE_D3D9\n'
         '    {\n'
         '        log::error!("graphics: OpenGL ES on ANGLE\'s Direct3D 9 renderer didn\'t start ({error}); trying its Direct3D 11 renderer");\n'
         '        if let Ok(exe) = std::env::current_exe() {\n'
         '            match std::process::Command::new(exe).args(std::env::args_os().skip(1)).env("CRAFT_ANGLE", "d3d11").spawn() {\n'
         '                Ok(_) => return Ok(()),\n'
         '                Err(e) => log::error!("could not start again with Direct3D 11: {e}"),\n'
         '            }\n'
         '        }\n'
         '    }\n'
         '    Err(error)\n'
         '}\n\n'
         'fn main() -> std::process::ExitCode {\n', 1),
    ])


def identity():
    edit('crates/ui-egui/src/channel.rs', [
        ('            Self::Stable => "DesignCraft",\n',
         '            // DesignCraft RT: the unofficial build\'s own name (window title, logs, eframe\'s app name).\n'
         '            Self::Stable => "DesignCraft RT",\n', 1),
    ])
    edit('crates/ui-egui/src/about.rs', [
        ('                crate::channel::Channel::Stable => crate::i18n::tr(&app.ui.language, "DesignCraft").to_string(),\n',
         '                crate::channel::Channel::Stable => "DesignCraft RT".to_string(),\n', 1),
    ])
    edit('crates/ui-egui/src/chrome/app_bar.rs', [
        ('                Some(d) => format!("DesignCraft — {}", crate::rtl::isolate(&d.title())),\n'
         '                None => "DesignCraft".to_string(),\n',
         '                // DesignCraft RT: the channel\'s name (the unofficial build\'s own) in the title bar.\n'
         '                Some(d) => format!("{} — {}", crate::channel::name(), crate::rtl::isolate(&d.title())),\n'
         '                None => crate::channel::name().to_string(),\n', 1),
    ])
    edit('apps/designcraft/src/profile.rs', [
        ('        "windows" => env("APPDATA").map(|p| PathBuf::from(p).join("DesignCraft")),\n',
         '        // DesignCraft RT: its own folder, so it never mixes with an official DesignCraft\'s settings.\n'
         '        "windows" => env("APPDATA").map(|p| PathBuf::from(p).join("DesignCraft RT")),\n', 1),
    ])
    edit('crates/ui-egui/src/lib.rs', [
        ('    accent: Some([0x7b, 0xb5, 0x1c]),\n    ..craft_update::suite::DESIGNCRAFT\n',
         '    accent: Some([0x7b, 0xb5, 0x1c]),\n'
         '    // DesignCraft RT: updates come from the fork\'s releases, never the official builds (no 32-bit Arm ones).\n'
         '    name: "DesignCraft RT",\n'
         '    developer: "Hamed Ghorbani (unofficial build)",\n'
         '    repo: "hamed7ir/craft-rt",\n'
         '    ..craft_update::suite::DESIGNCRAFT\n', 1),
    ])
    edit('apps/designcraft/build.rs', [
        ('.set("ProductName", if nightly { "DesignCraft Nightly" } else { "DesignCraft" })',
         '.set("ProductName", if nightly { "DesignCraft Nightly" } else { "DesignCraft RT" })', 1),
        ('.set("FileDescription", if nightly { "DesignCraft Nightly page layout" } else { "DesignCraft page layout" })',
         '.set("FileDescription", if nightly { "DesignCraft Nightly page layout" } else { "DesignCraft RT page layout" })', 1),
        ('.set("CompanyName", "Learning Machines LLC")', '.set("CompanyName", "DesignCraft RT (unofficial build)")', 1),
    ])
    edit('apps/designcraft/src/build_flavor.rs', [
        ('pub const STABLE_VERSION_LINE: &str = concat!("designcraft ", env!("CARGO_PKG_VERSION"));\n',
         '// DesignCraft RT: the unofficial build\'s own name in `--version`.\n'
         'pub const STABLE_VERSION_LINE: &str = concat!("DesignCraft RT ", env!("CARGO_PKG_VERSION"));\n', 1),
    ])


def debrand():
    edit('crates/engine/src/links.rs', [
        ('/// The ArtCraft community Discord.\n'
         'pub const DISCORD: &str = "https://discord.gg/artcraft";\n'
         '/// The ArtCraft website.\n'
         'pub const WEBSITE: &str = "https://getartcraft.com";\n'
         '/// DesignCraft\'s page on the ArtCraft website.\n'
         'pub const APP_PAGE: &str = "https://getartcraft.com/apps/designcraft";\n',
         '// DesignCraft RT: the fork\'s page instead of ArtCraft\'s site and community (no ArtCraft marks in a changed\n'
         '// build, docs/brand/LICENSE-brand.txt); GITHUB and ISSUES below stay upstream\'s. The keys keep their names.\n'
         '/// Problems with DesignCraft RT.\n'
         'pub const DISCORD: &str = "%s/issues";\n' % FORK +
         '/// DesignCraft RT\'s page.\n'
         'pub const WEBSITE: &str = "%s";\n' % FORK +
         '/// DesignCraft RT\'s page.\n'
         'pub const APP_PAGE: &str = "%s";\n' % FORK, 1),
    ])
    edit('crates/engine/src/cmd/inspect.rs', [
        ('(ArtCraft Discord, website, DesignCraft page and repository)',
         '(DesignCraft RT: the fork\'s issues and page; the upstream repository and issues)', 1),
    ])
    edit('crates/ui-egui/src/menus/tables.rs', [
        ('        "Help",\n'
         '        &[\n'
         '            "ui:help.discord",\n'
         '            "-",\n'
         '            "ui:help.appPage",\n'
         '            "ui:help.github",\n'
         '            "ui:help.issues",\n'
         '            "ui:help.website",\n'
         '            "-",\n',
         '        "Help",\n'
         '        &[\n'
         '            // DesignCraft RT: the fork\'s page and problems first, upstream\'s source; no ArtCraft Discord or\n'
         '            // website items (brand license).\n'
         '            "ui:help.appPage",\n'
         '            "ui:help.discord",\n'
         '            "ui:help.github",\n'
         '            "-",\n', 1),
    ])
    edit('crates/ui-egui/src/menus/ui_commands.rs', [
        ('    ("help.discord", "Join the ArtCraft Discord…", None, "{} — opens https://discord.gg/artcraft in the browser"),\n'
         '    ("help.appPage", "DesignCraft Website…", None, "{} — opens https://getartcraft.com/apps/designcraft"),\n'
         '    ("help.github", "DesignCraft on GitHub…", None, "{} — opens https://github.com/storytold/designcraft"),\n'
         '    ("help.issues", "Report an Issue…", None, "{} — opens the GitHub issue tracker"),\n'
         '    ("help.website", "ArtCraft Website…", None, "{} — opens https://getartcraft.com"),\n'
         '    ("help.app", "ArtCraft App Page…", None, "{app} — opens https://getartcraft.com/apps/{app} (e.g. photocraft)"),\n',
         '    // DesignCraft RT: the fork\'s links (no ArtCraft marks: brand license); the command ids stay for scripts.\n'
         '    ("help.discord", "Report a Problem…", None, "{} — opens the DesignCraft RT issue tracker (%s/issues)"),\n' % FORK +
         '    ("help.appPage", "DesignCraft RT on GitHub…", None, "{} — opens %s"),\n' % FORK +
         '    ("help.github", "DesignCraft on GitHub…", None, "{} — opens https://github.com/storytold/designcraft"),\n'
         '    ("help.issues", "Report an Issue Upstream…", None, "{} — opens DesignCraft\'s GitHub issue tracker"),\n'
         '    ("help.website", "DesignCraft RT Website…", None, "{} — opens %s"),\n' % FORK +
         '    ("help.app", "Craft App Source…", None, "{app} — opens https://github.com/storytold/{app} (e.g. photocraft)"),\n', 1),
    ])
    edit('crates/ui-egui/src/menus/run.rs', [
        ('                let url = format!("{}/apps/{slug}", designcraft_engine::links::WEBSITE);\n',
         '                // DesignCraft RT: the app\'s source on GitHub, not its ArtCraft page (brand license).\n'
         '                let url = format!("https://github.com/storytold/{slug}");\n', 1),
    ])
    # the mark's outline is matched by its shape, so this script never carries the artwork itself
    edit_re('crates/ui-egui/src/about.rs',
            r'/// The ArtCraft mark outline \([^\n]*\n(const MARK_PATH: &str = )"[^"\n]+";\n',
            '/// DesignCraft RT: the ArtCraft mark\'s outline is removed (brand license); `paint_mark` draws nothing and\n'
            '/// nothing calls it.\n'
            r'\1"";' '\n', 1)
    edit('crates/ui-egui/src/about.rs', [
        ('            ui.add_space(8.0);\n'
         '            let (r, _) = ui.allocate_exact_size(vec2(72.0, 72.0), Sense::hover());\n'
         '            paint_mark(ui, r, BRAND);\n'
         '            ui.add_space(6.0);\n',
         '            ui.add_space(8.0);\n'
         '            // DesignCraft RT: no ArtCraft mark here (brand license).\n', 1),
        ('            ui.label(crate::rtl::widget(\n'
         '                ui,\n'
         '                egui::RichText::new(crate::i18n::tr(&app.ui.language, "Part of the ArtCraft suite of open creative tools."))\n'
         '                    .size(12.0)\n'
         '                    .color(t.text_dim),\n'
         '            ));\n'
         '            ui.add_space(16.0);\n'
         '            if discord_button(ui, crate::i18n::tr(&app.ui.language, "Join the ArtCraft Discord"), vec2(300.0, 40.0)) {\n'
         '                open = Some("discord");\n'
         '            }\n'
         '            ui.add_space(4.0);\n'
         '            ui.label(crate::rtl::widget(\n'
         '                ui,\n'
         '                egui::RichText::new(crate::i18n::tr(&app.ui.language, "discord.gg/artcraft — help, feedback and show-and-tell"))\n'
         '                    .size(11.0)\n'
         '                    .color(t.text_dim),\n'
         '            ));\n'
         '            ui.add_space(14.0);\n'
         '            ui.horizontal(|ui| {\n'
         '                // Centre the row of links.\n'
         '                let w = 330.0;\n'
         '                ui.add_space(((ui.available_width() - w) / 2.0).max(0.0));\n'
         '                for (text, key) in\n'
         '                    [("DesignCraft page", "appPage"), ("GitHub", "github"), ("getartcraft.com", "website"), ("Report an issue", "issues")]\n'
         '                {\n'
         '                    if link(ui, crate::i18n::tr(&app.ui.language, text), links::get(key).unwrap_or_default(), t.accent) {\n'
         '                        open = Some(key);\n'
         '                    }\n'
         '                    ui.add_space(6.0);\n'
         '                }\n'
         '            });\n'
         '            ui.add_space(16.0);\n'
         '            ui.separator();\n'
         '            ui.add_space(6.0);\n'
         '            ui.label(crate::rtl::widget(\n'
         '                ui,\n'
         '                egui::RichText::new(crate::i18n::tr(&app.ui.language, "More ArtCraft apps")).font(semibold(12.0)).color(t.text_strong),\n'
         '            ));\n'
         '            ui.add_space(4.0);\n'
         '            ui.horizontal(|ui| {\n'
         '                let pad = ui.spacing().button_padding.x * 2.0 + ui.spacing().item_spacing.x;\n'
         '                let w: f32 = SIBLINGS\n'
         '                    .iter()\n'
         '                    .map(|(_, n, _)| ui.painter().layout_no_wrap(n.to_string(), egui::FontId::proportional(12.0), Color32::WHITE).size().x + pad)\n'
         '                    .sum::<f32>()\n'
         '                    - ui.spacing().item_spacing.x;\n'
         '                ui.add_space(((ui.available_width() - w) / 2.0).max(0.0));\n'
         '                for (slug, name, what) in SIBLINGS {\n'
         '                    let url = format!("{}/apps/{slug}", links::WEBSITE);\n'
         '                    let b = ui\n'
         '                        .add(egui::Button::new(egui::RichText::new(*name).size(12.0)).corner_radius(10.0))\n'
         '                        .on_hover_text(format!("{} — {url}", crate::i18n::tr(&app.ui.language, what)));\n'
         '                    if b.clicked() {\n'
         '                        app.ui.pending_urls.push(url);\n'
         '                    }\n'
         '                }\n'
         '            });\n'
         '            ui.add_space(12.0);\n',
         '            // DesignCraft RT: what this build is and the fork\'s page instead of ArtCraft\'s suite line, Discord,\n'
         '            // site and other apps (no ArtCraft marks in a changed build: brand license).\n'
         '            ui.label(egui::RichText::new("%s").size(12.0).color(t.text_dim));\n' % ABOUT +
         '            ui.add_space(14.0);\n'
         '            ui.horizontal(|ui| {\n'
         '                // Centre the row of links.\n'
         '                let w = 330.0;\n'
         '                ui.add_space(((ui.available_width() - w) / 2.0).max(0.0));\n'
         '                for (text, key) in [("DesignCraft RT on GitHub", "appPage"), ("Report a problem", "discord"), ("Upstream source", "github")] {\n'
         '                    if link(ui, text, links::get(key).unwrap_or_default(), t.accent) {\n'
         '                        open = Some(key);\n'
         '                    }\n'
         '                    ui.add_space(6.0);\n'
         '                }\n'
         '            });\n'
         '            ui.add_space(12.0);\n', 1),
    ])
    edit('crates/ui-egui/src/chrome/start_screen.rs', [
        ('        ui.horizontal(|ui| {\n'
         '            let (r, _) = ui.allocate_exact_size(vec2(44.0, 44.0), Sense::hover());\n'
         '            crate::about::paint_mark(ui, r, crate::about::BRAND);\n'
         '            ui.add_space(8.0);\n'
         '            let label = crate::i18n::tr(&app.ui.language, "Join our Discord");\n'
         '            let button = crate::about::discord_button_size(ui.ctx(), label, BUTTON);\n'
         '            let text_width = (ui.available_width() - button.x - 16.0).max(120.0);\n'
         '            ui.vertical(|ui| {\n'
         '                ui.set_max_width(text_width);\n'
         '                ui.style_mut().wrap_mode = Some(egui::TextWrapMode::Wrap);\n'
         '                ui.label(crate::rtl::widget(\n'
         '                    ui,\n'
         '                    egui::RichText::new(crate::i18n::tr(&app.ui.language, "Join the ArtCraft community")).font(semibold(14.0)).color(t.text_strong),\n'
         '                ));\n'
         '                ui.label(crate::rtl::widget(\n'
         '                    ui,\n'
         '                    egui::RichText::new(crate::i18n::tr(&app.ui.language, "Get help, share your layouts and shape what we build next."))\n'
         '                        .size(12.0)\n'
         '                        .color(t.text_dim),\n'
         '                ));\n'
         '                ui.add_space(4.0);\n'
         '                ui.horizontal(|ui| {\n'
         '                    for (text, id) in [("DesignCraft page", "help.appPage"), ("GitHub", "help.github"), ("getartcraft.com", "help.website")] {\n',
         '        // DesignCraft RT: what this build is and the fork\'s page; no ArtCraft mark or Discord button (brand license).\n'
         '        let _ = BUTTON;\n'
         '        ui.horizontal(|ui| {\n'
         '            let text_width = ui.available_width().max(120.0);\n'
         '            ui.vertical(|ui| {\n'
         '                ui.set_max_width(text_width);\n'
         '                ui.style_mut().wrap_mode = Some(egui::TextWrapMode::Wrap);\n'
         '                ui.label(egui::RichText::new("DesignCraft RT").font(semibold(14.0)).color(t.text_strong));\n'
         '                ui.label(egui::RichText::new("%s").size(12.0).color(t.text_dim));\n' % ABOUT +
         '                ui.add_space(4.0);\n'
         '                ui.horizontal(|ui| {\n'
         '                    for (text, id) in [("DesignCraft RT on GitHub", "help.appPage"), ("Report a problem", "help.discord"), ("Upstream source", "help.github")] {\n', 1),
        ('            ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {\n'
         '                if crate::about::discord_button(ui, label, BUTTON) {\n'
         '                    let _ = app.run("help.discord", json!({}));\n'
         '                }\n'
         '            });\n',
         '', 1),
    ])
    edit('crates/ui-egui/src/chrome/app_bar.rs', [
        ('                            // Always one click away: the ArtCraft community Discord.\n'
         '                            if crate::about::discord_button(ui, "Discord", vec2(78.0, 22.0)) {\n'
         '                                let _ = app.run("help.discord", json!({}));\n'
         '                            }\n',
         '                            // DesignCraft RT: no ArtCraft Discord button in the bar (brand license).\n', 1),
    ])
    edit('crates/mcp/src/server.rs', [
        ('Community: {} (Discord), {} (app page), {} (source).',
         'Unofficial build (DesignCraft RT): {} (problems), {} (the fork), {} (upstream source).', 1),
    ])
    edit('apps/designcraft-cli/src/main.rs', [
        ('//! designcraft-cli links                   # Discord, website, app page and GitHub links\n',
         '//! designcraft-cli links                   # the fork\'s page and issues, upstream\'s GitHub links\n', 1),
        ('        "\\nCommunity: {}  ·  {}  ·  {}",\n',
         '        "\\nDesignCraft RT (unofficial build): {}  ·  {}  ·  upstream {}",\n', 1),
        ('            outln!("Discord   {DISCORD}\\nWebsite   {WEBSITE}\\nApp page  {APP_PAGE}\\nGitHub    {GITHUB}\\nIssues    {ISSUES}");\n',
         '            // DesignCraft RT: the fork\'s links first (no ArtCraft community links: brand license).\n'
         '            outln!("DesignCraft RT  {APP_PAGE}\\nProblems        {DISCORD}\\nUpstream        {GITHUB}\\nUpstream issues {ISSUES}");\n'
         '            let _ = WEBSITE;\n', 1),
    ])


for step in STEPS:
    {'arm32': arm32, 'identity': identity, 'debrand': debrand}[step]()
print('designcraft rt: ' + ', '.join(STEPS) + ' ok')
