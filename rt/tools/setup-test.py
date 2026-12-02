# Craft RT (from MDM RT's setup-test.py): Setup install / update / uninstall test on this server, for this user only,
# everything removed at the end.   python -X utf8 -I setup-test.py <pdfcraft|photocraft> <Setup.exe>
# Snapshots HKCU\Software (every key and value) before, after install, after uninstall; the uninstall must bring it
# back to the first snapshot. Also: files, Start menu shortcut, "Open with" entries, the uninstall entry, and that
# uninstall refuses a folder that is not an installed copy (exit 5, nothing deleted).
# Install folder: F:\craft-rt\work\setup-test\<app>. IF A RESET HAPPENED MID-TEST: run that folder's
# uninstall.exe --uninstall "<folder>" --silent, then check HKCU\Software\<app> and its Uninstall key are gone.
import os, subprocess, sys, time, winreg

APPS = {'pdfcraft': ('PdfCraft RT', ['pdfcraft.exe', 'pdfcraft-cli.exe'], 'PdfCraftRT.Document', ['.pdf']),
        'gridcraft': ('GridCraft RT', ['gridcraft.exe', 'gridcraft-cli.exe'], 'GridCraftRT.Workbook',
                      ['.xlsx', '.xlsm', '.xlsb', '.ods', '.csv', '.tsv']),
        'wordcraft': ('WordCraft RT', ['wordcraft.exe', 'wordcraft-cli.exe'], 'WordCraftRT.Document',
                      ['.docx', '.docm', '.doc', '.dotx', '.dotm', '.dot', '.odt', '.rtf', '.md', '.txt']),
        'deckcraft': ('DeckCraft RT', ['deckcraft.exe', 'deckcraft-cli.exe'], 'DeckCraftRT.Presentation',
                      ['.pptx', '.ppt', '.ppsx', '.pps', '.potx', '.pot']),
        'vectorcraft': ('VectorCraft RT', ['vectorcraft.exe', 'vectorcraft-cli.exe'], 'VectorCraftRT.Drawing',
                        ['.vectorcraft', '.svg', '.ai']),
        'soundcraft': ('SoundCraft RT', ['soundcraft.exe', 'soundcraft-cli.exe'], 'SoundCraftRT.Session',
                       ['.scraft', '.wav', '.aif', '.aiff', '.flac', '.mp3', '.mid', '.midi']),
        'designcraft': ('DesignCraft RT', ['designcraft.exe', 'designcraft-cli.exe'], 'DesignCraftRT.Document',
                        ['.designcraft', '.idml']),
        'cadcraft': ('CADCraft RT', ['cadcraft.exe', 'cadcraft-cli.exe'], 'CADCraftRT.Drawing', ['.dwg', '.dxf']),
        'lightcraft': ('LightCraft RT', ['lightcraft.exe', 'lightcraft-cli.exe'], 'LightCraftRT.Photo',
                       ['.jpg', '.jpeg', '.png', '.tif', '.tiff', '.heic', '.dng', '.cr2', '.cr3', '.nef', '.arw', '.orf',
                        '.rw2', '.raf']),
        'figcraft': ('FigCraft RT', ['figcraft.exe', 'figcraft-cli.exe'], 'FigCraftRT.Design',
                     ['.figcraft', '.svg', '.sketch', '.png', '.jpg', '.jpeg']),
        'filmcraft': ('FilmCraft RT', ['filmcraft.exe', 'filmcraft-cli.exe'], 'FilmCraftRT.Project', ['.fcproj', '.filmcraft']),
        'effectcraft': ('EffectCraft RT', ['effectcraft.exe', 'effectcraft-cli.exe'], 'EffectCraftRT.Project',
                        ['.ecproj', '.ecprojx']),
        'photocraft': ('PhotoCraft RT', ['photocraft.exe', 'photocraft-cli.exe'], 'PhotoCraftRT.Image',
                       ['.png', '.jpg', '.jpeg', '.webp', '.gif', '.bmp', '.tif', '.tiff', '.psd'])}
NAME, EXES, PROGID, EXTS = APPS[sys.argv[1]]
SETUP = sys.argv[2]
BASE = r'F:\craft-rt\work\setup-test'
DIR = os.path.join(BASE, NAME)
MENU = os.path.join(os.environ['APPDATA'], r'Microsoft\Windows\Start Menu\Programs', NAME)
UNINST = r'Software\Microsoft\Windows\CurrentVersion\Uninstall' + '\\' + NAME
APPKEY = 'Software\\' + NAME
CLASSES = 'Software\\Classes\\'
fails = []


def check(ok, what):
    print(('  ok    ' if ok else '  FAIL  ') + what)
    if not ok:
        fails.append(what)


def snapshot(root='Software'):
    out = {}

    def walk(path):
        try:
            k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, path)
        except OSError:
            return
        with k:
            out[(path, None)] = None
            i = 0
            while True:
                try:
                    n, v, t = winreg.EnumValue(k, i)
                except OSError:
                    break
                out[(path, n)] = (t, v)
                i += 1
            subs, i = [], 0
            while True:
                try:
                    subs.append(winreg.EnumKey(k, i))
                except OSError:
                    break
                i += 1
        for s in subs:
            walk(path + '\\' + s)

    walk(root)
    return out


def diff(a, b):
    order = lambda k: (k[0], k[1] is not None, k[1] or '')
    return (sorted((k for k in b if k not in a), key=order), sorted((k for k in a if k not in b), key=order),
            sorted((k for k in a if k in b and a[k] != b[k]), key=order))


