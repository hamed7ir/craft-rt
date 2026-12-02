# Craft RT: makes installer\Setup.cs from MDM RT's Setup.cs (F:\mdm-rt\src\mdm-rt\installer\Setup.cs, read-only),
# a per-user AnyCPU .NET 4.0 WinForms Setup that carries the app as a verified gzip payload. Kept: payload checks,
# requirements check (the exes' imports against this Windows), in-use check, folder guard, locked-file retire,
# owned-files uninstall, shortcuts, uninstall entry. Dropped: MDM RT's browser host, startup entry, theme colours,
# torrent/magnet clean-up. Added: per-user "Open with" entries (Assoc). App values come from SetupInfo.cs
# (build-installer.ps1). Run: python -I make-setup-cs.py <MDM Setup.cs> <out Setup.cs>
import re, sys

src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read().replace('\r\n', '\n')


def rep(old, new, n=1):
    global s
    k = s.count(old)
    assert k == n, (k, old[:90])
    s = s.replace(old, new)


def drop_class(name):
    """Removes `internal static class <name>` with the /// comment lines right above it."""
    global s
    m = re.search(r'((?:^    ///[^\n]*\n)*)^    internal static class %s\n    \{\n' % name, s, re.M)
    assert m, name
    i = m.end()
    depth = 1
    while depth:
        c = s[i]
        depth += c == '{'
        depth -= c == '}'
        i += 1
    assert s[i] == '\n'
    s = s[:m.start()] + s[i + 2 if s[i + 1] == '\n' else i + 1:]


