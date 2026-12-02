# PdfCraft RT: no ArtCraft marks (docs/brand/LICENSE-brand.txt: a distributed modified version must remove the
# ArtCraft name, wordmark and mark, and may say in plain text that it is based on PdfCraft by the ArtCraft team).
# Also: help links to the fork, not to the official community. Run once: python -I pdfcraft-debrand.py <tree>
import os, sys
T = sys.argv[1]


def edit(path, pairs):
    p = os.path.join(T, path)
    s = open(p, encoding='utf-8', newline='').read()
    for old, new, n in pairs:
        k = s.count(old)
        assert k == n, (path, old[:70], k)
        s = s.replace(old, new)
    open(p, 'w', encoding='utf-8', newline='').write(s)


# the two brand widgets draw nothing, and the brand files are no longer built in
edit('crates/ui-egui/src/widgets.rs', [
    ('''pub fn artcraft_logo(ui: &mut egui::Ui, height: f32) -> Response {
    let dark = ui.visuals().dark_mode;
    let (uri, bytes): (&str, &'static [u8]) = if dark {
        ("bytes://artcraft-logo-white.svg", include_bytes!("../../../docs/brand/artcraft-logo-white.svg"))
    } else {
        ("bytes://artcraft-logo.svg", include_bytes!("../../../docs/brand/artcraft-logo.svg"))
    };
    ui.add(egui::Image::from_bytes(uri, bytes).max_height(height).alt_text("ArtCraft"))
}''', '''#[allow(dead_code)]
pub fn artcraft_logo(ui: &mut egui::Ui, height: f32) -> Response {
    // PdfCraft RT: the ArtCraft wordmark is not ours to show (docs/brand/LICENSE-brand.txt).
    let _ = height;
    ui.allocate_response(vec2(0.0, 0.0), egui::Sense::hover())
}''', 1),
    ('''pub fn artcraft_mark(ui: &mut egui::Ui, size: f32) -> Response {
    ui.add(
        egui::Image::from_bytes("bytes://artcraft-mark.svg", include_bytes!("../../../docs/brand/artcraft-mark.svg"))
            .fit_to_exact_size(vec2(size, size))
            .alt_text("ArtCraft"),
    )
}''', '''pub fn artcraft_mark(ui: &mut egui::Ui, size: f32) -> Response {
    // PdfCraft RT: the ArtCraft mark is not ours to show (docs/brand/LICENSE-brand.txt).
    let _ = size;
    ui.allocate_response(vec2(0.0, 0.0), egui::Sense::hover())
}''', 1),
])
# About: plain-text credit instead of "Part of <ArtCraft logo>"
edit('crates/ui-egui/src/dialogs.rs', [
    ('''            ui.horizontal(|ui| {
                ui.label(egui::RichText::new(tl!("Part of")).color(t.text_muted));
                widgets::artcraft_logo(ui, 16.0);
            });''', '''            // PdfCraft RT: plain text, no ArtCraft marks (docs/brand/LICENSE-brand.txt).
            ui.label(egui::RichText::new("Based on PdfCraft by the ArtCraft team.").color(t.text_muted));''', 1),
])
# home screen: no "Join the ArtCraft community" card; top bar: no Discord button
edit('crates/ui-egui/src/home.rs', [
    ('            if !app.community_card_closed {\n',
     '            // PdfCraft RT: the official community card is not for this unofficial build.\n'
     '            if false && !app.community_card_closed {\n', 1),
])
edit('crates/ui-egui/src/chrome.rs', [
    ('''                    if widgets::ghost_button_sized(ui, "messages-square", "Discord", tab_h)''',
     '''                    // PdfCraft RT: no official community button in an unofficial build.
                    if false && widgets::ghost_button_sized(ui, "messages-square", "Discord", tab_h)''', 1),
])
# help links: the fork's GitHub page; upstream's app page stays; no ArtCraft Discord / website entries
edit('crates/engine/src/links.rs', [
    ('pub const GITHUB: &str = "https://github.com/storytold/pdfcraft";',
     '// PdfCraft RT: problems with this build go to the fork.\npub const GITHUB: &str = "https://github.com/hamed7ir/craft-rt";', 1),
    ('''    Link { command: "help.discord", label: "Join the ArtCraft Discord", url: DISCORD, icon: "messages-square" },
''', '', 1),
    ('''    Link { command: "help.github", label: "PdfCraft on GitHub", url: GITHUB, icon: "code-xml" },
    Link { command: "help.website", label: "ArtCraft website", url: WEBSITE, icon: "external-link" },
''', '''    Link { command: "help.github", label: "PdfCraft RT on GitHub", url: GITHUB, icon: "code-xml" },
''', 1),
])
edit('crates/ui-egui/src/menus.rs', [
    ('"help.app_page", "help.github", "help.website", "help.discord", SEP,', '"help.app_page", "help.github", SEP,', 1),
])
edit('crates/ui-egui/src/lib.rs', [
    ('    name: "PdfCraft RT",\n', '    name: "PdfCraft RT",\n    developer: "Hamed Ghorbani (unofficial build)",\n', 1),
])
# command registry (menus, command palette): no ArtCraft community entries; the fork's names
edit('crates/engine/src/commands.rs', [
    ('    c("help.discord", "Join the ArtCraft Discord", HELP, None, Nothing, "messages-square"),\n', '', 1),
    ('    c("help.website", "ArtCraft website", HELP, None, Nothing, "external-link"),\n', '', 1),
    ('c("help.github", "PdfCraft on GitHub",', 'c("help.github", "PdfCraft RT on GitHub",', 1),
    ('c("help.about", "About PdfCraft",', 'c("help.about", "About PdfCraft RT",', 1),
])
print('debrand ok')