def show(d, limit=60):
    for tag, items in zip('+-~', d):
        for k in items[:limit]:
            print('   %s %s%s' % (tag, k[0], '' if k[1] is None else '  [%s]' % (k[1] or '(default)')))


NOISE = ('Software\\Microsoft\\Windows\\CurrentVersion\\Explorer', 'Software\\Microsoft\\Windows\\Shell',
         'Software\\Classes\\Local Settings', 'Software\\Microsoft\\Windows\\CurrentVersion\\CloudStore',
         'Software\\Microsoft\\Windows NT\\CurrentVersion\\AppCompatFlags', 'Software\\Microsoft\\Windows\\CurrentVersion\\Search',
         'Software\\Microsoft\\Windows\\CurrentVersion\\SettingSync', 'Software\\Microsoft\\Windows\\CurrentVersion\\Notifications',
         # Chrome and Google Update run on this server and write their own keys at any time (11-27)
         'Software\\Google\\')


def quiet(d):
    return tuple([k for k in items if not k[0].startswith(NOISE)] for items in d)


def run(args, what):
    t = time.time()
    r = subprocess.run(args, capture_output=True, timeout=300)
    print('  %s -> exit %d (%.1f s)%s' % (what, r.returncode, time.time() - t,
                                         (' ' + r.stderr.decode('utf-8', 'replace')[:400]) if r.stderr else ''))
    return r.returncode


def reg_get(key, name=''):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as k:
            return winreg.QueryValueEx(k, name)[0]
    except OSError:
        return None


print('== before')
for key in [UNINST, APPKEY, CLASSES + PROGID, CLASSES + 'Applications\\' + EXES[0]]:
    if snapshot(key):
        sys.exit('HKCU\\%s exists already: not testing' % key)
for p in (MENU, DIR):
    if os.path.exists(p):
        sys.exit(p + ' exists already: not testing')
os.makedirs(BASE, exist_ok=True)
s0 = snapshot()
print('  HKCU\\Software: %d keys+values' % len(s0))

print('== install (silent, defaults: "Open with" on, no desktop shortcut)')
check(run([SETUP, '--silent', DIR], 'Setup --silent') == 0, 'Setup exit 0')
files = sorted(os.path.relpath(os.path.join(r, f), DIR) for r, _, fs in os.walk(DIR) for f in fs)
print('  %d files: %s' % (len(files), ', '.join(f for f in files if os.sep not in f)))
for f in EXES + ['uninstall.exe']:
    check(f in files, f + ' installed')
s1 = snapshot()
d1 = quiet(diff(s0, s1))
print('  registry changes made by the install:')
show(d1)
check(reg_get(APPKEY, 'Path') == DIR + '\\', 'HKCU\\%s Path = the folder' % APPKEY)
check(reg_get(UNINST, 'InstallLocation') == DIR, 'uninstall entry InstallLocation')
check(reg_get(UNINST, 'DisplayName') == NAME, 'uninstall entry DisplayName "%s" (version %s)' % (NAME, reg_get(UNINST, 'DisplayVersion')))
cmd = '"%s" "%%1"' % os.path.join(DIR, EXES[0])
check(reg_get(CLASSES + 'Applications\\' + EXES[0] + r'\shell\open\command') == cmd, 'Applications\\%s open command' % EXES[0])
check(reg_get(CLASSES + PROGID + r'\shell\open\command') == cmd, PROGID + ' open command')
for e in EXTS:
    check(reg_get(CLASSES + e + r'\OpenWithProgids', PROGID) == '', '%s OpenWithProgids lists %s' % (e, PROGID))
check(os.path.isfile(os.path.join(MENU, NAME + '.lnk')), 'Start menu shortcut %s\\%s.lnk' % (NAME, NAME))

print('== update (Setup --silent <folder> --keep)')
check(run([SETUP, '--silent', DIR, '--keep'], 'Setup --silent --keep') == 0, 'update exit 0')
d2 = quiet(diff(s1, snapshot()))
print('  registry changes made by the update (only EstimatedSize may differ):')
show(d2)
check(all(k[1] == 'EstimatedSize' for k in d2[2]) and not d2[0] and not d2[1], 'update keeps every registration')

print('== uninstall refuses a folder that is not an installed copy')
other = os.path.join(BASE, 'not-installed')
os.makedirs(other, exist_ok=True)
canary = os.path.join(other, 'keep-me.txt')
open(canary, 'w').write('must survive\n')
check(run([os.path.join(DIR, 'uninstall.exe'), '--uninstall', other, '--silent'], 'uninstall --uninstall not-installed') == 5,
      'refused with exit 5')
check(os.path.isfile(canary), 'the other folder\'s file is untouched')

print('== uninstall (silent, as Programs and Features\' QuietUninstallString)')
check(run([os.path.join(DIR, 'uninstall.exe'), '--uninstall', DIR, '--silent'], 'uninstall --silent') == 0, 'uninstall exit 0')
for _ in range(25):
    if not os.path.exists(DIR):
        break
    time.sleep(1)
left = [os.path.relpath(os.path.join(r, f), DIR) for r, _, fs in os.walk(DIR) for f in fs] if os.path.exists(DIR) else []
check(not os.path.exists(DIR), 'install folder removed' + ('' if not left else ' (left: %s)' % left))
check(not os.path.exists(MENU), 'Start menu folder removed')
d3 = quiet(diff(s0, snapshot()))
print('  registry differences left (vs before install):')
show(d3)
check(not any(d3), 'HKCU\\Software exactly as before (outside shell noise)')
print('\nRESULT: %s' % ('ALL OK' if not fails else '%d FAILED: %s' % (len(fails), '; '.join(fails))))
