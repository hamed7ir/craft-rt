# Craft RT build driver (from MDM RT's build.py): builds storytold's PdfCraft / PhotoCraft with cargo for Windows
# ARM32 (Thumb-2, ARMNT; Windows RT 8.1 and Windows 10 ARM32) and x86 (a test build that draws like ARM32: OpenGL
# ES through ANGLE, no wgpu), with llvm-rt 2.4's rustc (F:\cr\rustc-rt24, rustc 1.100.0-nightly + its std for
# thumbv7a-pc-windows-msvc), rt2.4's clang-cl / lld-link, MSVC 14.44 + SDK 10.0.26100 headers (10.0.19041 ARM32 libs).
#
#   python -I rt\build\build.py <pdfcraft|photocraft> <arm32|x86> [--variant thin|dev] [--jobs N (8)]
#          [--no-incremental] [--fresh] [--packages app,cli] [--no-check] [--pgo gen|use=<profdata>]
#          [--version 0.22.0.1] [--cargo-args ...]
#
#   thin = the release: ThinLTO, opt-level 3 (upstream's release profile, 16 codegen units instead of 1)
#   dev  = no LTO, for quick compile checks
# Nothing is written into the source tree except Cargo.lock during the build ([patch] entries turn some registry
# packages into path packages there): saved before, put back after. Outputs: <out>\<app>\<arch>-<variant>\.
import argparse, glob, hashlib, os, re, shutil, subprocess, sys, tarfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.normpath(os.path.join(HERE, '..'))              # rt\ (scripts, patches, tools)
ROOT = os.environ.get('CRAFTRT_ROOT', r'F:\craft-rt')

RT = os.environ.get('RT_TOOLCHAIN', r'F:\cr\rt24-cr')
RUST = os.environ.get('RT_RUST', r'F:\cr\rustc-rt24')
CARGO = os.environ.get('RT_CARGO', r'F:\rt22\rustc\build-rt24\x86_64-pc-windows-msvc\stage1-tools-bin\cargo.exe')
CARGO_HOME = os.environ.get('CARGO_HOME', os.path.join(ROOT, 'cargo-home'))
VC = os.environ.get('RT_VCTOOLS', r'D:\Program Files\vs22buildtools\VC\Tools\MSVC\14.44.35207')
SDK = os.environ.get('RT_WINSDK', r'D:\Windows Kits\10')
SDKINC = '10.0.26100.0'
SDKLIB = {'arm32': '10.0.19041.0', 'x86': '10.0.26100.0'}
OUT = os.path.join(ROOT, 'out')
TARGET_DIR = os.path.join(ROOT, 'target')
PATCHED = os.path.join(ROOT, 'build', 'patched')
TRASH = os.path.join(ROOT, 'trash')
DEVICE_DLLS = os.environ.get('CRAFTRT_DEVICE_DLLS', r'F:\7zip-rt\device-dlls\rt81')
NASM = os.environ.get('RT_NASM', r'F:\kodi-rt\tools\nasm')        # x86 only: aws-lc's x86 assembly

TRIPLE = {'arm32': 'thumbv7a-pc-windows-msvc', 'x86': 'i686-pc-windows-msvc'}
LIBARCH = {'arm32': 'arm', 'x86': 'x86'}
HOST = 'x86_64-pc-windows-msvc'

