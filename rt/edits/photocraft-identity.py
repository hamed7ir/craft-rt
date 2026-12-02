# PhotoCraft RT identity and brand removal (as pdfcraft-identity.py + pdfcraft-debrand.py): own data folders, names,
# version info, About notice, update check on the fork; no ArtCraft name/links in the UI (docs/brand/LICENSE-brand.txt:
# a distributed modified version must remove the ArtCraft marks; plain "based on PhotoCraft by the ArtCraft team" ok).
# Run once in the PhotoCraft tree: python -I photocraft-identity.py <tree>
import os, sys
T = sys.argv[1]
RT = 'PhotoCraft RT'


def edit(path, pairs):
    p = os.path.join(T, path)
    s = open(p, encoding='utf-8', newline='').read()
    for old, new, n in pairs:
        k = s.count(old)
        assert k == n, (path, old[:70], k)
        s = s.replace(old, new)
    open(p, 'w', encoding='utf-8', newline='').write(s)


# folders: %APPDATA%\PhotoCraft RT (settings, logs), %LOCALAPPDATA%\PhotoCraft RT\Recovery
edit('apps/photocraft/src/app_dirs.rs', [
    ('return Some(PathBuf::from(local).join("Photocraft").join(RECOVERY));',
     'return Some(PathBuf::from(local).join("%s").join(RECOVERY));' % RT, 1),
    ('return env("APPDATA").filter(|a| !a.is_empty()).map(|a| PathBuf::from(a).join("Photocraft"));',
     'return env("APPDATA").filter(|a| !a.is_empty()).map(|a| PathBuf::from(a).join("%s"));' % RT, 1),
])
edit('apps/photocraft/src/main.rs', [
    ('            .with_title("PhotoCraft")\n', '            .with_title("%s")\n' % RT, 1),
    ('    let result = eframe::run_native(\n        "PhotoCraft",\n', '    let result = eframe::run_native(\n        "%s",\n' % RT, 1),
])
edit('apps/photocraft/build.rs', [
    ('.set("ProductName", "PhotoCraft")', '.set("ProductName", "%s")' % RT, 1),
    ('.set("FileDescription", "PhotoCraft image editor")', '.set("FileDescription", "%s")' % RT, 1),
    ('.set("CompanyName", "Learning Machines LLC")', '.set("CompanyName", "%s (unofficial build)")' % RT, 1),
])
edit('crates/ui-egui/src/panels/title_bar.rs', [
    ('if show_name { d.doc.name.as_str() } else { "PhotoCraft" }', 'if show_name { d.doc.name.as_str() } else { "%s" }' % RT, 1),
    ('.unwrap_or_else(|| "PhotoCraft".into());', '.unwrap_or_else(|| "%s".into());' % RT, 1),
    ('d.doc.name)).unwrap_o', 'd.doc.name)).unwrap_o', 1),
    ('\\u{2014} PhotoCraft"', '\\u{2014} %s"' % RT, 1),
])
edit('crates/ui-egui/src/menus/native_menu.rs', [('pub const APP_NAME: &str = "PhotoCraft";', 'pub const APP_NAME: &str = "%s";' % RT, 1)])
edit('crates/ui-egui/src/canvas/start_screen.rs', [
    ('layout_no_wrap(tl!("PhotoCraft").into()', 'layout_no_wrap("%s".into()' % RT, 1),
    ('    render_rail_link(app, ui, rail_w, tl!("Discord"), "message-square", crate::links::DISCORD);\n', '', 1),
])
edit('crates/ui-egui/src/gpu_status.rs', [('format!("PhotoCraft {}", photocraft_engine::build_info::long_version())',
                                            'format!("%s {}", photocraft_engine::build_info::long_version())' % RT, 1)])
# About: the fork's notice, a plain-text credit, no Discord button
edit('crates/ui-egui/src/dialogs.rs', [
    ('''            ui.label(tl!("PhotoCraft — an open-source, native image editor written in Rust."));
''', '''            ui.label(tl!("PhotoCraft — an open-source, native image editor written in Rust."));
            // PhotoCraft RT: not translated on purpose (the fork's text), and no ArtCraft marks.
            ui.label(egui::RichText::new("PhotoCraft RT is an unofficial build of PhotoCraft for Windows RT 8.1 and Windows 10 on 32-bit Arm, not made by storytold. Report its problems at github.com/hamed7ir/craft-rt.").small());
            ui.label("Based on PhotoCraft by the ArtCraft team.");
''', 1),
    ('''                crate::links::discord_button(app, ui, 220.0);
                ui.add_space(8.0);
''', '', 1),
])
# links: the fork's GitHub; no ArtCraft Discord / website
edit('crates/ui-egui/src/links.rs', [
    ('pub const GITHUB: &str = "https://github.com/storytold/photocraft";',
     '// PhotoCraft RT: problems with this build go to the fork.\npub const GITHUB: &str = "https://github.com/hamed7ir/craft-rt";', 1),
    ('pub const ISSUES: &str = "https://github.com/storytold/photocraft/issues";',
     'pub const ISSUES: &str = "https://github.com/hamed7ir/craft-rt/issues";', 1),
    ('&[("help.discord", DISCORD), ("help.website", APP_PAGE), ("help.artcraftWebsite", ARTCRAFT_WEBSITE), ("help.github", GITHUB), ("help.reportIssue", ISSUES)];',
     '&[("help.website", APP_PAGE), ("help.github", GITHUB), ("help.reportIssue", ISSUES)];', 1),
    ('let links = [(tl!("PhotoCraft website"), APP_PAGE), (tl!("GitHub"), GITHUB), (tl!("ArtCraft"), ARTCRAFT_WEBSITE)];',
     'let links = [(tl!("PhotoCraft website"), APP_PAGE), (tl!("GitHub"), GITHUB)];', 1),
])
edit('crates/engine/src/shell_commands.rs', [
    ('    ("help.discord", "Join the ArtCraft Discord…", &["Help"], None),\n', '', 1),
    ('    ("help.artcraftWebsite", "ArtCraft Website", &["Help"], None),\n', '', 1),
])
edit('crates/ui-egui/src/lib.rs', [
    ('    accent: Some([0x2f, 0x7b, 0xf5]),\n    ..craft_update::suite::PHOTOCRAFT\n',
     '    accent: Some([0x2f, 0x7b, 0xf5]),\n    // PhotoCraft RT: updates come from the fork\'s releases, never the official builds (no 32-bit Arm ones).\n'
     '    name: "%s",\n    repo: "hamed7ir/craft-rt",\n    developer: "Hamed Ghorbani (unofficial build)",\n'
     '    ..craft_update::suite::PHOTOCRAFT\n' % RT, 1),
])
edit('Cargo.toml', [('[workspace.lints.rust]\nunsafe_code = "forbid"\n',
     '[workspace.lints.rust]\nunsafe_code = "forbid"\n# PhotoCraft RT: the build\'s own cfgs (32-bit Arm build, x86 test build of its drawing path).\n'
     'unexpected_cfgs = { level = "warn", check-cfg = ["cfg(craft_rt)", "cfg(craft_rt_angle)"] }\n', 1)])
print('photocraft identity ok')
