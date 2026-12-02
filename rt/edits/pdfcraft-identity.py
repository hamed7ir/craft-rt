# PdfCraft RT identity: own data folders, window title, version info, About notice, update check on the fork.
# Run once in the PdfCraft tree (python -I pdfcraft-identity.py <tree>); asserts every edit applies exactly.
import re, sys, os
T = sys.argv[1]
def edit(path, pairs):
    p = os.path.join(T, path)
    s = open(p, encoding='utf-8', newline='').read()
    for old, new, n in pairs:
        if old.startswith('re:'):
            s, k = re.subn(old[3:], new, s, flags=re.M)
        else:
            k = s.count(old); s = s.replace(old, new)
        assert k == n, (path, old[:60], k)
    open(p, 'w', encoding='utf-8', newline='').write(s)
RT = 'PdfCraft RT'
edit('apps/pdfcraft/src/main.rs', [
    ('eframe::storage_dir("PdfCraft")', 'eframe::storage_dir("%s")' % RT, 3),
    (r're:^(\s+)"PdfCraft",$', r'\1"%s",' % RT, 3),
    ('.with_title("PdfCraft")', '.with_title("%s")' % RT, 1),
    ('fn migrate_legacy_folders() {\n', 'fn migrate_legacy_folders() {\n    // PdfCraft RT: no former name, and the official PdfCraft\'s folders are not ours.\n    if cfg!(windows) {\n        return;\n    }\n', 1),
])
edit('apps/pdfcraft/src/single_instance.rs', [('.join("PdfCraft").join(name)', '.join("%s").join(name)' % RT, 1)])
edit('crates/ui-egui/src/canvas/image_pick.rs', [('d.join("PdfCraft").join("Clipboard")', 'd.join("%s").join("Clipboard")' % RT, 1)])
edit('crates/ui-egui/src/persist/recovery.rs', [('d.join("PdfCraft")', 'd.join("%s")' % RT, 2)])
edit('crates/ui-egui/src/app.rs', [('"PdfCraft".to_owned()', '"%s".to_owned()' % RT, 1),
                                   ('"{name}{mark} — PdfCraft"', '"{name}{mark} — %s"' % RT, 1)])
edit('crates/ui-egui/src/dialogs.rs', [
    ('egui::RichText::new("PdfCraft").font(theme::semibold(20.0))', 'egui::RichText::new("%s").font(theme::semibold(20.0))' % RT, 1),
    ('            ui.label(tl!("A clean-room, open-source PDF application written in Rust. MIT OR Apache-2.0."));\n',
     '            ui.label(tl!("A clean-room, open-source PDF application written in Rust. MIT OR Apache-2.0."));\n'
     '            // PdfCraft RT: not translated on purpose (the notice is the fork\'s, not upstream\'s text).\n'
     '            ui.label(egui::RichText::new("PdfCraft RT is an unofficial build of PdfCraft for Windows RT 8.1 and Windows 10 on 32-bit Arm, '
     'not made by storytold. Report its problems at github.com/hamed7ir/craft-rt.").color(t.text_muted).small());\n', 1),
])
edit('crates/ui-egui/src/lib.rs', [('    accent: Some([0xb7, 0x02, 0x28]),\n    ..craft_update::suite::PDFCRAFT\n',
     '    accent: Some([0xb7, 0x02, 0x28]),\n    // PdfCraft RT: updates come from the fork\'s releases, never the official builds (no 32-bit Arm ones).\n'
     '    name: "%s",\n    repo: "hamed7ir/craft-rt",\n    ..craft_update::suite::PDFCRAFT\n' % RT, 1)])
edit('apps/pdfcraft/build.rs', [('.set("ProductName", "PdfCraft")', '.set("ProductName", "%s")' % RT, 1),
                                ('.set("FileDescription", "PdfCraft PDF workbench")', '.set("FileDescription", "%s")' % RT, 1)])
edit('Cargo.toml', [('[workspace.lints.rust]\nunsafe_code = "forbid"\n',
     '[workspace.lints.rust]\nunsafe_code = "forbid"\n# PdfCraft RT: the build\'s own cfgs (32-bit Arm build, x86 test build of its drawing path).\n'
     'unexpected_cfgs = { level = "warn", check-cfg = ["cfg(craft_rt)", "cfg(craft_rt_angle)"] }\n', 1)])
print('identity ok')