# per app: source, shipped programs (package, exe), egui fork rev (cargo checkout name), translations rev,
# features of upstream's release build, env of upstream's release build
APPS = {
    'pdfcraft': dict(repo=os.path.join(ROOT, 'src', 'pdfcraft'),
                     packages={'app': ('pdfcraft', 'pdfcraft'), 'cli': ('pdfcraft-cli', 'pdfcraft-cli')},
                     egui='725a39f', i18n='866aff71', features=[],
                     env={'PDFCRAFT_REQUIRE_WINRES': '1'}),
    'photocraft': dict(repo=os.path.join(ROOT, 'src', 'photocraft'),
                       packages={'app': ('photocraft', 'photocraft'), 'cli': ('photocraft-cli', 'photocraft-cli')},
                       egui='6d518fc', i18n='e02939ef', features=['heif'], env={}),
    # stage 2 (2026-11-30): the other Craft apps. GridCraft v0.20.0: no craft-i18n (its own catalogs), upstream's
    # Windows release = cargo build --release -p gridcraft -p gridcraft-cli with GRIDCRAFT_REQUIRE_WINRES=1
    'gridcraft': dict(repo=os.path.join(ROOT, 'src', 'gridcraft'),
                      packages={'app': ('gridcraft', 'gridcraft'), 'cli': ('gridcraft-cli', 'gridcraft-cli')},
                      egui='b977090', i18n='', features=[], env={'GRIDCRAFT_REQUIRE_WINRES': '1'}),
    # WordCraft v0.19.1: craft-i18n e56d2624; upstream's Windows release = cargo build --release -p wordcraft
    # -p wordcraft-cli with WORDCRAFT_REQUIRE_WINRES=1
    'wordcraft': dict(repo=os.path.join(ROOT, 'src', 'wordcraft'),
                      packages={'app': ('wordcraft', 'wordcraft'), 'cli': ('wordcraft-cli', 'wordcraft-cli')},
                      egui='6d518fc', i18n='e56d2624', features=[], env={'WORDCRAFT_REQUIRE_WINRES': '1'}),
    # DeckCraft v0.20.0: no craft-i18n; upstream's Windows release sets DECKCRAFT_REQUIRE_WINRES=1
    'deckcraft': dict(repo=os.path.join(ROOT, 'src', 'deckcraft'),
                      packages={'app': ('deckcraft', 'deckcraft'), 'cli': ('deckcraft-cli', 'deckcraft-cli')},
                      egui='b977090', i18n='', features=[], env={'DECKCRAFT_REQUIRE_WINRES': '1'}),
    # VectorCraft v0.24.1: no craft-i18n; its default `wgpu` feature off (upstream builds without it: every GPU module
    # is cfg(feature = "wgpu")), accessibility kept; eframe's glow comes from the arm/craft_rt_angle dependency
    'vectorcraft': dict(repo=os.path.join(ROOT, 'src', 'vectorcraft'),
                        packages={'app': ('vectorcraft', 'vectorcraft'), 'cli': ('vectorcraft-cli', 'vectorcraft-cli')},
                        egui='6d518fc', i18n='', features=['accessibility'], no_default_features=True,
                        env={'VECTORCRAFT_REQUIRE_WINRES': '1'}),
    # SoundCraft v0.21.0: no craft-i18n (its translations are compiled in: crates/ui-egui/locales); ASIO stays off
    # (upstream's non-default feature)
    'soundcraft': dict(repo=os.path.join(ROOT, 'src', 'soundcraft'),
                       packages={'app': ('soundcraft', 'soundcraft'), 'cli': ('soundcraft-cli', 'soundcraft-cli')},
                       egui='b977090', i18n='', features=[], env={'SOUNDCRAFT_REQUIRE_WINRES': '1'}),
    # DesignCraft v0.22.0: no craft-i18n; craft-libs 33be356 (its craft-window has no desktop pointer: no git patch)
    'designcraft': dict(repo=os.path.join(ROOT, 'src', 'designcraft'),
                        packages={'app': ('designcraft', 'designcraft'), 'cli': ('designcraft-cli', 'designcraft-cli')},
                        egui='6d518fc', i18n='', features=[], env={'DESIGNCRAFT_REQUIRE_WINRES': '1'}),
    # CADCraft v0.21.0: no craft-i18n; craft-libs 8fa4db6 (the craft-window git patch applies); keeps wgpu built (the
    # canvas's GPU path; no backend on ARM32 through the wgpu patches) and draws with glow: the canvas's CPU path
    'cadcraft': dict(repo=os.path.join(ROOT, 'src', 'cadcraft'),
                     packages={'app': ('cadcraft', 'cadcraft'), 'cli': ('cadcraft-cli', 'cadcraft-cli')},
                     egui='b977090', i18n='', features=[], env={'CADCRAFT_REQUIRE_WINRES': '1'}),
    # LightCraft v0.22.0: no craft-i18n, no craft-fonts (CRAFT_FONTS_DIR unset: Inter + egui's fonts, as upstream
    # without it); craft-libs b2d2a1e (its craft-window has no desktop pointer); ureq 3.4.2 (patched like 3.5.0);
    # keeps wgpu built (no backend on ARM32) and draws with glow, GPU compute off: the CPU pipeline
    'lightcraft': dict(repo=os.path.join(ROOT, 'src', 'lightcraft'),
                       packages={'app': ('lightcraft', 'lightcraft'), 'cli': ('lightcraft-cli', 'lightcraft-cli')},
                       egui='6d518fc', i18n='', features=[], env={'LIGHTCRAFT_REQUIRE_WINRES': '1'}),
    # FigCraft v0.19.0: no craft-i18n; egui 6121fec (both egui patches apply); craft-libs d00725a (craft-window git
    # patch); keeps wgpu built (its graphics plan; no backend on ARM32) and draws with glow; plugins on wasmi
    'figcraft': dict(repo=os.path.join(ROOT, 'src', 'figcraft'),
                     packages={'app': ('figcraft', 'figcraft'), 'cli': ('figcraft-cli', 'figcraft-cli')},
                     egui='6121fec', i18n='', features=[], env={'FIGCRAFT_REQUIRE_WINRES': '1'}),
    # FilmCraft v0.21.0: no craft-i18n; egui f502528 (both egui patches apply); craft-libs a4db799 (craft-window git
    # patch); keeps wgpu built (no backend on ARM32) and draws with glow: the CPU compositor; whisper / neural-voices off
    'filmcraft': dict(repo=os.path.join(ROOT, 'src', 'filmcraft'),
                      packages={'app': ('filmcraft', 'filmcraft'), 'cli': ('filmcraft-cli', 'filmcraft-cli')},
                      egui='f502528', i18n='', features=[], env={'FILMCRAFT_REQUIRE_WINRES': '1'}),
    # EffectCraft v0.26.0: no craft-i18n; egui b977090; craft-libs 8fa4db6 (craft-window git patch) + 33be356; keeps
    # wgpu built (no backend on ARM32) and draws with glow: the CPU renderer; SAM 2 (candle) out on ARM32
    'effectcraft': dict(repo=os.path.join(ROOT, 'src', 'effectcraft'),
                        packages={'app': ('effectcraft', 'effectcraft'), 'cli': ('effectcraft-cli', 'effectcraft-cli')},
                        egui='b977090', i18n='', features=[], env={'EFFECTCRAFT_REQUIRE_WINRES': '1'}),
    # the NEON self-test (rt\neon-check): the ported crates' NEON paths against scalar ones, run on the tablets
    'neoncheck': dict(repo=os.path.join(PROJECT, 'neon-check'), packages={'app': ('neon-check', 'neon-check')},
                      egui=None, i18n='', features=[], env={}),
}