HEADER = '''// =============================================================================
//  Craft RT installer (Setup.cs) for PdfCraft RT and PhotoCraft RT - made by rt\\installer\\make-setup-cs.py from
//  MDM RT's (hamed7ir/mdm-rt), itself from 7-Zip RT's and Venetium's installers.
//
//  AnyCPU MSIL on .NET Framework 4.0 (Client Profile assemblies only), so ONE exe runs on Windows RT 8.1 (its in-box
//  .NET 4.5.1), on Windows 10 ARM32 and on x86/x64 Windows. Per user: %LocalAppData%\\Programs\\<app>, no admin.
//  The payload is embedded as gzip resources ("payload/<file>.gz") listed with SHA-256 in payload.list. The app's
//  name, programs and file types come from SetupInfo.cs (build-installer.ps1).
//
//  What it sets up, all under HKEY_CURRENT_USER: Start menu shortcut, optional desktop shortcut, optional "Open
//  with" entries (Software\\Classes\\Applications\\<exe>, a ProgID in each type's OpenWithProgids: the user's default
//  app stays), the uninstall entry, Software\\<app>\\Path. An existing install (the uninstall entry's folder) is
//  found and offered as an update with its current choices. Uninstall removes all of that again; the settings
//  (%APPDATA%\\<app>) and the user's documents stay.
//
//  Kept from the hardened installers: verify the whole package before touching the folder, write each file as .new
//  and swap, delete only files Setup owns, refuse system/personal folders (SafeTarget), files-in-use check,
//  self-deleting uninstall.exe, close guard while installing, requirements check that never blocks installing.
//
//  Modes:
//    (no args)              install wizard (an update when the app is installed already)
//    --update               the same
//    --check [file]         requirements report only
//    --silent [dir] [--no-assoc] [--desktop]   install without UI. exit 0 ok, 4 in use, 5 bad folder, 1 error
//             [--keep]      the choices the copy in [dir] has ("Open with" entries, desktop shortcut)
//             [--relaunch]  an in-app update: wait up to a minute for the app to close, then start it again (/updated)
//    --uninstall <dir> [--silent]   remove it (files, shortcuts, "Open with" entries, uninstall entry)
//    (run as uninstall.exe) confirm, then uninstall its own folder
// =============================================================================
'''
i = s.index('using System;')
assert s[:i].startswith('// ====')
s = HEADER + s[i:]
rep('private const string ValueName = "MDM RT clean-up";', 'private const string ValueName = Info.AppName + " clean-up";')
rep('namespace MdmRtSetup', 'namespace CraftRtSetup')
rep('''        internal const string AppName = "MDM RT";
        internal const string InstallFolderName = "MDM RT";
        internal const string UninstallKey = @"Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\MDM RT";
        internal const string AppKey = @"Software\\MDM RT";
        internal const string ShortcutDesc = "MDM RT - Mister Download Manager for Windows RT and ARM32 Windows";
        internal const string Publisher = "Hamed Ghorbani";
        internal const string ExeName = "misterdownloadmanager.exe";
        internal const string HostExe = "misterdownloadmanager-nmhost.exe";
        internal static readonly string[] ProcessNames =   // Process.GetProcessesByName: MDM RT and its helpers
            { "misterdownloadmanager", "misterdownloadmanager-nmhost", "misterdownloadmanager-cli", "misterdownloadmanager-mcp",
              "yt-dlp", "ffmpeg", "ffprobe", "qjs", "python" };
''', '''        internal const string AppName = Info.AppName;
        internal const string InstallFolderName = Info.AppName;
        internal const string UninstallKey = @"Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\" + Info.AppName;
        internal const string AppKey = @"Software\\" + Info.AppName;
        internal const string ShortcutDesc = Info.ShortcutDesc;
        internal const string Publisher = "Hamed Ghorbani";
        internal const string ExeName = Info.ExeName;
        internal static readonly string[] ProcessNames = Info.ProcessNames;   // Process.GetProcessesByName
''')
# --silent: the craft apps' choices
rep('''                    var opt = new Options { Browser = true, Desktop = false, Startup = false, Colour = -1 };
                    bool keep = false, relaunch = false;
                    for (int i = 1; i < args.Length; i++)
                    {
                        if (Eq(args[i], "--no-browser")) opt.Browser = false;
                        else if (Eq(args[i], "--desktop")) opt.Desktop = true;
                        else if (Eq(args[i], "--startup")) opt.Startup = true;
                        else if (Eq(args[i], "--keep")) keep = true;          // the choices the installed copy has
                        else if (Eq(args[i], "--relaunch")) relaunch = true;  // MDM RT's Update now: wait, then start it
                        else if ((Eq(args[i], "--colour") || Eq(args[i], "--color")) && i + 1 < args.Length)
                        {
                            opt.Colour = Colours.Parse(args[++i]);
                            if (opt.Colour < 0) return 2;
                        }
                        else if''', '''                    var opt = new Options { Desktop = false, Assoc = true };
                    bool keep = false, relaunch = false;
                    for (int i = 1; i < args.Length; i++)
                    {
                        if (Eq(args[i], "--no-assoc")) opt.Assoc = false;
                        else if (Eq(args[i], "--desktop")) opt.Desktop = true;
                        else if (Eq(args[i], "--keep")) keep = true;          // the choices the installed copy has
                        else if (Eq(args[i], "--relaunch")) relaunch = true;  // an in-app update: wait, then start it
                        else if''')
rep('''                        opt.Browser = Uninstaller.Inside(Browser.Registered(), dir);
                        opt.Startup = Startup.IsOurs(dir);
                        opt.Desktop = File.Exists(Existing.DesktopLink()) && Uninstaller.Inside(Shortcut.TargetOf(Existing.DesktopLink()), dir);
                        opt.Colour = -1;
''', '''                        opt.Assoc = Assoc.IsOurs(dir);
                        opt.Desktop = File.Exists(Existing.DesktopLink()) && Uninstaller.Inside(Shortcut.TargetOf(Existing.DesktopLink()), dir);
''')
rep('                    // MDM RT closes itself after starting this: give it (and its helpers) a minute to be gone\n',
    '                    // the app closes itself after starting this: give it a minute to be gone\n')
rep('''            if (confirm && MessageBox.Show("Remove " + AppName + " from this computer?\\n\\nIts files, Start menu shortcuts, browser integration and startup entry are removed. " +
                    "Your download list and settings (%APPDATA%\\\\mdm-rt) and your downloaded files stay.",''',
    '''            if (confirm && MessageBox.Show("Remove " + AppName + " from this computer?\\n\\nIts files, Start menu shortcut and \\"Open with\\" entries are removed. " +
                    Info.DataNote,''')
rep('(and the MDM RT icon in the notification area), then press Retry.", "Uninstall "',
    'then press Retry.", "Uninstall "')
