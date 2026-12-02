// =============================================================================
//  Craft RT installer (Setup.cs) for PdfCraft RT and PhotoCraft RT - made by rt\installer\make-setup-cs.py from
//  MDM RT's (hamed7ir/mdm-rt), itself from 7-Zip RT's and Venetium's installers.
//
//  AnyCPU MSIL on .NET Framework 4.0 (Client Profile assemblies only), so ONE exe runs on Windows RT 8.1 (its in-box
//  .NET 4.5.1), on Windows 10 ARM32 and on x86/x64 Windows. Per user: %LocalAppData%\Programs\<app>, no admin.
//  The payload is embedded as gzip resources ("payload/<file>.gz") listed with SHA-256 in payload.list. The app's
//  name, programs and file types come from SetupInfo.cs (build-installer.ps1).
//
//  What it sets up, all under HKEY_CURRENT_USER: Start menu shortcut, optional desktop shortcut, optional "Open
//  with" entries (Software\Classes\Applications\<exe>, a ProgID in each type's OpenWithProgids: the user's default
//  app stays), the uninstall entry, Software\<app>\Path. An existing install (the uninstall entry's folder) is
//  found and offered as an update with its current choices. Uninstall removes all of that again; the settings
//  (%APPDATA%\<app>) and the user's documents stay.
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
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Windows.Forms;
using Microsoft.Win32;

namespace CraftRtSetup
{
    internal static class Program
    {
        internal const string AppName = Info.AppName;
        internal const string InstallFolderName = Info.AppName;
        internal const string UninstallKey = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\" + Info.AppName;
        internal const string AppKey = @"Software\" + Info.AppName;
        internal const string ShortcutDesc = Info.ShortcutDesc;
        internal const string Publisher = "Hamed Ghorbani";
        internal const string ExeName = Info.ExeName;
        internal static readonly string[] ProcessNames = Info.ProcessNames;   // Process.GetProcessesByName

        [STAThread]
        private static int Main(string[] args)
        {
            bool quiet = Array.Exists(args, a => Eq(a, "--silent"));
            try
            {
                string a0 = args.Length >= 1 ? args[0] : "";
                if (Eq(a0, "--uninstall"))
                {
                    string dir = args.Length >= 2 && !args[1].StartsWith("--") ? args[1].Trim().Trim('"') : Path.GetDirectoryName(Application.ExecutablePath);
                    if (quiet)
                    {
                        if (InUse.Check(dir) != null) return 4;
                        if (!SafeTarget.IsInstalledCopy(dir)) return 5;
                        return Uninstaller.Run(dir) ? 0 : 1;
                    }
                    Application.EnableVisualStyles();
                    Application.SetCompatibleTextRenderingDefault(false);
                    return UninstallWithUi(dir, false);
                }
                if (Eq(a0, "--check"))
                {
                    var rep = Requirements.Check(null);
                    string text = Requirements.Format(rep);
                    if (args.Length >= 2) File.WriteAllText(args[1], text, Encoding.UTF8);
                    else MessageBox.Show(text, AppName + " " + Info.AppVersion + " (" + Info.Flavor + ") - requirements");
                    return Requirements.ExitCode(rep);
                }
                if (Eq(a0, "--silent"))
                {
                    string dir = DefaultDir();
                    var opt = new Options { Desktop = false, Assoc = true };
                    bool keep = false, relaunch = false;
                    for (int i = 1; i < args.Length; i++)
                    {
                        if (Eq(args[i], "--no-assoc")) opt.Assoc = false;
                        else if (Eq(args[i], "--desktop")) opt.Desktop = true;
                        else if (Eq(args[i], "--keep")) keep = true;          // the choices the installed copy has
                        else if (Eq(args[i], "--relaunch")) relaunch = true;  // an in-app update: wait, then start it
                        else if (args[i].StartsWith("-") || args[i].StartsWith("/")) return 2;
                        else dir = args[i].Trim().Trim('"');
                    }
                    if (SafeTarget.Problem(dir) != null) return 5;
                    if (keep && SafeTarget.IsInstalledCopy(dir))
                    {
                        opt.Assoc = Assoc.IsOurs(dir);
                        opt.Desktop = File.Exists(Existing.DesktopLink()) && Uninstaller.Inside(Shortcut.TargetOf(Existing.DesktopLink()), dir);
                    }
                    // the app closes itself after starting this: give it a minute to be gone
                    for (int w = 0; relaunch && w < 120 && InUse.Check(dir) != null; w++) Thread.Sleep(500);
                    if (InUse.Check(dir) != null) return 4;
                    Installer.Install(dir, opt, null);
                    if (relaunch)
                        try { Process.Start(new ProcessStartInfo(Path.Combine(dir, ExeName), "/updated") { WorkingDirectory = dir }); } catch { }
                    return 0;
                }

                Application.EnableVisualStyles();
                Application.SetCompatibleTextRenderingDefault(false);
                if (Eq(Path.GetFileNameWithoutExtension(Application.ExecutablePath), "uninstall"))
                    return UninstallWithUi(Path.GetDirectoryName(Application.ExecutablePath), true);
                if (a0.Length > 0 && !Eq(a0, "--update")) return 2;
                Application.Run(new InstallForm());
                return 0;
            }
            catch (Exception ex)
            {
                if (quiet) { try { Console.Error.WriteLine(ex.ToString()); } catch { } return 1; }
                try { MessageBox.Show(ex.ToString(), AppName + " Setup - error", MessageBoxButtons.OK, MessageBoxIcon.Error); } catch { }
                return 1;
            }
        }