# (package, version, kind, file): 'script' = <script> <src> <dst>; 'patch' = a diff in ..\patches
REGISTRY_PATCHES = {
    'arm32': [
        ('windows-sys', '0.52.0', 'script', 'patch-windows-arm32.py'),
        ('windows-sys', '0.59.0', 'script', 'patch-windows-arm32.py'),
        ('windows-sys', '0.61.2', 'script', 'patch-windows-arm32.py'),
        ('windows', '0.62.2', 'script', 'patch-windows-arm32.py'),
        ('windows', '0.54.0', 'script', 'patch-windows-arm32.py'),       # stage 2: cpal 0.16's WASAPI (DeckCraft)
        ('aws-lc-sys', '0.46.0', 'patch', r'crates\aws-lc-sys-0.46.0.patch'),
        ('glutin', '0.32.3', 'patch', r'crates\glutin-0.32.3.patch'),
        ('accesskit_windows', '0.35.1', 'patch', r'crates\accesskit_windows-0.35.1.patch'),
        ('accesskit_windows', '0.35.2', 'patch', r'crates\accesskit_windows-0.35.2.patch'),     # stage 2 (SoundCraft)
        # craft-update's ureq asks for rustls' ring provider; ring has no ARM32 Windows assembly (its Rust side
        # calls the asm on target_arch arm and the link fails): aws-lc-rs instead, as the rest of the apps
        ('ureq', '3.5.0', 'patch', r'crates\ureq-3.5.0.patch'),
        ('ureq', '3.4.2', 'patch', r'crates\ureq-3.4.2.patch'),       # stage 2 (LightCraft; the 3.5.0 patch as is)
        # PhotoCraft keeps wgpu (its GPU canvas code), built with no backend: no D3D12/Vulkan on RT, ANGLE's GLES
        # there is 2.0 (wgpu's GL backend needs 3.0); see make-wgpu-patches.py. PdfCraft has no wgpu on ARM32.
        ('wgpu-hal', '30.0.1', 'patch', r'crates\wgpu-hal-30.0.1.patch'),
        ('wgpu-core', '30.0.1', 'patch', r'crates\wgpu-core-30.0.1.patch'),
        ('wgpu', '30.0.1', 'patch', r'crates\wgpu-30.0.1.patch'),
        # PhotoCraft (photocraft-raster): sysinfo's reads of other processes' PEB need ntapi (no ARM32 build)
        ('sysinfo', '0.40.1', 'patch', r'crates\sysinfo-0.40.1.patch'),
        ('sysinfo', '0.37.2', 'patch', r'crates\sysinfo-0.37.2.patch'),     # stage 2 (EffectCraft; the same change)
        ('windows', '0.61.3', 'script', 'patch-windows-arm32.py'),          # stage 2: sysinfo 0.37's (EffectCraft)
        # NEON: aarch64-only NEON code on 32-bit Arm through rt\crates\neon-a32 (make-neon-patches.py)
        ('bytemuck', '1.25.2', 'patch', r'crates\bytemuck-1.25.2.patch'),
        ('memchr', '2.8.3', 'patch', r'crates\memchr-2.8.3.patch'),
        ('simd-adler32', '0.3.10', 'patch', r'crates\simd-adler32-0.3.10.patch'),
        ('zlib-rs', '0.6.8', 'patch', r'crates\zlib-rs-0.6.8.patch'),
        ('zune-jpeg', '0.5.15', 'patch', r'crates\zune-jpeg-0.5.15.patch'),
        ('zune-core', '0.5.3', 'patch', r'crates\zune-core-0.5.3.patch'),
        ('tiny-skia', '0.11.4', 'patch', r'crates\tiny-skia-0.11.4.patch'),
        ('tiny-skia', '0.12.0', 'patch', r'crates\tiny-skia-0.12.0.patch'),    # stage 2 (resvg 0.48)
        ('moxcms', '0.8.1', 'patch', r'crates\moxcms-0.8.1.patch'),
        ('fearless_simd', '0.4.1', 'patch', r'crates\fearless_simd-0.4.1.patch'),
        ('pic-scale', '0.7.12', 'patch', r'crates\pic-scale-0.7.12.patch'),
    ],
    'x86': [
        ('wgpu-hal', '30.0.1', 'patch', r'crates\wgpu-hal-30.0.1.patch'),
        ('wgpu-core', '30.0.1', 'patch', r'crates\wgpu-core-30.0.1.patch'),
        ('wgpu', '30.0.1', 'patch', r'crates\wgpu-30.0.1.patch'),
        ('glutin', '0.32.3', 'patch', r'crates\glutin-0.32.3.patch'),
        ('accesskit_windows', '0.35.1', 'patch', r'crates\accesskit_windows-0.35.1.patch'),
        ('accesskit_windows', '0.35.2', 'patch', r'crates\accesskit_windows-0.35.2.patch'),
        ('ureq', '3.5.0', 'patch', r'crates\ureq-3.5.0.patch'),
        ('ureq', '3.4.2', 'patch', r'crates\ureq-3.4.2.patch'),
    ],
}
EGUI_CRATES = ['ecolor', 'emath', 'epaint', 'epaint_default_fonts', 'egui', 'egui-winit', 'egui_glow', 'egui-wgpu',
               'egui_extras', 'egui_kittest', 'eframe']