# options, colours, browser host, startup, torrent associations
rep('''        public bool Browser, Desktop, Startup;
        public int Colour = -1;   // a preset of Colours; -1 = keep MDM RT's own choice (RT Purple on a first start)
''', '''        public bool Desktop, Assoc = true;
''')
for c in ('Colours', 'Browser', 'Startup', 'MdmAssoc'):
    drop_class(c)
rep('/// <summary>The MDM RT this user has installed already', '/// <summary>The copy of the app this user has installed already')
# requirements: no helpers or browser lines; the app's own name
rep('Fix = "Use the MDM RT package for this PC\'s processor."', 'Fix = "Use the " + Program.AppName + " package for this PC\'s processor."')
rep('"Neither Direct3D 9 nor Direct3D 11 is installed: MDM RT\'s window cannot be drawn"',
    '"Neither Direct3D 9 nor Direct3D 11 is installed: " + Program.AppName + "\'s window cannot be drawn"')
rep('''            if (names.Contains(@"helpers\\yt-dlp.exe") || names.Contains("yt-dlp.exe"))
                reqs.Add(new Req { Level = Level.Ok, Text = "Video helpers: yt-dlp (with its own Python), QuickJS and ffmpeg come with this package" });
            reqs.Add(new Req { Level = Level.Ok, Text = "Browser integration: registered for this user (Venetium, Chrome, Edge, Brave, Firefox); no admin rights needed" });
''', '')
rep('// -- files in use: MDM RT or its helpers running from the install folder', '// -- files in use: the app running from the install folder')
rep('/// <summary>Null when nothing of MDM RT runs from', '/// <summary>Null when nothing of the app runs from')
rep('foreach (var name in new[] { Program.ExeName, Program.HostExe })', 'foreach (var name in Info.Exes)')
# install: no colour / browser / startup; "Open with" entries
rep('            if (opt.Colour >= 0) Colours.Save(opt.Colour);\n', '')
rep('''            if (opt.Browser)
            {
                Report(progress, "Registering the browser host...");
                if (!Browser.Run(targetDir, "--register"))
                    throw new InvalidOperationException("The browser host (" + Program.HostExe + " --register) did not register. MDM RT is installed; run Setup again to retry.");
            }
            else Browser.UnregisterIfOurs(targetDir);
            if (opt.Startup) Startup.Set(exe);
            else Startup.RemoveIfOurs(targetDir);
''', '''            if (opt.Assoc) Assoc.Register(targetDir);
            else Assoc.RemoveIfOurs(targetDir);
''')
rep('k.SetValue("Comments", "unofficial fork of Mister Download Manager by Ahmed Nefzaoui; " + Info.Flavor + " package");',
    'k.SetValue("Comments", Info.Comments + "; " + Info.Flavor + " package");')
rep('k.SetValue("URLInfoAbout", "https://github.com/hamed7ir/mdm-rt");', 'k.SetValue("URLInfoAbout", Info.Url);')
rep('''            // only what points INTO this folder: another copy of MDM RT, or upstream MDM, may own the same names
            Browser.UnregisterIfOurs(dir);
            Startup.RemoveIfOurs(dir);
            MdmAssoc.RemoveIfOurs(dir);
''', '''            // only what points INTO this folder: another copy may own the same names
            Assoc.RemoveIfOurs(dir);
''')
rep('Reg.DeleteTree(Program.AppKey);   // Path, an unused InstallTheme / InstallLanguage', 'Reg.DeleteTree(Program.AppKey);   // Path')