        private static int UninstallWithUi(string dir, bool confirm)
        {
            if (confirm && MessageBox.Show("Remove " + AppName + " from this computer?\n\nIts files, Start menu shortcut and \"Open with\" entries are removed. " +
                    Info.DataNote,
                    "Uninstall " + AppName, MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes) return 0;
            string busy;
            while ((busy = InUse.Check(dir)) != null)
                if (MessageBox.Show(busy + "\n\nClose all its windows then press Retry.", "Uninstall " + AppName,
                    MessageBoxButtons.RetryCancel, MessageBoxIcon.Warning) != DialogResult.Retry) return 4;
            if (!SafeTarget.IsInstalledCopy(dir))
            {
                MessageBox.Show(dir + "\n\ndoesn't look like an installed " + AppName + " (no " + ExeName + " and uninstall.exe in it), so nothing was removed.",
                    "Uninstall " + AppName, MessageBoxButtons.OK, MessageBoxIcon.Warning);
                return 5;
            }
            Uninstaller.Run(dir);
            return 0;
        }

        internal static bool Eq(string a, string b) { return string.Equals(a, b, StringComparison.OrdinalIgnoreCase); }

        internal static string DefaultDir()
        {
            string p = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            return Path.Combine(Path.Combine(p, "Programs"), InstallFolderName);
        }

        internal static string StartMenuFolder()
        {
            return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), AppName);
        }
    }

    internal sealed class Options
    {
        public bool Desktop, Assoc = true;
    }

    /// <summary>The copy of the app this user has installed already (the uninstall entry's folder), for an update.</summary>
    internal static class Existing
    {
        internal static string Dir()
        {
            try
            {
                using (var k = Registry.CurrentUser.OpenSubKey(Program.UninstallKey))
                {
                    string loc = k != null ? k.GetValue("InstallLocation") as string : null;
                    if (!string.IsNullOrEmpty(loc) && SafeTarget.IsInstalledCopy(loc)) return loc.TrimEnd('\\');
                }
            }
            catch { }
            return null;
        }

        internal static string Version()
        {
            try { using (var k = Registry.CurrentUser.OpenSubKey(Program.UninstallKey)) return k != null ? k.GetValue("DisplayVersion") as string : null; }
            catch { return null; }
        }

        internal static string DesktopLink()
        {
            return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), Program.AppName + ".lnk");
        }
    }

    // -- payload: embedded gzip resources + payload.list (sha256 <TAB> size <TAB> relative name) -----------------
    internal sealed class PayloadFile
    {
        public string Name, Sha256;
        public long Size;
    }

    internal static class Payload
    {
        internal static List<PayloadFile> List()
        {
            var list = new List<PayloadFile>();
            using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("payload.list"))
            {
                if (s == null) throw new InvalidDataException("This Setup has no payload.list - it was not built by build-installer.ps1.");
                using (var r = new StreamReader(s, Encoding.UTF8))
                {
                    string line;
                    while ((line = r.ReadLine()) != null)
                    {
                        var f = line.Split('\t');
                        if (f.Length != 3) continue;
                        list.Add(new PayloadFile { Sha256 = f[0], Size = long.Parse(f[1]), Name = f[2] });
                    }
                }
            }
            return list;
        }

        internal static Stream Open(PayloadFile f)
        {
            var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("payload/" + f.Name.Replace('\\', '/') + ".gz");
            if (s == null) throw new InvalidDataException("Payload resource missing: " + f.Name);
            return new GZipStream(s, CompressionMode.Decompress);
        }

        internal static byte[] ReadAll(PayloadFile f)
        {
            using (var s = Open(f))
            using (var m = new MemoryStream())
            {
                Copy(s, m);
                return m.ToArray();
            }
        }

        internal static void Copy(Stream from, Stream to)
        {
            var buf = new byte[81920];
            int n;
            while ((n = from.Read(buf, 0, buf.Length)) > 0) to.Write(buf, 0, n);
        }

        internal static string Hex(byte[] h)
        {
            var sb = new StringBuilder(h.Length * 2);
            foreach (var b in h) sb.Append(b.ToString("x2"));
            return sb.ToString();
        }
    }

    // -- requirements (from Venetium's installer) -------------------------------------------------------------
    internal enum Level { Ok, Warn, Missing, Blocked }

    internal sealed class Req
    {
        public Level Level;
        public string Text, Fix, Url;
    }

    internal static class Requirements
    {
        internal const ushort X86 = 0x14c, X64 = 0x8664, ArmNt = 0x1c4, Arm = 0x1c0, Arm64 = 0xaa64;

        [StructLayout(LayoutKind.Sequential)]
        private struct OSVERSIONINFOEX
        {
            public int dwOSVersionInfoSize, dwMajorVersion, dwMinorVersion, dwBuildNumber, dwPlatformId;
            [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 128)] public string szCSDVersion;
            public ushort wServicePackMajor, wServicePackMinor, wSuiteMask;
            public byte wProductType, wReserved;
        }
        [DllImport("ntdll.dll")] private static extern int RtlGetVersion(ref OSVERSIONINFOEX v);

        internal static Version OsVersion()
        {
            try
            {
                var v = new OSVERSIONINFOEX { dwOSVersionInfoSize = Marshal.SizeOf(typeof(OSVERSIONINFOEX)) };
                if (RtlGetVersion(ref v) == 0) return new Version(v.dwMajorVersion, v.dwMinorVersion, v.dwBuildNumber);
            }
            catch { }
            return Environment.OSVersion.Version;
        }

        internal static string OsArch()
        {
            return (Environment.GetEnvironmentVariable("PROCESSOR_ARCHITEW6432")
                    ?? Environment.GetEnvironmentVariable("PROCESSOR_ARCHITECTURE") ?? "").ToUpperInvariant();
        }

        internal static string MachineName(ushort m)
        {
            switch (m)
            {
                case X86: return "x86";
                case X64: return "x64";
                case ArmNt: case Arm: return "ARM32";
                case Arm64: return "ARM64";
                default: return "machine 0x" + m.ToString("X");
            }
        }

        private static string OsArchName(string a)
        {
            switch (a) { case "AMD64": return "x64"; case "X86": return "x86"; case "ARM": return "ARM32"; case "ARM64": return "ARM64"; default: return a; }
        }

        internal static string CannotRun(ushort m, string os, Version ver)
        {
            switch (m)
            {
                case X86: return os == "ARM" ? "ARM32 Windows cannot run x86 programs" : null;
                case X64:
                    if (os == "AMD64") return null;
                    if (os == "ARM64") return ver.Build >= 22000 ? null : "Windows 10 on ARM64 cannot run x64 programs (Windows 11 can)";
                    return OsArchName(os) + " Windows cannot run x64 programs";
                case ArmNt: case Arm:
                    if (os == "ARM") return null;
                    if (os == "ARM64") return ver.Build >= 26100 ? "Windows 11 24H2 and later no longer run 32-bit ARM programs" : null;
                    return OsArchName(os) + " Windows cannot run ARM32 programs";
                case Arm64: return os == "ARM64" ? null : OsArchName(os) + " Windows cannot run ARM64 programs";
                default: return "unknown machine type 0x" + m.ToString("X");
            }
        }

        internal static string SystemDirFor(ushort m, string os)
        {
            string win = Environment.GetFolderPath(Environment.SpecialFolder.Windows);
            string native = Path.Combine(win, Environment.Is64BitOperatingSystem && !Environment.Is64BitProcess ? "Sysnative" : "System32");
            switch (m)
            {
                case X86: return os == "X86" ? native : Path.Combine(win, "SysWOW64");
                case ArmNt: case Arm: return os == "ARM" ? native : Path.Combine(win, "SysArm32");
                default: return native;
            }
        }

        internal static bool ParsePe(byte[] b, out ushort machine, out List<string> imports)
        {
            machine = 0; imports = new List<string>();
            try
            {
                if (b.Length < 0x40 || b[0] != 'M' || b[1] != 'Z') return false;
                int pe = BitConverter.ToInt32(b, 0x3C);
                if (pe < 0 || pe + 24 > b.Length || b[pe] != 'P' || b[pe + 1] != 'E' || b[pe + 2] != 0 || b[pe + 3] != 0) return false;
                machine = BitConverter.ToUInt16(b, pe + 4);
                int nsec = BitConverter.ToUInt16(b, pe + 6);
                int optSize = BitConverter.ToUInt16(b, pe + 20);
                int opt = pe + 24;
                bool plus = BitConverter.ToUInt16(b, opt) == 0x20b;
                int numDirs = BitConverter.ToInt32(b, opt + (plus ? 108 : 92));
                if (numDirs < 2) return true;
                uint impRva = BitConverter.ToUInt32(b, opt + (plus ? 112 : 96) + 8);
                if (impRva == 0) return true;
                int secs = opt + optSize;
                Func<uint, int> off = rva =>
                {
                    for (int i = 0; i < nsec; i++)
                    {
                        int s = secs + 40 * i;
                        uint vs = BitConverter.ToUInt32(b, s + 8), va = BitConverter.ToUInt32(b, s + 12);
                        uint raw = BitConverter.ToUInt32(b, s + 16), ptr = BitConverter.ToUInt32(b, s + 20);
                        uint size = Math.Max(vs, raw);
                        if (rva >= va && rva < va + size) return (int)(rva - va + ptr);
                    }
                    return -1;
                };
                for (int d = off(impRva); d >= 0 && d + 20 <= b.Length && imports.Count < 1024; d += 20)
                {
                    uint nameRva = BitConverter.ToUInt32(b, d + 12), first = BitConverter.ToUInt32(b, d + 16);
                    if (nameRva == 0 && first == 0) break;
                    int n = off(nameRva);
                    if (n < 0) break;
                    int e = n;
                    while (e < b.Length && b[e] != 0) e++;
                    imports.Add(Encoding.ASCII.GetString(b, n, e - n));
                }
                return true;
            }
            catch { return true; }
        }

        internal static List<Req> Check(Func<string, bool> exists)
        {
            if (exists == null) exists = File.Exists;
            var reqs = new List<Req>();
            string os = OsArch();
            Version ver = OsVersion();
            reqs.Add(new Req { Level = Level.Ok, Text = "Windows " + ver + " on " + OsArchName(os) + "; this package: " + Info.Flavor });
            var names = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            var files = Payload.List();
            foreach (var f in files) names.Add(Path.GetFileName(f.Name));
            var blocked = new List<string>();
            var missing = new SortedDictionary<string, List<string>>(StringComparer.OrdinalIgnoreCase);
            foreach (var f in files)
            {
                string ext = Path.GetExtension(f.Name).ToLowerInvariant();
                if (ext != ".exe" && ext != ".dll") continue;
                ushort m; List<string> imps;
                if (!ParsePe(Payload.ReadAll(f), out m, out imps)) continue;
                if (imps.Count == 1 && Program.Eq(imps[0], "mscoree.dll")) continue;   // MSIL
                string why = CannotRun(m, os, ver);
                if (why != null) { blocked.Add(Path.GetFileName(f.Name) + " (" + MachineName(m) + "): " + why); continue; }
                foreach (var dll in imps)
                {
                    if (names.Contains(dll)) continue;
                    if (dll.StartsWith("api-ms-", StringComparison.OrdinalIgnoreCase) || dll.StartsWith("ext-ms-", StringComparison.OrdinalIgnoreCase)) continue;
                    if (exists(Path.Combine(SystemDirFor(m, os), dll))) continue;
                    List<string> users;
                    if (!missing.TryGetValue(dll, out users)) missing[dll] = users = new List<string>();
                    if (!users.Contains(Path.GetFileName(f.Name))) users.Add(Path.GetFileName(f.Name));
                }
            }
            if (blocked.Count > 0)
                reqs.Add(new Req
                {
                    Level = Level.Blocked,
                    Text = "This package's programs cannot run on this PC:\n    " + string.Join("\n    ", blocked.ToArray()),
                    Fix = "Use the " + Program.AppName + " package for this PC's processor."
                });
            foreach (var kv in missing)
                reqs.Add(new Req { Level = Level.Missing, Text = "Windows component " + kv.Key + " is missing - needed by " + string.Join(", ", kv.Value.ToArray()), Fix = "This Windows edition lacks it; the program that needs it will not start" });
            if (blocked.Count == 0 && missing.Count == 0)
                reqs.Add(new Req { Level = Level.Ok, Text = "Windows components the programs use: all present (static C runtime, no redistributable needed)" });
            if (names.Contains("libGLESv2.dll"))
            {
                string sys = SystemDirFor(ArmNt, os);
                bool d3d9 = exists(Path.Combine(sys, "d3d9.dll")), d3d11 = exists(Path.Combine(sys, "d3d11.dll"));
                reqs.Add(d3d9 || d3d11
                    ? new Req { Level = Level.Ok, Text = "Drawing: OpenGL ES through ANGLE on Direct3D " + (d3d11 ? "11" : "") + (d3d9 && d3d11 ? " / " : "") + (d3d9 ? "9" : "") + " (the graphics chip's driver)" }
                    : new Req { Level = Level.Missing, Text = "Neither Direct3D 9 nor Direct3D 11 is installed: " + Program.AppName + "'s window cannot be drawn" });
            }
            return reqs;
        }

        internal static int ExitCode(List<Req> reqs)
        {
            int code = 0;
            foreach (var r in reqs)
            {
                if (r.Level == Level.Blocked) return 2;
                if (r.Level == Level.Missing || r.Level == Level.Warn) code = 3;
            }
            return code;
        }

        internal static string Tag(Level l)
        {
            switch (l) { case Level.Ok: return "[ OK ]"; case Level.Warn: return "[WARN]"; case Level.Missing: return "[MISSING]"; default: return "[CANNOT RUN]"; }
        }

        internal static string Format(List<Req> reqs)
        {
            var sb = new StringBuilder();
            foreach (var r in reqs)
            {
                sb.Append(Tag(r.Level)).Append(' ').Append(r.Text.Replace("\n", "\r\n")).Append("\r\n");
                if (r.Fix != null) sb.Append("      -> ").Append(r.Fix).Append("\r\n");
                if (r.Url != null) sb.Append("      ").Append(r.Url).Append("\r\n");
            }
            return sb.ToString();
        }
    }

    // -- files in use: the app running from the install folder -----------------------------------
    internal static class InUse
    {
        [DllImport("kernel32.dll", SetLastError = true)] private static extern IntPtr OpenProcess(int access, bool inherit, int pid);
        [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
        private static extern bool QueryFullProcessImageName(IntPtr h, int flags, StringBuilder name, ref int size);
        [DllImport("kernel32.dll")] private static extern bool CloseHandle(IntPtr h);
        private const int PROCESS_QUERY_LIMITED_INFORMATION = 0x1000;

        private static string ImagePath(Process p)
        {
            IntPtr h = IntPtr.Zero;
            try
            {
                h = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, false, p.Id);
                if (h == IntPtr.Zero) return null;
                var sb = new StringBuilder(1024); int n = sb.Capacity;
                return QueryFullProcessImageName(h, 0, sb, ref n) ? sb.ToString() : null;
            }
            catch { return null; }
            finally { if (h != IntPtr.Zero) CloseHandle(h); }
        }

        /// <summary>Null when nothing of the app runs from <paramref name="dir"/>, else a sentence saying what does.
        /// They are the user's to close; nothing is ever killed.</summary>
        internal static string Check(string dir)
        {
            if (!Directory.Exists(dir)) return null;
            string full;
            try { full = Path.GetFullPath(dir).TrimEnd('\\') + "\\"; } catch { return null; }
            foreach (var name in Info.Exes)
            {
                string exe = Path.Combine(full, name);
                if (!File.Exists(exe)) continue;
                try { using (new FileStream(exe, FileMode.Open, FileAccess.ReadWrite, FileShare.Read)) { } }
                catch (IOException ex) when (!(ex is FileNotFoundException) && !(ex is DirectoryNotFoundException))
                { return Program.AppName + " (" + name + ") is running from " + dir + "."; }
                catch { }
            }
            foreach (var pn in Program.ProcessNames)
                foreach (var p in Process.GetProcessesByName(pn))
                {
                    try
                    {
                        if (p.Id == Process.GetCurrentProcess().Id) continue;
                        string img = ImagePath(p);
                        if (img != null && img.StartsWith(full, StringComparison.OrdinalIgnoreCase))
                            return Program.AppName + " (" + Path.GetFileName(img) + ") is running from " + dir + ".";
                    }
                    finally { p.Dispose(); }
                }
            return null;
        }
    }

    /// <summary>Where Setup may write and what it may delete (Venetium's folder guard, CS-Ray review finding #1/#2).</summary>
    internal static class SafeTarget
    {
        internal static string Problem(string dir)
        {
            string full;
            try { full = Path.GetFullPath((dir ?? "").Trim()).TrimEnd('\\'); }
            catch (Exception ex) { return "Not a usable folder: " + ex.Message; }
            if (full.Length == 0) return "Choose an install folder.";
            if (full.IndexOfAny(new[] { '%', '^', '&' }) >= 0) return "The folder name can't contain %, ^ or &.";   // the clean-up command is cmd
            string root = (Path.GetPathRoot(full) ?? "").TrimEnd('\\');
            if (root.Length == 0 || root.Equals(full, StringComparison.OrdinalIgnoreCase)) return "Choose a folder for " + Program.AppName + ", not a whole drive.";
            foreach (var f in Protected())
                if (f.Equals(full, StringComparison.OrdinalIgnoreCase))
                    return full + " is a system or personal folder. Choose a folder of its own, e.g. " + Path.Combine(full, Program.InstallFolderName) + ".";
            if (!Directory.Exists(full) || IsEmpty(full) || IsInstalledCopy(full)) return null;
            return full + " already holds other files. Choose an empty folder, or the folder " + Program.AppName + " is installed in.";
        }

        internal static bool IsInstalledCopy(string dir)
        {
            try { return File.Exists(Path.Combine(dir, "uninstall.exe")) && File.Exists(Path.Combine(dir, Program.ExeName)); }
            catch { return false; }
        }

        private static bool IsEmpty(string dir)
        {
            try { using (var e = Directory.EnumerateFileSystemEntries(dir).GetEnumerator()) return !e.MoveNext(); }
            catch { return false; }
        }

        private static IEnumerable<string> Protected()
        {
            var sf = new[]
            {
                Environment.SpecialFolder.Windows, Environment.SpecialFolder.System, Environment.SpecialFolder.ProgramFiles,
                Environment.SpecialFolder.ProgramFilesX86, Environment.SpecialFolder.UserProfile, Environment.SpecialFolder.DesktopDirectory,
                Environment.SpecialFolder.MyDocuments, Environment.SpecialFolder.MyMusic, Environment.SpecialFolder.MyPictures,
                Environment.SpecialFolder.MyVideos, Environment.SpecialFolder.ApplicationData, Environment.SpecialFolder.LocalApplicationData,
                Environment.SpecialFolder.CommonApplicationData, Environment.SpecialFolder.Programs, Environment.SpecialFolder.StartMenu,
                Environment.SpecialFolder.Startup, Environment.SpecialFolder.Favorites,
            };
            var list = new List<string>();
            foreach (var f in sf)
            {
                try { string p = Environment.GetFolderPath(f); if (!string.IsNullOrEmpty(p)) list.Add(Path.GetFullPath(p).TrimEnd('\\')); } catch { }
            }
            try
            {
                string profile = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
                if (!string.IsNullOrEmpty(profile)) list.Add(Path.Combine(profile, "Downloads"));
                string local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
                if (!string.IsNullOrEmpty(local)) list.Add(Path.Combine(local, "Programs"));
            }
            catch { }
            return list;
        }
    }

    // -- registry helpers (HKCU only) -------------------------------------------------------------------------
    internal static class Reg
    {
        internal static string Get(string key, string name)
        {
            try { using (var k = Registry.CurrentUser.OpenSubKey(key)) return k != null ? k.GetValue(name) as string : null; }
            catch { return null; }
        }

        internal static void DeleteValue(string key, string name)
        {
            try { using (var k = Registry.CurrentUser.OpenSubKey(key, true)) if (k != null) k.DeleteValue(name, false); }
            catch { }
        }

        internal static void DeleteTree(string key)
        {
            try { Registry.CurrentUser.DeleteSubKeyTree(key, false); } catch { }
        }
    }

    internal static class Locked
    {
        private const string RunOnce = @"Software\Microsoft\Windows\CurrentVersion\RunOnce";
        private const string ValueName = Info.AppName + " clean-up";

        /// <summary>Deletes <paramref name="path"/>; when it is in use, renames it to *.rtold beside it and asks
        /// Windows to delete it at the next sign-in. False when it could neither be deleted nor renamed.</summary>
        internal static bool DeleteOrRetire(string path)
        {
            if (!File.Exists(path)) return true;
            try { File.Delete(path); return true; }
            catch (IOException) { }
            catch (UnauthorizedAccessException) { }
            try
            {
                string old = path + "." + DateTime.UtcNow.Ticks.ToString("x") + ".rtold";
                File.Move(path, old);
                ScheduleCleanup(Path.GetDirectoryName(path));
                return true;
            }
            catch { return false; }
        }

        internal static void ScheduleCleanup(string dir)
        {
            try
            {
                using (var k = Registry.CurrentUser.CreateSubKey(RunOnce))
                    k.SetValue(ValueName, "cmd.exe /c del /f /q \"" + Path.Combine(dir, "*.rtold") + "\" & rmdir \"" + dir + "\"");
            }
            catch { }
        }

        /// <summary>Old *.rtold files of an earlier upgrade that can go now.</summary>
        internal static void CleanOld(string dir)
        {
            try { foreach (var f in Directory.GetFiles(dir, "*.rtold", SearchOption.AllDirectories)) try { File.Delete(f); } catch { } } catch { }
        }
    }

    internal static class Installer
    {
        internal static void Install(string targetDir, Options opt, Action<string> progress)
        {
            Report(progress, "Preparing...");
            string refused = SafeTarget.Problem(targetDir);
            if (refused != null) throw new InvalidOperationException(refused);
            targetDir = Path.GetFullPath(targetDir.Trim()).TrimEnd('\\');
            var files = Payload.List();
            if (!files.Exists(f => Program.Eq(f.Name, Program.ExeName))) throw new InvalidDataException("This Setup carries no " + Program.ExeName + ".");

            // PASS 1 - verify the whole package before touching the folder
            Report(progress, "Checking the package...");
            using (var sha = SHA256.Create())
                foreach (var f in files)
                {
                    byte[] h;
                    using (var src = Payload.Open(f)) h = sha.ComputeHash(src);
                    if (!string.Equals(Payload.Hex(h), f.Sha256, StringComparison.OrdinalIgnoreCase))
                        throw new InvalidDataException(f.Name + " in this Setup is damaged (SHA-256 " + Payload.Hex(h) + ", expected " + f.Sha256 + "). Download Setup again.");
                }

            // PASS 2 - each file as <name>.new, verified, then swapped in. A file in use is renamed to *.rtold and
            // removed at the next sign-in.
            Directory.CreateDirectory(targetDir);
            Locked.CleanOld(targetDir);
            int i = 0;
            using (var sha = SHA256.Create())
                foreach (var f in files)
                {
                    Report(progress, "Installing " + (++i) + " of " + files.Count + ": " + f.Name);
                    string dest = Path.Combine(targetDir, f.Name);
                    string d = Path.GetDirectoryName(dest);
                    if (!string.IsNullOrEmpty(d)) Directory.CreateDirectory(d);
                    string tmp = dest + ".new";
                    try
                    {
                        byte[] h;
                        using (var src = Payload.Open(f))
                        using (var os = new FileStream(tmp, FileMode.Create, FileAccess.Write, FileShare.None))
                        using (var cs = new CryptoStream(os, sha, CryptoStreamMode.Write))
                        {
                            Payload.Copy(src, cs);
                            cs.FlushFinalBlock();
                            h = sha.Hash;
                        }
                        sha.Initialize();
                        if (!string.Equals(Payload.Hex(h), f.Sha256, StringComparison.OrdinalIgnoreCase))
                            throw new InvalidDataException(f.Name + " did not extract intact (SHA-256 " + Payload.Hex(h) + ", expected " + f.Sha256 + ").");
                        if (!Locked.DeleteOrRetire(dest))
                            throw new IOException(dest + " is in use and cannot be replaced. Close the program that uses it, then try again.");
                        File.Move(tmp, dest);
                    }
                    catch
                    {
                        try { if (File.Exists(tmp)) File.Delete(tmp); } catch { }
                        throw;
                    }
                }

            string exe = Path.Combine(targetDir, Program.ExeName);
            string uninst = Path.Combine(targetDir, "uninstall.exe");

            Report(progress, "Creating shortcuts...");
            File.Copy(Application.ExecutablePath, uninst, true);
            string menu = Program.StartMenuFolder();
            Directory.CreateDirectory(menu);
            Shortcut.Create(Path.Combine(menu, Program.AppName + ".lnk"), exe, null, targetDir, exe, 0, Program.ShortcutDesc);
            string desktopLnk = Existing.DesktopLink();
            if (opt.Desktop) Shortcut.Create(desktopLnk, exe, null, targetDir, exe, 0, Program.ShortcutDesc);
            else Uninstaller.RemoveShortcutIfOurs(desktopLnk, targetDir);   // an update without the desktop shortcut

            Report(progress, "Registering...");
            using (var k = Registry.CurrentUser.CreateSubKey(Program.AppKey)) k.SetValue("Path", targetDir + "\\");
            if (opt.Assoc) Assoc.Register(targetDir);
            else Assoc.RemoveIfOurs(targetDir);
            RegisterUninstall(targetDir, exe, uninst);
            Report(progress, "Done.");
        }

        private static void RegisterUninstall(string dir, string displayIcon, string uninst)
        {
            try
            {
                using (var k = Registry.CurrentUser.CreateSubKey(Program.UninstallKey))
                {
                    if (k == null) return;
                    k.SetValue("DisplayName", Program.AppName);
                    k.SetValue("DisplayVersion", Info.AppVersion);
                    k.SetValue("Publisher", Program.Publisher);
                    k.SetValue("Comments", Info.Comments + "; " + Info.Flavor + " package");
                    k.SetValue("URLInfoAbout", Info.Url);
                    k.SetValue("DisplayIcon", displayIcon);
                    k.SetValue("InstallLocation", dir);
                    k.SetValue("UninstallString", "\"" + uninst + "\" --uninstall \"" + dir + "\"");
                    k.SetValue("QuietUninstallString", "\"" + uninst + "\" --uninstall \"" + dir + "\" --silent");
                    k.SetValue("NoModify", 1, RegistryValueKind.DWord);
                    k.SetValue("NoRepair", 1, RegistryValueKind.DWord);
                    try { k.SetValue("EstimatedSize", (int)DirSizeKB(dir), RegistryValueKind.DWord); } catch { }
                }
            }
            catch { }
        }

        private static long DirSizeKB(string dir)
        {
            long total = 0;
            foreach (var f in Directory.GetFiles(dir, "*", SearchOption.AllDirectories))
                try { total += new FileInfo(f).Length; } catch { }
            return total / 1024;
        }

        private static void Report(Action<string> p, string s) { if (p != null) p(s); }
    }

    /// <summary>The files Setup owns in an install folder: the payload's, uninstall.exe, and *.new / *.rtold leftovers.</summary>
    internal static class Owned
    {
        internal static void RemoveAll(string dir, List<PayloadFile> files)
        {
            foreach (var f in files)
            {
                Locked.DeleteOrRetire(Path.Combine(dir, f.Name));
                Del(Path.Combine(dir, f.Name + ".new"));
            }
            Locked.CleanOld(dir);
            RemoveEmptySubdirs(dir, files);
        }

        private static void RemoveEmptySubdirs(string dir, List<PayloadFile> files)
        {
            string root;
            try { root = Path.GetFullPath(dir).TrimEnd('\\'); } catch { return; }
            var subs = new List<string>();
            foreach (var f in files)
            {
                string d;
                try { d = Path.GetFullPath(Path.GetDirectoryName(Path.Combine(root, f.Name))).TrimEnd('\\'); } catch { continue; }
                while (!string.IsNullOrEmpty(d) && !d.Equals(root, StringComparison.OrdinalIgnoreCase) &&
                       d.StartsWith(root + "\\", StringComparison.OrdinalIgnoreCase))
                {
                    if (!subs.Exists(s => s.Equals(d, StringComparison.OrdinalIgnoreCase))) subs.Add(d);
                    try { d = Path.GetDirectoryName(d).TrimEnd('\\'); } catch { break; }
                }
            }
            subs.Sort((a, b) => b.Length.CompareTo(a.Length));
            foreach (var sub in subs) { try { Directory.Delete(sub, false); } catch { } }
        }

        private static void Del(string f) { try { if (File.Exists(f)) File.Delete(f); } catch { } }
    }

    internal static class Uninstaller
    {
        internal static bool Run(string dir)
        {
            if (!SafeTarget.IsInstalledCopy(dir)) return false;
            // only what points INTO this folder: another copy may own the same names
            Assoc.RemoveIfOurs(dir);
            string menu = Program.StartMenuFolder();
            RemoveShortcutIfOurs(Path.Combine(menu, Program.AppName + ".lnk"), dir);
            try { Directory.Delete(menu, false); } catch { }   // only if empty now
            RemoveShortcutIfOurs(Existing.DesktopLink(), dir);
            string path = Reg.Get(Program.AppKey, "Path");
            if (path == null || Inside(path, dir))
                Reg.DeleteTree(Program.AppKey);   // Path
            RemoveUninstallKeyIfOurs(dir);
            Owned.RemoveAll(dir, Payload.List());
            SelfDeleteDir(dir);
            return true;
        }

        internal static bool Inside(string path, string dir)
        {
            if (string.IsNullOrEmpty(path) || string.IsNullOrEmpty(dir)) return false;
            try
            {
                string d = Path.GetFullPath(dir).TrimEnd('\\');
                string p = Path.GetFullPath(path.Trim().Trim('"')).TrimEnd('\\');
                return p.Equals(d, StringComparison.OrdinalIgnoreCase) || p.StartsWith(d + "\\", StringComparison.OrdinalIgnoreCase);
            }
            catch { return false; }
        }

        internal static void RemoveShortcutIfOurs(string lnk, string dir)
        {
            try { if (File.Exists(lnk) && Inside(Shortcut.TargetOf(lnk), dir)) File.Delete(lnk); } catch { }
        }

        private static void RemoveUninstallKeyIfOurs(string dir)
        {
            try
            {
                string loc;
                using (var k = Registry.CurrentUser.OpenSubKey(Program.UninstallKey))
                    loc = k != null ? k.GetValue("InstallLocation") as string : null;
                if (Inside(loc, dir) && Inside(dir, loc)) Registry.CurrentUser.DeleteSubKeyTree(Program.UninstallKey);
            }
            catch { }
        }

        private static void SelfDeleteDir(string dir)
        {
            try
            {
                // uninstall.exe may run from inside the folder: a detached cmd tries once a second, for up to 15 s, to
                // delete it (it is locked until this process has ended), then removes the folder only if it is empty
                // now (rmdir without /s). Its working folder is System32, never the folder.
                string u = Path.Combine(dir, "uninstall.exe");
                var psi = new ProcessStartInfo("cmd.exe",
                    "/c for /l %i in (1,1,15) do (ping 127.0.0.1 -n 2 >nul & del /f /q \"" + u + "\" 2>nul & " +
                    "if not exist \"" + u + "\" (rmdir \"" + dir + "\" 2>nul & exit /b 0))");
                psi.WorkingDirectory = Environment.GetFolderPath(Environment.SpecialFolder.System);
                psi.CreateNoWindow = true; psi.UseShellExecute = false; psi.WindowStyle = ProcessWindowStyle.Hidden;
                Process.Start(psi);
            }
            catch { }
        }
    }

    /// <summary>Creates and reads .lnk files through the shell's IShellLink COM object (works on the RT desktop).</summary>
    internal static class Shortcut
    {
        internal static void Create(string lnkPath, string target, string args, string workDir, string iconPath, int iconIndex, string desc)
        {
            try
            {
                var link = (IShellLinkW)new CShellLink();
                link.SetPath(target);
                if (!string.IsNullOrEmpty(args)) link.SetArguments(args);
                if (!string.IsNullOrEmpty(workDir)) link.SetWorkingDirectory(workDir);
                if (!string.IsNullOrEmpty(iconPath)) link.SetIconLocation(iconPath, iconIndex);
                if (!string.IsNullOrEmpty(desc)) link.SetDescription(desc);
                ((IPersistFile)link).Save(lnkPath, true);
            }
            catch { }
        }

        internal static string TargetOf(string lnkPath)
        {
            try
            {
                var link = (IShellLinkW)new CShellLink();
                ((IPersistFile)link).Load(lnkPath, 0);
                var sb = new StringBuilder(1024);
                link.GetPath(sb, sb.Capacity, IntPtr.Zero, 0);
                return sb.Length > 0 ? sb.ToString() : null;
            }
            catch { return null; }
        }

        [ComImport, Guid("00021401-0000-0000-C000-000000000046")]
        private class CShellLink { }

        [ComImport, InterfaceType(ComInterfaceType.InterfaceIsIUnknown), Guid("000214F9-0000-0000-C000-000000000046")]
        private interface IShellLinkW
        {
            void GetPath([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder pszFile, int cch, IntPtr pfd, int fFlags);
            void GetIDList(out IntPtr ppidl);
            void SetIDList(IntPtr pidl);
            void GetDescription([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder pszName, int cch);
            void SetDescription([MarshalAs(UnmanagedType.LPWStr)] string pszName);
            void GetWorkingDirectory([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder pszDir, int cch);
            void SetWorkingDirectory([MarshalAs(UnmanagedType.LPWStr)] string pszDir);
            void GetArguments([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder pszArgs, int cch);
            void SetArguments([MarshalAs(UnmanagedType.LPWStr)] string pszArgs);
            void GetHotkey(out short pwHotkey);
            void SetHotkey(short wHotkey);
            void GetShowCmd(out int piShowCmd);
            void SetShowCmd(int iShowCmd);
            void GetIconLocation([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder pszIconPath, int cch, out int piIcon);
            void SetIconLocation([MarshalAs(UnmanagedType.LPWStr)] string pszIconPath, int iIcon);
            void SetRelativePath([MarshalAs(UnmanagedType.LPWStr)] string pszPathRel, int dwReserved);
            void Resolve(IntPtr hwnd, int fFlags);
            void SetPath([MarshalAs(UnmanagedType.LPWStr)] string pszFile);
        }

        [ComImport, InterfaceType(ComInterfaceType.InterfaceIsIUnknown), Guid("0000010b-0000-0000-C000-000000000046")]
        private interface IPersistFile
        {
            void GetClassID(out Guid pClassID);
            [PreserveSig] int IsDirty();
            void Load([MarshalAs(UnmanagedType.LPWStr)] string pszFileName, int dwMode);
            void Save([MarshalAs(UnmanagedType.LPWStr)] string pszFileName, [MarshalAs(UnmanagedType.Bool)] bool fRemember);
            void SaveCompleted([MarshalAs(UnmanagedType.LPWStr)] string pszFileName);
            void GetCurFile([MarshalAs(UnmanagedType.LPWStr)] out string ppszFileName);
        }
    }

    /// <summary>"Open with" entries for this user: Applications\<exe> (name, supported types, open command) and a ProgID
    /// listed under each extension's OpenWithProgids. Windows keeps the user's default app: nothing is taken over.
    /// Removed only when they open this folder's exe (another copy keeps its own).</summary>
    internal static class Assoc
    {
        [DllImport("shell32.dll")] private static extern void SHChangeNotify(int eventId, int flags, IntPtr item1, IntPtr item2);
        private const string Classes = @"Software\Classes\";
        private static string AppEntry { get { return Classes + @"Applications\" + Program.ExeName; } }

        internal static void Register(string dir)
        {
            string exe = Path.Combine(dir, Program.ExeName);
            string cmd = "\"" + exe + "\" \"%1\"";
            string icon = "\"" + exe + "\"," + Info.DocIcon;
            using (var k = Registry.CurrentUser.CreateSubKey(AppEntry))
            {
                k.SetValue("FriendlyAppName", Program.AppName);
                using (var c = k.CreateSubKey(@"shell\open\command")) c.SetValue("", cmd);
                using (var t = k.CreateSubKey("SupportedTypes")) foreach (var e in Info.Extensions) t.SetValue(e, "");
            }
            using (var p = Registry.CurrentUser.CreateSubKey(Classes + Info.ProgId))
            {
                p.SetValue("", Info.TypeName);
                using (var d = p.CreateSubKey("DefaultIcon")) d.SetValue("", icon);
                using (var c = p.CreateSubKey(@"shell\open\command")) c.SetValue("", cmd);
            }
            foreach (var e in Info.Extensions)
                using (var o = Registry.CurrentUser.CreateSubKey(Classes + e + @"\OpenWithProgids")) o.SetValue(Info.ProgId, "");
            Changed();
        }

        internal static bool IsOurs(string dir)
        {
            return Uninstaller.Inside(CommandExe(Reg.Get(Classes + Info.ProgId + @"\shell\open\command", "")), dir);
        }

        internal static void RemoveIfOurs(string dir)
        {
            bool app = Uninstaller.Inside(CommandExe(Reg.Get(AppEntry + @"\shell\open\command", "")), dir);
            if (app) Reg.DeleteTree(AppEntry);
            bool prog = IsOurs(dir);
            if (prog)
            {
                Reg.DeleteTree(Classes + Info.ProgId);
                foreach (var e in Info.Extensions)
                {
                    Reg.DeleteValue(Classes + e + @"\OpenWithProgids", Info.ProgId);
                    DeleteIfEmpty(Classes + e + @"\OpenWithProgids");   // the keys Register made, when nothing else uses them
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
            if (cmd.StartsWith("\"")) { int e = cmd.IndexOf('"', 1); return e > 1 ? cmd.Substring(1, e - 1) : null; }
            int sp = cmd.IndexOf(' ');
            return sp > 0 ? cmd.Substring(0, sp) : cmd;
        }

        private static void Changed() { try { SHChangeNotify(0x08000000, 0, IntPtr.Zero, IntPtr.Zero); } catch { } }   // SHCNE_ASSOCCHANGED
    }

    /// <summary>The install wizard (no theme choice: the app follows Windows' light/dark setting itself).</summary>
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
            _assoc = new CheckBox { Left = 18, Top = 152, Width = 524, Text = "Add " + Program.AppName + " to \"Open with\" for " + Info.TypesText + " (your default app stays)", Checked = assocOn };
            _desktop = new CheckBox { Left = 18, Top = 176, Width = 524, Text = "Create a desktop shortcut", Checked = desktopOn };

            var rl = new Label { Left = 18, Top = 206, Width = 524, Height = 18, Text = "Requirements (optional check - installing does not depend on it):" };
            _reqs = new TextBox { Left = 18, Top = 226, Width = 524, Height = 120, Multiline = true, ReadOnly = true, ScrollBars = ScrollBars.Vertical, BackColor = Field, ForeColor = Text1, BorderStyle = BorderStyle.FixedSingle, Font = new Font("Consolas", 8.5f),
                                  Text = "Press \"Check requirements\" to see whether this PC can run " + Program.AppName + "." };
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
                if (MessageBox.Show(this, busy + "\n\nClose all its windows, then press Retry.", "Setup", MessageBoxButtons.RetryCancel, MessageBoxIcon.Warning) != DialogResult.Retry) return;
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
                MessageBox.Show(this, "Install failed:\n\n" + err.Message, "Setup", MessageBoxButtons.OK, MessageBoxIcon.Error);
                return;
            }
            if (MessageBox.Show(this, Program.AppName + " was installed.\n\nOpen " + Program.AppName + " now?", "Setup",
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