# git dependencies patched like the egui fork: a patched copy of the checkout (hard links, real copies of the patched
# files) and [patch."<repo url>"] entries for the patched crates, only when the app locks that crate at that rev.
# (repo url, checkout name glob, rev = checkout dir, crate, its dir in the checkout, patch in ..\patches)
GIT_PATCHES = {
    'arm32': [
        # craft-libs 8fa4db6 (GridCraft): craft-window's desktop_pointer asks winsafe for GetDpiForWindow (Windows 10
        # 1607+), a load-time import Windows RT 8.1 lacks: no desktop pointer on 32-bit Arm, as on Linux
        ('https://github.com/storytold/craft-libs', 'craft-libs-*', '8fa4db6', 'craft-window', 'crates/window',
         r'crates\craft-window-arm32.patch'),
        # craft-libs d00725a (FigCraft), a4db799 (FilmCraft): the same desktop_pointer; the same patch applies
        ('https://github.com/storytold/craft-libs', 'craft-libs-*', 'd00725a', 'craft-window', 'crates/window',
         r'crates\craft-window-arm32.patch'),
        ('https://github.com/storytold/craft-libs', 'craft-libs-*', 'a4db799', 'craft-window', 'crates/window',
         r'crates\craft-window-arm32.patch'),
    ],
    'x86': [],
}
# craft-update for one repository holding every app (hamed7ir/craft-rt; make-update-patches.py writes these): each
# app takes only its own `<app>-rt-<version>` tags (CRAFT_RT_TAG_PREFIX, set per app in main) and reads 100 releases.
# Both arches: the x86 test build checks the same way. A new upstream revision needs its patch generated first.
UPDATE_PATCH_REVS = ['8fa4db6', '93dac78', '6e03f65', '33be356', 'b2d2a1e', 'd00725a', 'a4db799', 'e2dc681']   # e2dc681: PdfCraft
for _arch in GIT_PATCHES:
    GIT_PATCHES[_arch] += [('https://github.com/storytold/craft-libs', 'craft-libs-*', _rev, 'craft-update', 'crates/update',
                            r'crates\craft-update-%s.patch' % _rev) for _rev in UPDATE_PATCH_REVS]


def log(msg):
    print(time.strftime('%H:%M:%S ') + msg, flush=True)


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def below_normal():
    if os.name == 'nt':
        import ctypes
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)


def to_trash(path):
    os.makedirs(TRASH, exist_ok=True)
    dst = os.path.join(TRASH, time.strftime('%Y%m%d-%H%M%S-') + os.path.basename(path.rstrip('\\/')))
    shutil.move(path, dst)
    log('moved to trash: %s -> %s' % (path, dst))


def link_tree(src, dst, real=()):
    """Copy src to dst as hard links (a real copy for every path in `real`, which will be edited)."""
    real = {os.path.normcase(os.path.normpath(r)) for r in real}
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d != '.git']
        rel = os.path.relpath(root, src)
        os.makedirs(os.path.join(dst, rel), exist_ok=True)
        for f in files:
            a, b = os.path.join(root, f), os.path.join(dst, rel, f)
            if os.path.normcase(os.path.normpath(os.path.join(rel, f))) in real:
                shutil.copy2(a, b)
                continue
            try:
                os.link(a, b)
            except OSError:
                shutil.copy2(a, b)


def lock_versions(repo):
    text = open(os.path.join(repo, 'Cargo.lock'), encoding='utf-8').read()
    pk = re.findall(r'\[\[package\]\]\nname = "([^"]+)"\nversion = "([^"]+)"\n(?:source = "([^"]+)")?', text)
    return {(n, v) for n, v, s in pk if s.startswith('registry+')}


def lock_git(repo):
    """(name, repo url, short rev) of every git package in the app's Cargo.lock."""
    text = open(os.path.join(repo, 'Cargo.lock'), encoding='utf-8').read()
    pk = re.findall(r'\[\[package\]\]\nname = "([^"]+)"\nversion = "[^"]+"\nsource = "git\+([^"?#]+)[^"#]*#([0-9a-f]+)"', text)
    return {(n, u, s[:7]) for n, u, s in pk}


def lock_users_at(repo, url, rev, names):
    """'<crate> -> <dependency>' for every package of url@rev in the lock that depends on one of `names`."""
    import tomllib
    lock = tomllib.load(open(os.path.join(repo, 'Cargo.lock'), 'rb'))
    users = []
    for p in lock.get('package', []):
        src = p.get('source', '')
        if not (src.startswith('git+' + url) and src.split('#')[-1].startswith(rev)):
            continue
        users += ['%s -> %s' % (p['name'], d) for d in p.get('dependencies', []) if d.split(' ')[0] in names]
    return users


