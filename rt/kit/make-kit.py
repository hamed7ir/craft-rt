# Craft RT: assembles a device test kit (folder + zip) from a build and ANGLE (from MDM RT's make-kit.py).
#   python -I rt\kit\make-kit.py <pdfcraft|photocraft> <programs dir> <angle dir> <kit name> [--setup EXE]
#          [--mode preview|pgo|gpu|neon] [--deliver DIR]
#     <programs dir>  build.py's output (out\<app>\arm32-thin)
#     <angle dir>     libEGL.dll, libGLESv2.dll, d3dcompiler_47.dll (Venetium's ARM32 win8-8.1 build) + ANGLE-LICENSE.txt
# Templates in this folder get @APP@ (folder/display name), @EXE@, @DATA@ (settings+logs folder under %APPDATA%),
# @LOCAL@ (%LOCALAPPDATA% folder), @VERSION@, @DATE@; .cmd/.txt files get CRLF. Writes <deliver>\<name>\ + .zip.
import argparse, datetime, hashlib, os, shutil, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get('CRAFTRT_ROOT', r'F:\craft-rt')
APPS = {
    'pdfcraft': dict(name='PdfCraft RT', data='PdfCraft RT\\data', exe='pdfcraft.exe', programs=['pdfcraft.exe', 'pdfcraft-cli.exe'],
                     repo=os.path.join(ROOT, 'src', 'pdfcraft'),
                     docs=['LICENSE-APACHE', 'LICENSE-MIT', 'NOTICE', 'ATTRIBUTION.md',
                           'assets/app-icon/LICENSE-document.txt']),
    'photocraft': dict(name='PhotoCraft RT', data='PhotoCraft RT', exe='photocraft.exe', programs=['photocraft.exe', 'photocraft-cli.exe'],
                       repo=os.path.join(ROOT, 'src', 'photocraft'),
                       docs=['LICENSE-APACHE', 'LICENSE-MIT', 'NOTICE', 'ATTRIBUTION.md',
                             'assets/app-icon/LICENSE.txt']),
    # stage 2. GridCraft has no portable mode: settings and logs in %APPDATA%\GridCraft RT (logs\), also in kits
    'gridcraft': dict(name='GridCraft RT', data='GridCraft RT', exe='gridcraft.exe', programs=['gridcraft.exe', 'gridcraft-cli.exe'],
                      repo=os.path.join(ROOT, 'src', 'gridcraft'),
                      docs=['LICENSE-APACHE', 'LICENSE-MIT', 'NOTICE', 'ATTRIBUTION.md', 'assets/app-icon/LICENSE.txt']),
    # WordCraft: no portable mode either: settings, logs (logs\) and recovery in %APPDATA%\WordCraft RT
    'wordcraft': dict(name='WordCraft RT', data='WordCraft RT', exe='wordcraft.exe', programs=['wordcraft.exe', 'wordcraft-cli.exe'],
                      repo=os.path.join(ROOT, 'src', 'wordcraft'),
                      docs=['LICENSE-APACHE', 'LICENSE-MIT', 'NOTICE', 'ATTRIBUTION.md']),
    # DeckCraft: no portable.txt in its packaging: settings, recovery and dictionary in %APPDATA%\DeckCraft RT
    'deckcraft': dict(name='DeckCraft RT', data='DeckCraft RT', exe='deckcraft.exe', programs=['deckcraft.exe', 'deckcraft-cli.exe'],
                      repo=os.path.join(ROOT, 'src', 'deckcraft'),
                      docs=['LICENSE-APACHE', 'LICENSE-MIT', 'NOTICE', 'ATTRIBUTION.md']),
    # VectorCraft ships packaging/windows/portable.txt: kits run portable (VectorCraftData beside the exe)
    'vectorcraft': dict(name='VectorCraft RT', data='VectorCraft RT', exe='vectorcraft.exe',
                        programs=['vectorcraft.exe', 'vectorcraft-cli.exe'], repo=os.path.join(ROOT, 'src', 'vectorcraft'),
                        docs=['LICENSE-APACHE', 'LICENSE-MIT', 'NOTICE', 'ATTRIBUTION.md', 'assets/app-icon/LICENSE.txt']),
    # SoundCraft: no portable.txt in its packaging: preferences, autosave, presets and logs in %APPDATA%\SoundCraft RT
    'soundcraft': dict(name='SoundCraft RT', data='SoundCraft RT', exe='soundcraft.exe',
                       programs=['soundcraft.exe', 'soundcraft-cli.exe'], repo=os.path.join(ROOT, 'src', 'soundcraft'),
                       docs=['LICENSE-APACHE', 'LICENSE-MIT', 'NOTICE', 'ATTRIBUTION.md']),
    # DesignCraft: no portable.txt in its packaging: settings, recovery and logs in %APPDATA%\DesignCraft RT; its
    # PDF backend's notices (hayro: licenses/pdf-backend) go along as a folder
    'designcraft': dict(name='DesignCraft RT', data='DesignCraft RT', exe='designcraft.exe',
                        programs=['designcraft.exe', 'designcraft-cli.exe'], repo=os.path.join(ROOT, 'src', 'designcraft'),
                        docs=['LICENSE-APACHE', 'LICENSE-MIT', 'NOTICE', 'ASSETS.md', 'assets/app-icon/LICENSE.txt',
                              'licenses/pdf-backend']),
    # CADCraft: no portable.txt in its packaging: settings, logs, autosave and eframe's storage in %APPDATA%\CADCraft RT;
    # its vendored JPEG encoder's notices (licenses/jpeg-encoder-0.6.1) go along as a folder
    'cadcraft': dict(name='CADCraft RT', data='CADCraft RT', exe='cadcraft.exe',
                     programs=['cadcraft.exe', 'cadcraft-cli.exe'], repo=os.path.join(ROOT, 'src', 'cadcraft'),
                     docs=['LICENSE-APACHE', 'LICENSE-MIT', 'NOTICE', 'ATTRIBUTION.md', 'licenses/jpeg-encoder-0.6.1']),
    # LightCraft: no portable.txt in its packaging: settings, logs and models in %APPDATA%\LightCraft RT, the library in
    # Pictures\LightCraft Library; the embedded Inter font's OFL goes along, as upstream's package has it
    'lightcraft': dict(name='LightCraft RT', data='LightCraft RT', exe='lightcraft.exe',
                       programs=['lightcraft.exe', 'lightcraft-cli.exe'], repo=os.path.join(ROOT, 'src', 'lightcraft'),
                       docs=['LICENSE-APACHE', 'LICENSE-MIT', 'NOTICE', 'assets/app-icon/LICENSE.txt',
                             'assets/fonts/OFL-Inter.txt']),
    # FigCraft: no portable file in its packaging: preferences, recovery copies and plugins in %APPDATA%\FigCraft RT
    'figcraft': dict(name='FigCraft RT', data='FigCraft RT', exe='figcraft.exe',
                     programs=['figcraft.exe', 'figcraft-cli.exe'], repo=os.path.join(ROOT, 'src', 'figcraft'),
                     docs=['LICENSE-APACHE', 'LICENSE-MIT', 'NOTICE', 'ATTRIBUTION.md', 'assets/app-icon/LICENSE.txt']),
    # FilmCraft: no portable file in its packaging: settings, autosave and logs in %APPDATA%\FilmCraft RT
    'filmcraft': dict(name='FilmCraft RT', data='FilmCraft RT', exe='filmcraft.exe',
                      programs=['filmcraft.exe', 'filmcraft-cli.exe'], repo=os.path.join(ROOT, 'src', 'filmcraft'),
                      docs=['LICENSE-APACHE', 'LICENSE-MIT', 'NOTICE', 'ATTRIBUTION.md', 'assets/app-icon/LICENSE.txt']),
    # EffectCraft: no portable file in its packaging (upstream's portable marker is the user's choice): settings,
    # logs and crash recovery in %APPDATA%\EffectCraft RT, the disk cache in %LOCALAPPDATA%\EffectCraft RT
    'effectcraft': dict(name='EffectCraft RT', data='EffectCraft RT', exe='effectcraft.exe',
                        programs=['effectcraft.exe', 'effectcraft-cli.exe'], repo=os.path.join(ROOT, 'src', 'effectcraft'),
                        docs=['LICENSE-APACHE', 'LICENSE-MIT', 'NOTICE', 'ATTRIBUTION.md', 'assets/app-icon/LICENSE.txt',
                              'assets/fonts/OFL-Inter.txt', 'assets/fonts/OFL-JetBrainsMono.txt',
                              'assets/fonts/OFL-NotoSansSymbols2.txt', 'assets/fonts/OFL-NotoSerif.txt']),
}
ANGLE = ['libEGL.dll', 'libGLESv2.dll', 'd3dcompiler_47.dll']


