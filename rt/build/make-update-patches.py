# Craft RT: craft-update (storytold/craft-libs crates/update) for one repository holding every Craft RT app
# (hamed7ir/craft-rt, a release per app version tagged `<app>-rt-<version>`). Upstream's update check reads the
# repository's newest 30 releases and takes a plain version tag (`v0.22.0`) or, in newer revisions, one prefixed with
# the repository's own name; in a shared repository it would then find nothing, or another app's release. The patch:
#   - a tag counts only with this app's own prefix, `CRAFT_RT_TAG_PREFIX` (build.py sets it per app at build time,
#     read with option_env!, so a build without it keeps upstream's rules): `pdfcraft-rt-0.23.0` for PdfCraft RT;
#   - 100 releases per check instead of 30, so a quiet app's newest release is still among them.
# Two forms of release.rs are handled: newer revisions with `fn tag_version` (8fa4db6, 93dac78, 33be356, b2d2a1e,
# d00725a, a4db799, e2dc681), older ones that call `version::parse` on the tag (6e03f65).
#   python -I make-update-patches.py <cargo git checkouts dir> <out patches dir> <rev7> [<rev7> ...]
# writes <out>\craft-update-<rev7>.patch (paths from the checkout's root, as build.py's GIT_PATCHES apply them).
import difflib, glob, os, sys

checkouts, out, revs = sys.argv[1], sys.argv[2], sys.argv[3:]
FILES = ['crates/update/src/release.rs', 'crates/update/src/lib.rs', 'crates/update/src/source.rs']
NEW_TAG = (
    'fn tag_version(tag: &str, repo: &str) -> Option<version::Version> {\n'
    '    // Craft RT: one repository for every app (hamed7ir/craft-rt): only this app\'s own tags,\n'
    '    // `<app>-rt-<version>` (CRAFT_RT_TAG_PREFIX, set at build time), never another app\'s.\n'
    '    if let Some(prefix) = option_env!("CRAFT_RT_TAG_PREFIX") {\n'
    '        return tag.strip_prefix(prefix).and_then(|s| s.strip_prefix(\'-\')).and_then(version::parse);\n'
    '    }\n')
HELPER = (
    '\n/// Craft RT: one repository for every app (hamed7ir/craft-rt): only this app\'s own tags, `<app>-rt-<version>`\n'
    '/// (CRAFT_RT_TAG_PREFIX, set at build time), never another app\'s; a plain version tag without it, as upstream.\n'
    'fn craft_rt_tag_version(tag: &str) -> Option<Version> {\n'
    '    match option_env!("CRAFT_RT_TAG_PREFIX") {\n'
    '        Some(prefix) => tag.strip_prefix(prefix).and_then(|s| s.strip_prefix(\'-\')).and_then(version::parse),\n'
    '        None => version::parse(tag),\n'
    '    }\n'
    '}\n')


def change(path, text):
    if path.endswith('release.rs'):
        if 'fn tag_version(tag: &str, repo: &str) -> Option<version::Version> {\n' in text:
            assert text.count('fn tag_version(tag: &str, repo: &str) -> Option<version::Version> {\n') == 1
            text = text.replace('fn tag_version(tag: &str, repo: &str) -> Option<version::Version> {\n', NEW_TAG)
        else:
            anchor = 'use crate::version::{self, Version};\n'
            assert text.count(anchor) == 1, 'no version import'
            n = text.count('version: version::parse(&tag),') + text.count('version: version::parse(tag),')
            assert n >= 1, 'no tag parse'
            text = text.replace(anchor, anchor + HELPER)
            text = text.replace('version: version::parse(&tag),', 'version: craft_rt_tag_version(&tag),')
            text = text.replace('version: version::parse(tag),', 'version: craft_rt_tag_version(tag),')
    else:
        assert 'releases?per_page=30' in text, (path, 'no per_page=30')
        text = text.replace('releases?per_page=30', 'releases?per_page=100')
    return text


for rev in revs:
    co = glob.glob(os.path.join(checkouts, 'craft-libs-*', rev))
    assert len(co) == 1, (rev, co)
    parts = []
    for f in FILES:
        old = open(os.path.join(co[0], f), encoding='utf-8', newline='').read()
        assert '\r\n' not in old, f
        new = change(f, old)
        if new == old:
            continue
        diff = difflib.unified_diff(old.splitlines(keepends=True), new.splitlines(keepends=True), 'a/' + f, 'b/' + f, n=3)
        parts.append('diff --git a/%s b/%s\n' % (f, f) + ''.join(diff))
    dst = os.path.join(out, 'craft-update-%s.patch' % rev)
    open(dst, 'w', encoding='utf-8', newline='\n').write(''.join(parts))
    print('%s: %d files -> %s' % (rev, len(parts), dst))