def registry_source(name, version):
    for d in glob.glob(os.path.join(CARGO_HOME, 'registry', 'src', '*', '%s-%s' % (name, version))):
        if os.path.isfile(os.path.join(d, 'Cargo.toml')):
            return d
    crates = glob.glob(os.path.join(CARGO_HOME, 'registry', 'cache', '*', '%s-%s.crate' % (name, version)))
    if not crates:
        return None             # not fetched: no crate of the build's targets uses it (cargo fetch --target ...)
    dst = os.path.join(PATCHED, '_src')
    os.makedirs(dst, exist_ok=True)
    with tarfile.open(crates[0], 'r:gz') as t:
        t.extractall(dst, filter='data')
    return os.path.join(dst, '%s-%s' % (name, version))


def patch_files(patch):
    return re.findall(r'^\+\+\+ b/(\S+)', open(patch, encoding='utf-8').read(), re.M)


def apply_patch(patch, cwd):
    subprocess.run(['git', '-c', 'core.autocrlf=false', 'apply', '-p1', '--whitespace=nowarn', patch], cwd=cwd,
                   check=True)


def make_patched(key, src, dst, how, files):
    stamp = hashlib.sha256((key + '\n' + '\n'.join(sha256_file(f) for f in files)).encode()).hexdigest()
    sf = os.path.join(dst, '.craftrt-stamp')
    if os.path.isfile(sf) and open(sf).read().strip() == stamp:
        return
    if os.path.exists(dst):
        to_trash(dst)
    how(src, dst)
    open(sf, 'w').write(stamp + '\n')
    log('patched copy made: ' + dst)


# crates our own patches bring into the graph, so their patches apply even when upstream's Cargo.lock lacks them:
# the ureq patch swaps rustls' ring provider for aws-lc-rs, and an unpatched aws-lc-sys then names its thread-exit TLS
# callback the x86 way (DeckCraft 12-01: undefined __tls_used / _aws_lc_0_46_0_p_thread_callback_boringssl)
IMPLIED_PATCHES = {('ureq', '3.5.0'): [('aws-lc-sys', '0.46.0')], ('ureq', '3.4.2'): [('aws-lc-sys', '0.46.0')]}


def prepare_patches(app, arch):
    regs = lock_versions(app['repo'])
    for key, extra in IMPLIED_PATCHES.items():
        if key in regs:
            regs |= set(extra)
    lines = []
    for name, version, kind, f in REGISTRY_PATCHES[arch]:
        if (name, version) not in regs:
            log('note: Cargo.lock has no %s %s: patch skipped' % (name, version))
            continue
        src = registry_source(name, version)
        if src is None:
            # GridCraft 11-30: tiny-skia 0.11.4 is locked for another platform's crate only. Should a target crate
            # need it after all, the offline build stops on the missing crate, so nothing is skipped silently.
            log('note: %s %s is locked but not in the cargo cache (no target crate uses it): patch skipped' % (name, version))
            continue
        dst = os.path.join(PATCHED, '%s-%s' % (name, version))
        if kind == 'script':
            script = os.path.join(HERE, f)
            make_patched(f, src, dst, lambda s, d, script=script: subprocess.run(
                [sys.executable, '-I', script, s, d], check=True), [script])
        else:
            patch = os.path.join(PROJECT, 'patches', f)
            def how(s, d, patch=patch):
                link_tree(s, d, real=patch_files(patch))
                apply_patch(patch, d)
            make_patched(f, src, dst, how, [patch])
        lines.append('%s-%s = { package = "%s", path = "%s" }' % (name, version.replace('.', '_'), name,
                                                                  dst.replace('\\', '/')))
    rev = app['egui']
    if not rev:                                    # no egui (the NEON self-test)
        return lines
    co = glob.glob(os.path.join(CARGO_HOME, 'git', 'checkouts', 'egui-*', rev))
    if len(co) != 1:
        sys.exit('egui checkout %s not found (or not one) in %s' % (rev, CARGO_HOME))
    pdir = os.path.join(PROJECT, 'patches', 'egui')
    patches = sorted(glob.glob(os.path.join(pdir, '*.patch')))
    dst = os.path.join(PATCHED, 'egui-%s' % rev)
    def how(s, d):
        link_tree(s, d, real=[f for p in patches for f in patch_files(p)])
        for p in patches:
            apply_patch(p, d)
    make_patched('egui' + rev, co[0], dst, how, patches)
    for c in EGUI_CRATES:
        if os.path.isdir(os.path.join(dst, 'crates', c)):
            lines.append('%s = { path = "%s" }' % (c, os.path.join(dst, 'crates', c).replace('\\', '/')))
    return lines + git_patch_lines(app, arch)