ASSOC = '''    /// <summary>"Open with" entries for this user: Applications\\<exe> (name, supported types, open command) and a ProgID
    /// listed under each extension's OpenWithProgids. Windows keeps the user's default app: nothing is taken over.
    /// Removed only when they open this folder's exe (another copy keeps its own).</summary>
    internal static class Assoc
    {
        [DllImport("shell32.dll")] private static extern void SHChangeNotify(int eventId, int flags, IntPtr item1, IntPtr item2);
        private const string Classes = @"Software\\Classes\\";
        private static string AppEntry { get { return Classes + @"Applications\\" + Program.ExeName; } }

        internal static void Register(string dir)
        {
            string exe = Path.Combine(dir, Program.ExeName);
            string cmd = "\\"" + exe + "\\" \\"%1\\"";
            string icon = "\\"" + exe + "\\"," + Info.DocIcon;
            using (var k = Registry.CurrentUser.CreateSubKey(AppEntry))
            {
                k.SetValue("FriendlyAppName", Program.AppName);
                using (var c = k.CreateSubKey(@"shell\\open\\command")) c.SetValue("", cmd);
                using (var t = k.CreateSubKey("SupportedTypes")) foreach (var e in Info.Extensions) t.SetValue(e, "");
            }
            using (var p = Registry.CurrentUser.CreateSubKey(Classes + Info.ProgId))
            {
                p.SetValue("", Info.TypeName);
                using (var d = p.CreateSubKey("DefaultIcon")) d.SetValue("", icon);
                using (var c = p.CreateSubKey(@"shell\\open\\command")) c.SetValue("", cmd);
            }
            foreach (var e in Info.Extensions)
                using (var o = Registry.CurrentUser.CreateSubKey(Classes + e + @"\\OpenWithProgids")) o.SetValue(Info.ProgId, "");
            Changed();
        }

        internal static bool IsOurs(string dir)
        {
            return Uninstaller.Inside(CommandExe(Reg.Get(Classes + Info.ProgId + @"\\shell\\open\\command", "")), dir);
        }

        internal static void RemoveIfOurs(string dir)
        {
            bool app = Uninstaller.Inside(CommandExe(Reg.Get(AppEntry + @"\\shell\\open\\command", "")), dir);
            if (app) Reg.DeleteTree(AppEntry);
            bool prog = IsOurs(dir);
            if (prog)
            {
                Reg.DeleteTree(Classes + Info.ProgId);
                foreach (var e in Info.Extensions)
                {
                    Reg.DeleteValue(Classes + e + @"\\OpenWithProgids", Info.ProgId);
                    DeleteIfEmpty(Classes + e + @"\\OpenWithProgids");   // the keys Register made, when nothing else uses them
                    DeleteIfEmpty(Classes + e);
                }
            }
            if (app || prog) Changed();
        }

        private static void DeleteIfEmpty(string key)
        {
            try
            {
                using (var k = Registry.CurrentUser.OpenSubKey(key))
                    if (k == null || k.ValueCount > 0 || k.SubKeyCount > 0) return;
                Registry.CurrentUser.DeleteSubKey(key, false);
            }
            catch { }
        }

        private static string CommandExe(string cmd)
        {
            if (string.IsNullOrEmpty(cmd)) return null;
            cmd = cmd.Trim();
            if (cmd.StartsWith("\\"")) { int e = cmd.IndexOf('"', 1); return e > 1 ? cmd.Substring(1, e - 1) : null; }
            int sp = cmd.IndexOf(' ');
            return sp > 0 ? cmd.Substring(0, sp) : cmd;
        }

        private static void Changed() { try { SHChangeNotify(0x08000000, 0, IntPtr.Zero, IntPtr.Zero); } catch { } }   // SHCNE_ASSOCCHANGED
    }

'''
FORM = '''    /// <summary>The install wizard (no theme choice: the app follows Windows' light/dark setting itself).</summary>
    internal sealed class InstallForm : Form
    {
        private readonly TextBox _path, _reqs;
        private readonly CheckBox _assoc, _desktop;
        private readonly Button _install, _cancel, _browse, _check;
        private readonly Label _status;
        private readonly ProgressBar _bar;
        private static readonly Color Back = Color.FromArgb(0x20, 0x21, 0x24);
        private static readonly Color Field = Color.FromArgb(0x30, 0x31, 0x36);
        private static readonly Color Accent = Color.FromArgb((Info.Accent >> 16) & 255, (Info.Accent >> 8) & 255, Info.Accent & 255);
        private static readonly Color Text1 = Color.FromArgb(0xe8, 0xea, 0xed);
        private static readonly Color Dim = Color.FromArgb(0x9a, 0xa0, 0xa6);
        private bool _busy;

        private Button MakeButton(string text, int left, int top, int width)
        {
            var b = new Button { Left = left, Top = top, Width = width, Height = 28, Text = text, FlatStyle = FlatStyle.Flat, BackColor = Field, ForeColor = Text1 };
            b.FlatAppearance.BorderColor = Accent;
            return b;
        }

        public InstallForm()
        {
            // an update: the app is installed already (the uninstall entry's folder) - keep its folder and choices
            string existing = Existing.Dir();
            string oldVersion = existing != null ? Existing.Version() : null;

            Text = Program.AppName + " " + Info.AppVersion + " (" + Info.Flavor + ") Setup";
            try { using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("setup.icon.ico")) if (s != null) Icon = new Icon(s); } catch { }
            FormBorderStyle = FormBorderStyle.FixedDialog;
            MaximizeBox = false; MinimizeBox = false;
            StartPosition = FormStartPosition.CenterScreen;
            ClientSize = new Size(560, 440);
            BackColor = Back; ForeColor = Text1;
            Font = new Font("Segoe UI", 9f);

            var header = new Panel { Dock = DockStyle.Top, Height = 64, BackColor = Accent };
            string head = existing != null ? "Update " + Program.AppName + " to " + Info.AppVersion : "Install " + Program.AppName + " " + Info.AppVersion;
            var title = new Label { Dock = DockStyle.Fill, ForeColor = Color.White, Font = new Font("Segoe UI", 14f, FontStyle.Bold), TextAlign = ContentAlignment.MiddleLeft, Padding = new Padding(18, 0, 0, 0), Text = head };
            header.Controls.Add(title);
            string subText = existing != null
                ? "installed: " + (oldVersion ?? "an earlier version") + " - same folder and choices as before, your settings stay"
                : Info.Comments + " - per user, no admin needed";
            var sub = new Label { Left = 18, Top = 72, Width = 524, Height = 18, ForeColor = Dim, Text = subText };

            var lbl = new Label { Left = 18, Top = 98, Width = 524, Height = 18, Text = "Install location:" };
            _path = new TextBox { Left = 18, Top = 118, Width = 430, Text = existing ?? Program.DefaultDir(), BackColor = Field, ForeColor = Text1, BorderStyle = BorderStyle.FixedSingle };
            _browse = MakeButton("Browse...", 458, 115, 84);
            _browse.Click += (s, e) => { using (var d = new FolderBrowserDialog()) { try { d.SelectedPath = _path.Text; } catch { } if (d.ShowDialog(this) == DialogResult.OK) _path.Text = Path.Combine(d.SelectedPath, Program.InstallFolderName); } };
            bool assocOn = existing == null || Assoc.IsOurs(existing);
            bool desktopOn = existing != null && File.Exists(Existing.DesktopLink()) && Uninstaller.Inside(Shortcut.TargetOf(Existing.DesktopLink()), existing);
            _assoc = new CheckBox { Left = 18, Top = 152, Width = 524, Text = "Add " + Program.AppName + " to \\"Open with\\" for " + Info.TypesText + " (your default app stays)", Checked = assocOn };
            _desktop = new CheckBox { Left = 18, Top = 176, Width = 524, Text = "Create a desktop shortcut", Checked = desktopOn };

            var rl = new Label { Left = 18, Top = 206, Width = 524, Height = 18, Text = "Requirements (optional check - installing does not depend on it):" };
            _reqs = new TextBox { Left = 18, Top = 226, Width = 524, Height = 120, Multiline = true, ReadOnly = true, ScrollBars = ScrollBars.Vertical, BackColor = Field, ForeColor = Text1, BorderStyle = BorderStyle.FixedSingle, Font = new Font("Consolas", 8.5f),
                                  Text = "Press \\"Check requirements\\" to see whether this PC can run " + Program.AppName + "." };
            _status = new Label { Left = 18, Top = 354, Width = 524, Height = 18, ForeColor = Dim, Text = "" };
            _bar = new ProgressBar { Left = 18, Top = 374, Width = 524, Height = 14, Style = ProgressBarStyle.Marquee, Visible = false, MarqueeAnimationSpeed = 30 };
            _check = MakeButton("Check requirements", 18, 400, 150);
            _install = MakeButton(existing != null ? "Update" : "Install", 380, 400, 84);
            _cancel = MakeButton("Cancel", 468, 400, 74);
            _check.Click += (s, e) => RunCheck();
            _install.Click += OnInstall;
            _cancel.Click += (s, e) => Close();

            Controls.Add(header); Controls.Add(sub);
            Controls.Add(lbl); Controls.Add(_path); Controls.Add(_browse);
            Controls.Add(_assoc); Controls.Add(_desktop);
            Controls.Add(rl); Controls.Add(_reqs);
            Controls.Add(_status); Controls.Add(_bar); Controls.Add(_check); Controls.Add(_install); Controls.Add(_cancel);
            AcceptButton = _install; CancelButton = _cancel;
            FormClosing += (s, e) => { if (_busy && e.CloseReason == CloseReason.UserClosing) e.Cancel = true; };
        }

        private void RunCheck()
        {
            _status.Text = "Checking requirements...";
            _check.Enabled = false;
            _bar.Visible = true;
            var t = new Thread(() =>
            {
                List<Req> rep = null; Exception err = null;
                try { rep = Requirements.Check(null); } catch (Exception ex) { err = ex; }
                try
                {
                    BeginInvoke((Action)(() =>
                    {
                        if (!_busy) { _bar.Visible = false; _check.Enabled = true; }
                        if (err != null) { _reqs.Text = "The check failed: " + err.Message; _status.Text = ""; return; }
                        _reqs.Text = Requirements.Format(rep);
                        int code = Requirements.ExitCode(rep);
                        _status.Text = code == 0 ? "Everything needed is present."
                                     : code == 2 ? "This package's programs cannot run on this PC - see above. Installing is still allowed."
                                     : "Something is missing - see above. Installing is still allowed.";
                    }));
                }
                catch { }
            }) { IsBackground = true };
            t.Start();
        }

        private void OnInstall(object sender, EventArgs e)
        {
            string dir = (_path.Text ?? "").Trim();
            if (string.IsNullOrEmpty(dir)) { MessageBox.Show(this, "Choose an install location."); return; }
            string refused = SafeTarget.Problem(dir);
            if (refused != null) { MessageBox.Show(this, refused, "Setup", MessageBoxButtons.OK, MessageBoxIcon.Warning); return; }
            string busy;
            while ((busy = InUse.Check(dir)) != null)
                if (MessageBox.Show(this, busy + "\\n\\nClose all its windows, then press Retry.", "Setup", MessageBoxButtons.RetryCancel, MessageBoxIcon.Warning) != DialogResult.Retry) return;
            var opt = new Options { Assoc = _assoc.Checked, Desktop = _desktop.Checked };
            SetBusy(true);
            var t = new Thread(() =>
            {
                Exception err = null;
                try { Installer.Install(dir, opt, msg => { try { BeginInvoke((Action)(() => _status.Text = msg)); } catch { } }); }
                catch (Exception ex) { err = ex; }
                try { BeginInvoke((Action)(() => Finished(dir, err))); } catch { }
            }) { IsBackground = true };
            t.Start();
        }

        private void Finished(string dir, Exception err)
        {
            SetBusy(false);
            if (err != null)
            {
                MessageBox.Show(this, "Install failed:\\n\\n" + err.Message, "Setup", MessageBoxButtons.OK, MessageBoxIcon.Error);
                return;
            }
            if (MessageBox.Show(this, Program.AppName + " was installed.\\n\\nOpen " + Program.AppName + " now?", "Setup",
                MessageBoxButtons.YesNo, MessageBoxIcon.Information) == DialogResult.Yes)
                try { Process.Start(Path.Combine(dir, Program.ExeName)); } catch { }
            Close();
        }

        private void SetBusy(bool busy)
        {
            _busy = busy;
            _install.Enabled = _cancel.Enabled = _browse.Enabled = _path.Enabled = _check.Enabled = !busy;
            _assoc.Enabled = _desktop.Enabled = !busy;
            _bar.Visible = busy;
        }
    }
}
'''
i = s.index('    /// <summary>The install wizard')
s = s[:i] + ASSOC + FORM
for word in ('MDM', 'mdm-rt', 'Colour', 'Browser.', 'Startup.', 'HostExe', 'nmhost', 'Kodi'):
    assert not any(word in l for l in s.split(chr(10)) if not l.lstrip().startswith('//')), word
open(dst, 'w', encoding='utf-8', newline='\r\n').write(s)
print('Setup.cs written: %d lines' % s.count('\n'))