def doc_name(d):
    """The licenses\\ name of a doc: the app icon's LICENSE.txt becomes LICENSE-icon.txt, others keep theirs (+.txt)."""
    if d.replace('\\', '/').endswith('app-icon/LICENSE.txt'):
        return 'LICENSE-icon.txt'
    base = os.path.basename(d)
    return base if base.endswith(('.txt', '.md')) else base + '.txt'


def copy_doc(repo, d, licenses):
    """A doc into `licenses`: a file under doc_name(d); a folder (third-party notices, such as DesignCraft's
    licenses/pdf-backend) as a folder of the same name, its files as they are."""
    src = os.path.join(repo, d)
    if os.path.isdir(src):
        shutil.copytree(src, os.path.join(licenses, os.path.basename(d.rstrip('/\\'))))
    else:
        shutil.copy2(src, os.path.join(licenses, doc_name(d)))
MODES = {'preview': (['run.cmd', 'run-d3d11.cmd', 'run-log.cmd', 'collect.cmd'], 'README-preview.txt'),
         'pgo': (['run-pgo.cmd', 'collect-pgo.cmd'], 'README-pgo-{app}.txt'),
         'gpu': (['run.cmd', 'run-cpu.cmd', 'run-d3d11.cmd', 'run-log.cmd', 'collect.cmd'], 'README-gpu.txt'),
         'neon': (['run.cmd', 'run-cpu.cmd', 'run-d3d11.cmd', 'run-log.cmd', 'collect.cmd', 'run-neon-check.cmd'],
                  'README-neon.txt'),
         # release candidates (PGO builds + Setup)
         'rc-photocraft': (['run.cmd', 'run-cpu.cmd', 'run-d3d11.cmd', 'run-log.cmd', 'collect.cmd',
                            'run-neon-check.cmd'], 'README-rc-photocraft.txt'),
         'rc-pdfcraft': (['run.cmd', 'run-d3d11.cmd', 'run-log.cmd', 'collect.cmd'], 'README-rc-pdfcraft.txt')}


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def crlf(src, dst, subst):
    t = open(src, encoding='utf-8').read().replace('\r\n', '\n')
    for k, v in subst.items():
        t = t.replace(k, v)
    with open(dst, 'w', encoding='utf-8', newline='\r\n') as f:
        f.write(t)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('app', choices=sorted(APPS))
    ap.add_argument('programs')
    ap.add_argument('angle')
    ap.add_argument('name')
    ap.add_argument('--mode', default='preview', choices=sorted(MODES))
    ap.add_argument('--deliver', default=os.path.join(ROOT, 'deliver'))
    ap.add_argument('--setup', help='the ARM32 Setup to put beside the folder')
    ap.add_argument('--extra', action='append', default=[], help='a file for the kit root (a sample document)')
    a = ap.parse_args()
    cfg = APPS[a.app]
    kit = os.path.join(a.deliver, a.name)
    if os.path.exists(kit) or os.path.exists(kit + '.zip'):
        sys.exit(kit + ' (or its zip) exists already')
    app = os.path.join(kit, cfg['name'])
    os.makedirs(os.path.join(app, 'licenses'))
    # a PGO kit carries only the counting app (the CLI gets its profile from the code it shares with the app)
    for f in [cfg['exe']] if a.mode == 'pgo' else cfg['programs']:
        shutil.copy2(os.path.join(a.programs, f), os.path.join(app, f))
    for f in ANGLE:
        shutil.copy2(os.path.join(a.angle, f), os.path.join(app, f))
    shutil.copy2(os.path.join(a.angle, 'ANGLE-LICENSE.txt'), os.path.join(app, 'licenses', 'ANGLE.txt'))
    # portable: the kit keeps its settings, logs and recovery files in a ...Data folder beside the exe, so
    # deleting the kit folder removes them (only the single-instance file stays in %LOCALAPPDATA%)
    portable = os.path.join(cfg['repo'], 'packaging', 'windows', 'portable.txt')
    if os.path.isfile(portable):
        shutil.copy2(portable, os.path.join(app, 'portable.txt'))
    for d in cfg['docs']:
        copy_doc(cfg['repo'], d, os.path.join(app, 'licenses'))
    version = open(os.path.join(cfg['repo'], 'Cargo.toml'), encoding='utf-8').read().split('\nversion = "', 1)[1].split('"', 1)[0]
    stamp = datetime.datetime.fromtimestamp(os.path.getmtime(os.path.join(a.programs, cfg['exe']))).strftime('%Y-%m-%d %H:%M')
    if a.setup:
        shutil.copy2(a.setup, os.path.join(kit, os.path.basename(a.setup)))
    for x in a.extra:
        shutil.copy2(x, os.path.join(kit, os.path.basename(x)))
    subst = {'@APP@': cfg['name'], '@EXE@': cfg['exe'], '@DATA@': cfg['data'], '@LOCAL@': cfg['name'],
             '@VERSION@': version, '@DATE@': stamp,
             '@SETUP@': os.path.basename(a.setup) if a.setup else '(no Setup in this kit)'}
    scripts, readme = MODES[a.mode]
    readme = readme.format(app=a.app)
    own = 'README-%s-%s.txt' % (a.mode, a.app)          # an app's own README for this mode (stage 2 apps)
    if os.path.isfile(os.path.join(HERE, own)):
        readme = own
    for s in scripts:
        crlf(os.path.join(HERE, s), os.path.join(kit, s), subst)
    crlf(os.path.join(HERE, readme), os.path.join(kit, 'README.txt'), subst)
    with open(os.path.join(kit, 'SHA256SUMS.txt'), 'w', encoding='ascii', newline='\r\n') as f:
        for root, _, files in os.walk(kit):
            for n in sorted(files):
                p = os.path.join(root, n)
                if n != 'SHA256SUMS.txt':
                    f.write('%s  %s\n' % (sha256(p), os.path.relpath(p, kit).replace('\\', '/')))
    zpath = kit + '.zip'
    with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for root, _, files in os.walk(kit):
            for n in sorted(files):
                p = os.path.join(root, n)
                z.write(p, os.path.join(a.name, os.path.relpath(p, kit)).replace('\\', '/'))
    print('kit: %s\nzip: %s %d bytes sha256 %s' % (kit, zpath, os.path.getsize(zpath), sha256(zpath)))


if __name__ == '__main__':
    main()