def git_patch_lines(app, arch):
    """[patch."<repo url>"] tables (after the crates-io entries) for the GIT_PATCHES the app's lock calls for."""
    locked = lock_git(app['repo'])
    groups = {}
    for url, pattern, rev, crate, crate_dir, f in GIT_PATCHES.get(arch, []):
        if (crate, url, rev) in locked:
            groups.setdefault((url, pattern, rev), []).append((crate, crate_dir, os.path.join(PROJECT, 'patches', f)))
    lines = []
    for (url, pattern, rev), items in groups.items():
        co = glob.glob(os.path.join(CARGO_HOME, 'git', 'checkouts', pattern, rev))
        if len(co) != 1:
            sys.exit('git checkout %s %s not found (or not one) in %s' % (pattern, rev, CARGO_HOME))
        patches = sorted({p for _, _, p in items})
        dst = os.path.join(PATCHED, '%s-%s' % (pattern.rstrip('-*'), rev))

        def how(s, d, patches=patches):
            link_tree(s, d, real=[x for p in patches for x in patch_files(p)])
            for p in patches:
                apply_patch(p, d)
        make_patched(pattern + rev, co[0], dst, how, patches)
        # every crate the app locks from this checkout comes from the patched copy, not only the patched ones: their
        # workspace path dependencies (craft-window -> craft-host...) resolve inside the copy, and a crate taken from
        # git next to its copy is a second crate with other types (GridCraft 12-01: craft_host::target::Backend)
        dirs = {}
        for toml in glob.glob(os.path.join(dst, '**', 'Cargo.toml'), recursive=True):
            m = re.search(r'^\[package\][^\[]*?^name\s*=\s*"([^"]+)"', open(toml, encoding='utf-8').read(), re.M | re.S)
            if m:
                dirs.setdefault(m.group(1), os.path.dirname(toml))
        names = sorted(n for n, u, r in locked if u == url and r == rev)
        # cargo's [patch."<url>"] goes by crate name for EVERY revision of the repository: a crate the app also locks
        # at another revision would be replaced there too (PdfCraft 12-02: craft-cms at e2dc681, and renamed
        # craft-cms-v2 at 8503f24, which then lacked its srgb_v2). Such a crate stays on git, unchanged, when no crate
        # of this revision depends on it (then no copy of it inside the patched checkout is reached either).
        clash = [n for n in names if any(u == url and r != rev and m == n for m, u, r in locked)]
        if clash:
            users = lock_users_at(app['repo'], url, rev, clash)
            if users:
                sys.exit('%s %s: %s also locked at another revision, and used by %s: cannot patch this revision'
                         % (url, rev, ', '.join(clash), ', '.join(users)))
            names = [n for n in names if n not in clash]
            log('%s %s: %s stays on git (locked at another revision too; nothing of this one uses it)'
                % (url, rev, ', '.join(clash)))
        missing = [n for n in names if n not in dirs]
        if missing:
            sys.exit('%s %s: no crate dir for %s in %s' % (url, rev, ', '.join(missing), dst))
        lines += ['', '[patch."%s"]' % url]
        lines += ['%s = { path = "%s" }' % (n, dirs[n].replace('\\', '/')) for n in names]
        log('%s %s: %d crates from the patched copy (%s)' % (url, rev, len(names), ', '.join(c for c, _, _ in items)))
    return lines


def toml_list(items):
    return '[' + ', '.join('"%s"' % i.replace('\\', '/') for i in items) + ']'


def pgo_wrapper(env):
    """build\\pgo-rustc-wrapper.exe (host), rebuilt when its source is newer: the counting builds' RUSTC_WRAPPER."""
    src = os.path.join(HERE, 'pgo-rustc-wrapper.rs')
    exe = os.path.join(ROOT, 'build', 'pgo-rustc-wrapper.exe')
    if not os.path.isfile(exe) or os.path.getmtime(exe) < os.path.getmtime(src):
        host_linker = os.path.join(VC, 'bin', 'Hostx64', 'x64', 'link.exe')
        subprocess.run([os.path.join(RUST, 'bin', 'rustc.exe'), '-O', '--edition', '2021', '-C', 'linker=' + host_linker,
                        src, '-o', exe], env=env, check=True)
        log('built ' + exe)
    return exe


def write_config(arch, path, patch_lines, pgo_flags, repo):
    t = TRIPLE[arch]
    rt = RT.replace('\\', '/')
    libs = [os.path.join(VC, 'lib', LIBARCH[arch]),
            os.path.join(SDK, 'Lib', SDKLIB[arch], 'um', LIBARCH[arch]),
            os.path.join(SDK, 'Lib', SDKLIB[arch], 'ucrt', LIBARCH[arch])]
    flags = list(pgo_flags) + ['-C', 'target-feature=+crt-static', '--cfg', 'craft_rt',
                               '--remap-path-prefix=%s=cargo' % CARGO_HOME, '--remap-path-prefix=%s=src' % repo]
    for l in libs:
        flags += ['-C', 'link-arg=/LIBPATH:' + l]
    if arch == 'arm32':
        # windows-sys raw-dylib imports (no ARM32 import libraries in windows-targets); Cortex-A9 scheduling
        # (Tegra 3; Tegra 4's A15 runs it too); console programs at subsystem 6.02 (GUI apps: build.rs patch)
        flags += ['--cfg', 'windows_raw_dylib', '-C', 'target-cpu=cortex-a9',
                  '-C', 'link-arg=/SUBSYSTEM:CONSOLE,6.02']
        linker = rt + '/bin/lld-link.exe'
    else:
        flags += ['--cfg', 'craft_rt_angle']       # x86 test build: draw like ARM32 (no wgpu, EGL/ANGLE only)
        linker = os.path.join(VC, 'bin', 'Hostx64', 'x86', 'link.exe')
    host_linker = os.path.join(VC, 'bin', 'Hostx64', 'x64', 'link.exe')
    env_t = t.replace('-', '_')
    cfg = ['# generated by rt/build/build.py; do not edit', '',
           '[target.%s]' % t, 'linker = "%s"' % linker.replace('\\', '/'), 'rustflags = ' + toml_list(flags), '',
           '[target.%s]' % HOST, 'linker = "%s"' % host_linker.replace('\\', '/'), '',
           '[env]']
    # the target's C code, and the host's too: build scripts' own dependencies need it (winprint's build-only
    # reqwest/sigstore graph compiles aws-lc for the host; cc-rs can't find MSVC's cl.exe on this server)
    for e in (env_t, HOST.replace('-', '_')):
        cfg += ['CC_%s = "%s/bin/clang-cl.exe"' % (e, rt), 'CXX_%s = "%s/bin/clang-cl.exe"' % (e, rt),
                'AR_%s = "%s/bin/llvm-lib.exe"' % (e, rt)]
    if arch == 'arm32':
        # aws-lc has no ARM32 Windows assembly and its target.h doesn't turn it off there: portable C. aws-lc-sys
        # copies the first of AWS_LC_SYS_CFLAGS_<target>, AWS_LC_SYS_CFLAGS (upstream's .cargo/config.toml sets
        # it), CFLAGS_<target> over CFLAGS_<target>, so the crate+target name is the one that holds (keeps
        # upstream's flag too).
        cfg += ['CFLAGS_%s = "-DOPENSSL_NO_ASM"' % env_t,
                'AWS_LC_SYS_CFLAGS_%s = "-DBORINGSSL_NO_STATIC_INITIALIZER -DOPENSSL_NO_ASM"' % env_t]
    cfg += ['', '[profile.rt-thin]', 'inherits = "release"', 'lto = "thin"', 'codegen-units = 16', '',
            '[profile.rt-dev]', 'inherits = "release"', 'lto = false', 'codegen-units = 16', '']
    if patch_lines:
        cfg += ['[patch.crates-io]'] + patch_lines + ['']
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(cfg))


def build_env(app, arch):
    env = dict(os.environ)
    vci = os.path.join(VC, 'include')
    sdki = os.path.join(SDK, 'Include', SDKINC)
    env['INCLUDE'] = ';'.join([vci] + [os.path.join(sdki, d) for d in ('ucrt', 'um', 'shared', 'winrt', 'cppwinrt')])
    env['LIB'] = ';'.join([os.path.join(VC, 'lib', 'x64'), os.path.join(SDK, 'Lib', SDKINC, 'um', 'x64'),
                           os.path.join(SDK, 'Lib', SDKINC, 'ucrt', 'x64')])
    env.update(CARGO_HOME=CARGO_HOME, RUSTC=os.path.join(RUST, 'bin', 'rustc.exe'),
               RUSTDOC=os.path.join(RUST, 'bin', 'rustdoc.exe'), CARGO_TARGET_DIR=TARGET_DIR)
    if app['i18n']:                                # apps that embed storytold/craft-i18n (PdfCraft, PhotoCraft)
        env.update(CRAFT_I18N_DIR=os.path.join(ROOT, 'i18n', app['i18n']), CRAFT_I18N_REQUIRED='1')
    env.update(app['env'])
    if arch == 'x86':
        env['PATH'] = NASM + os.pathsep + env.get('PATH', '')
    for k in ('RUSTFLAGS', 'CARGO_ENCODED_RUSTFLAGS', 'CARGO_BUILD_RUSTFLAGS'):
        env.pop(k, None)
    return env


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('app', choices=sorted(APPS))
    ap.add_argument('arch', choices=sorted(TRIPLE))
    ap.add_argument('--variant', default='thin', choices=('thin', 'dev'))
    ap.add_argument('--packages', default='app,cli')
    ap.add_argument('--jobs', type=int, default=8)
    ap.add_argument('--no-incremental', action='store_true')
    ap.add_argument('--fresh', action='store_true')
    ap.add_argument('--no-check', action='store_true')
    ap.add_argument('--pgo', default='none')
    ap.add_argument('--version', help='a fix release of the same upstream version: CRAFT_RT_VERSION')
    ap.add_argument('--crates', help='build only these dependencies (name@version,...) to check patches; no exes')
    ap.add_argument('--cargo-args', nargs=argparse.REMAINDER, default=[])
    a = ap.parse_args()
    below_normal()
    # one build at a time: a second one would read Cargo.lock while the first has it rewritten by [patch]
    os.makedirs(OUT, exist_ok=True)
    guard = open(os.path.join(OUT, 'build.lock'), 'w')
    try:
        import msvcrt
        msvcrt.locking(guard.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError:
        sys.exit('another build.py is running (out\\build.lock): wait for it to end')
    app, arch, t = APPS[a.app], a.arch, TRIPLE[a.arch]
    repo = app['repo']
    profile = {'thin': 'rt-thin', 'dev': 'rt-dev'}[a.variant]
    pk = [app['packages'][p] for p in a.packages.split(',')]
    os.makedirs(os.path.join(OUT, a.app), exist_ok=True)
    cfgpath = os.path.join(OUT, a.app, 'cargo-%s.toml' % arch)
    # PGO flags in RUSTFLAGS: fingerprinted (switching rebuilds) but not in -C metadata, so the counting and the
    # profile-use builds have the same symbol names (both also CARGO_INCREMENTAL=0: `incremental` IS in -C metadata).
    # The counting build keeps every counted function (its profile data points at each): it delay-loads the DLLs only
    # dead code imports, and leaves the Win32 wrapper crates uncounted (build\pgo-rustc-wrapper.exe).
    pgo = []
    if a.pgo != 'none':
        if a.variant != 'thin':
            sys.exit('--pgo needs --variant thin')
        if a.pgo == 'gen':
            pgo = ['-C', 'profile-generate=pgo-data', '-C', 'link-arg=/DELAYLOAD:xpsprint.dll',
                   '-C', 'link-arg=/DELAYLOAD:ktmw32.dll', '-C', 'link-arg=delayimp.lib']
        elif a.pgo.startswith('use='):
            prof = os.path.abspath(a.pgo[4:])
            if not os.path.isfile(prof):
                sys.exit('no profile ' + prof)
            pgo = ['-C', 'profile-use=' + prof]
        else:
            sys.exit('--pgo: gen or use=<profdata>')
        log('PGO: ' + ' '.join(pgo))
    write_config(arch, cfgpath, prepare_patches(app, arch), pgo, repo)
    tdir = os.path.join(TARGET_DIR, t, profile)
    if a.fresh and os.path.isdir(tdir):
        to_trash(tdir)
    base = [CARGO, 'build', '--config', cfgpath, '--profile', profile, '--target', t, '-j', str(a.jobs)]
    # One cargo run per package in PGO builds: built together, app and cli unify their dependencies' features, and
    # a crate with other features gets another -C metadata (other symbol names) than in the app-only counting
    # build, so its profile wouldn't match (11-27: photocraft_ui_egui did).
    if a.crates:
        runs = [['-p', c] for c in a.crates.split(',')]
        runs = [sum(runs, [])]
    elif a.pgo != 'none':
        runs = [['-p', p] for p, _ in pk]
    else:
        runs = [sum((['-p', p] for p, _ in pk), [])]
    lock = os.path.join(repo, 'Cargo.lock')
    saved = open(lock, 'rb').read()
    t0 = time.time()
    try:
        env = build_env(app, arch)
        # craft-update (make-update-patches.py): in hamed7ir/craft-rt this app's releases are `<app>-rt-<version>`
        env['CRAFT_RT_TAG_PREFIX'] = a.app + '-rt'
        env['CARGO_INCREMENTAL'] = '1' if (a.pgo == 'none' and not a.no_incremental) else '0'
        env.pop('CRAFT_RT_VERSION', None)
        if a.version:
            env['CRAFT_RT_VERSION'] = a.version
        if a.pgo == 'gen':
            env['RUSTC_WRAPPER'] = pgo_wrapper(env)
        for sel in runs:
            cmd = base + sel
            # no_default_features (VectorCraft: its default `wgpu` feature off on ARM32): that and the app's features go
            # to the runs that build the app package (a CLI-only PGO run has neither feature)
            app_run = app['packages']['app'][0] in sel[1::2]
            if app.get('no_default_features') and app_run and not a.crates:
                cmd += ['--no-default-features']
            if app['features'] and not a.crates and (app_run or not app.get('no_default_features')):
                cmd += ['--features', ','.join(app['features'])]   # as upstream: every selected package that has them
            cmd += a.cargo_args
            log('%s: cargo build %s %s (%s)' % (a.app, arch, a.variant, ' '.join(sel[1::2])))
            r = subprocess.run(cmd, cwd=repo, env=env)
            if r.returncode:
                break
    finally:
        if open(lock, 'rb').read() != saved:
            open(lock, 'wb').write(saved)
            log('Cargo.lock put back')
    log('cargo exit %d after %.0f s' % (r.returncode, time.time() - t0))
    if r.returncode:
        sys.exit(r.returncode)
    if a.crates:
        log('done: ' + a.crates)
        return
    dst = os.path.join(OUT, a.app, '%s-%s%s' % (arch, a.variant, '-pgogen' if a.pgo == 'gen' else ''))
    os.makedirs(dst, exist_ok=True)
    exes = []
    for _, exe in pk:
        for ext in ('.exe', '.pdb'):
            s = os.path.join(tdir, exe + ext)
            if os.path.isfile(s):
                shutil.copy2(s, os.path.join(dst, exe + ext))
        exes.append(os.path.join(dst, exe + '.exe'))
        log('%-30s %10d bytes' % (exe + '.exe', os.path.getsize(exes[-1])))
    if arch == 'arm32' and not a.no_check:
        # PdfCraft delay-loads its printing DLLs (apps/pdfcraft/build.rs DELAY_LOADED; checked before use), which
        # the RT 8.1 reference folder doesn't hold; LightCraft delay-loads mscms.dll the same way (wincolor checks first)
        rc = subprocess.run([sys.executable, '-I', os.path.join(PROJECT, 'tools', 'check-pe.py'),
                             '--optional-delay', 'prntvpt.dll,windows.data.pdf.dll,mscms.dll',
                             os.path.join(RT, 'bin', 'llvm-readobj.exe'), DEVICE_DLLS] + exes).returncode
        if rc:
            sys.exit('check-pe failed')
    log('done: ' + dst)


if __name__ == '__main__':
    main()
