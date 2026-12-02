# Craft RT installer build (from MDM RT's build-installer.ps1): <App>-RT-Setup-<version>-arm32.exe, an AnyCPU .NET 4.0
# WinForms Setup carrying the package folder as gzip resources with SHA-256 (payload.list).
#   powershell -File rt\installer\build-installer.ps1 -App pdfcraft -Package <folder> -Version 0.22.0 [-Out D] [-Work D]
param(
    [Parameter(Mandatory = $true)][ValidateSet('pdfcraft', 'photocraft', 'gridcraft', 'wordcraft', 'deckcraft', 'vectorcraft', 'soundcraft', 'designcraft', 'cadcraft', 'lightcraft', 'figcraft', 'filmcraft', 'effectcraft')][string]$App,
    [Parameter(Mandatory = $true)][string]$Package,
    [Parameter(Mandatory = $true)][string]$Version,
    [string]$Flavor = 'arm32',
    [string]$Out,
    [string]$Work
)
$ErrorActionPreference = 'Stop'
$Package = (Resolve-Path $Package).Path
if (-not $Out)  { $Out  = Split-Path -Parent $Package }
if (-not $Work) { $Work = Join-Path (Split-Path -Parent $Package) ("setup-build-$App") }
$setupCs = Join-Path $PSScriptRoot 'Setup.cs'

# the apps: name, programs, "Open with" types, accent (the apps' own), document icon (resource id in the exe, or 0)
$apps = @{
    'pdfcraft' = @{
        Name = 'PdfCraft RT'; Exe = 'pdfcraft.exe'; Exes = @('pdfcraft.exe', 'pdfcraft-cli.exe')
        Desc = 'PdfCraft RT - PDF reader and editor for Windows RT and ARM32 Windows'
        Comments = 'unofficial build of PdfCraft by the ArtCraft team'; Url = 'https://github.com/hamed7ir/craft-rt'
        ProgId = 'PdfCraftRT.Document'; TypeName = 'PDF document'; TypesText = 'PDF files'; Ext = @('.pdf')
        Accent = '0xb70228'; DocIcon = '-2'; Icon = 'F:\craft-rt\src\pdfcraft\assets\app-icon\pdfcraft.ico'
    }
    'photocraft' = @{
        Name = 'PhotoCraft RT'; Exe = 'photocraft.exe'; Exes = @('photocraft.exe', 'photocraft-cli.exe')
        Desc = 'PhotoCraft RT - photo editor for Windows RT and ARM32 Windows'
        Comments = 'unofficial build of PhotoCraft by the ArtCraft team'; Url = 'https://github.com/hamed7ir/craft-rt'
        ProgId = 'PhotoCraftRT.Image'; TypeName = 'Image'; TypesText = 'pictures'
        Ext = @('.png', '.jpg', '.jpeg', '.webp', '.gif', '.bmp', '.tif', '.tiff', '.psd')
        Accent = '0x2f7bf5'; DocIcon = '0'; Icon = 'F:\craft-rt\src\photocraft\assets\app-icon\photocraft.ico'
    }
    # stage 2: upstream's "Open with" types (packaging/windows/gridcraft.wxs), accent of its update prompt; its
    # build.rs embeds no document icon
    'gridcraft' = @{
        Name = 'GridCraft RT'; Exe = 'gridcraft.exe'; Exes = @('gridcraft.exe', 'gridcraft-cli.exe')
        Desc = 'GridCraft RT - spreadsheet for Windows RT and ARM32 Windows'
        Comments = 'unofficial build of GridCraft by the ArtCraft team'; Url = 'https://github.com/hamed7ir/craft-rt'
        ProgId = 'GridCraftRT.Workbook'; TypeName = 'Spreadsheet'; TypesText = 'spreadsheets'
        Ext = @('.xlsx', '.xlsm', '.xlsb', '.ods', '.csv', '.tsv')
        Accent = '0x1f9d55'; DocIcon = '0'; Icon = 'F:\craft-rt\src\gridcraft\assets\app-icon\gridcraft.ico'
    }
    # upstream's "Open with" types (packaging/windows/wordcraft.wxs); no document icon in the exe
    'wordcraft' = @{
        Name = 'WordCraft RT'; Exe = 'wordcraft.exe'; Exes = @('wordcraft.exe', 'wordcraft-cli.exe')
        Desc = 'WordCraft RT - word processor for Windows RT and ARM32 Windows'
        Comments = 'unofficial build of WordCraft by the ArtCraft team'; Url = 'https://github.com/hamed7ir/craft-rt'
        ProgId = 'WordCraftRT.Document'; TypeName = 'Document'; TypesText = 'documents'
        Ext = @('.docx', '.docm', '.doc', '.dotx', '.dotm', '.dot', '.odt', '.rtf', '.md', '.txt')
        Accent = '0x3f5fe0'; DocIcon = '0'; Icon = 'F:\craft-rt\src\wordcraft\assets\app-icon\wordcraft.ico'
    }
    # upstream's "Open with" types (packaging/windows/deckcraft.wxs); no document icon in the exe
    'deckcraft' = @{
        Name = 'DeckCraft RT'; Exe = 'deckcraft.exe'; Exes = @('deckcraft.exe', 'deckcraft-cli.exe')
        Desc = 'DeckCraft RT - presentations for Windows RT and ARM32 Windows'
        Comments = 'unofficial build of DeckCraft by the ArtCraft team'; Url = 'https://github.com/hamed7ir/craft-rt'
        ProgId = 'DeckCraftRT.Presentation'; TypeName = 'Presentation'; TypesText = 'presentations'
        Ext = @('.pptx', '.ppt', '.ppsx', '.pps', '.potx', '.pot')
        Accent = '0xf07a1e'; DocIcon = '0'; Icon = 'F:\craft-rt\src\deckcraft\assets\app-icon\deckcraft.ico'
    }
    # upstream's MSI registers no types; "Open with" (never the default) for its own format, SVG and PDF-compatible .ai
    'vectorcraft' = @{
        Name = 'VectorCraft RT'; Exe = 'vectorcraft.exe'; Exes = @('vectorcraft.exe', 'vectorcraft-cli.exe')
        Desc = 'VectorCraft RT - vector illustration for Windows RT and ARM32 Windows'
        Comments = 'unofficial build of VectorCraft by the ArtCraft team'; Url = 'https://github.com/hamed7ir/craft-rt'
        ProgId = 'VectorCraftRT.Drawing'; TypeName = 'Vector drawing'; TypesText = 'vector drawings'
        Ext = @('.vectorcraft', '.svg', '.ai')
        Accent = '0xe8573f'; DocIcon = '0'; Icon = 'F:\craft-rt\src\vectorcraft\assets\app-icon\vectorcraft.ico'
    }
    # upstream's MSI: .scraft sessions plus "Open with" for audio and MIDI files; here all of them "Open with" only
    'soundcraft' = @{
        Name = 'SoundCraft RT'; Exe = 'soundcraft.exe'; Exes = @('soundcraft.exe', 'soundcraft-cli.exe')
        Desc = 'SoundCraft RT - digital audio workstation for Windows RT and ARM32 Windows'
        Comments = 'unofficial build of SoundCraft by the ArtCraft team'; Url = 'https://github.com/hamed7ir/craft-rt'
        ProgId = 'SoundCraftRT.Session'; TypeName = 'SoundCraft session'; TypesText = 'sessions, audio and MIDI files'
        Ext = @('.scraft', '.wav', '.aif', '.aiff', '.flac', '.mp3', '.mid', '.midi')
        Accent = '0x1fa5c9'; DocIcon = '0'; Icon = 'F:\craft-rt\src\soundcraft\assets\app-icon\soundcraft.ico'
    }
    # upstream's MSI: .designcraft (its own format) plus "Open with" for IDML; here both "Open with" only
    'designcraft' = @{
        Name = 'DesignCraft RT'; Exe = 'designcraft.exe'; Exes = @('designcraft.exe', 'designcraft-cli.exe')
        Desc = 'DesignCraft RT - page layout for Windows RT and ARM32 Windows'
        Comments = 'unofficial build of DesignCraft by the ArtCraft team'; Url = 'https://github.com/hamed7ir/craft-rt'
        ProgId = 'DesignCraftRT.Document'; TypeName = 'DesignCraft document'; TypesText = 'DesignCraft and IDML documents'
        Ext = @('.designcraft', '.idml')
        Accent = '0x7bb51c'; DocIcon = '0'; Icon = 'F:\craft-rt\src\designcraft\assets\app-icon\designcraft.ico'
    }
    # upstream's MSI: "Open with" for DWG and DXF drawings, never the default
    'cadcraft' = @{
        Name = 'CADCraft RT'; Exe = 'cadcraft.exe'; Exes = @('cadcraft.exe', 'cadcraft-cli.exe')
        Desc = 'CADCraft RT - computer-aided design for Windows RT and ARM32 Windows'
        Comments = 'unofficial build of CADCraft by the ArtCraft team'; Url = 'https://github.com/hamed7ir/craft-rt'
        ProgId = 'CADCraftRT.Drawing'; TypeName = 'CAD drawing'; TypesText = 'DWG and DXF drawings'
        Ext = @('.dwg', '.dxf')
        Accent = '0x3ea6e8'; DocIcon = '0'; Icon = 'F:\craft-rt\src\cadcraft\assets\app-icon\cadcraft.ico'
    }
    # upstream's MSI registers no types; here "Open with" (never the default) for photos and raw files, which
    # LightCraft imports into its library when it is started with them
    'lightcraft' = @{
        Name = 'LightCraft RT'; Exe = 'lightcraft.exe'; Exes = @('lightcraft.exe', 'lightcraft-cli.exe')
        Desc = 'LightCraft RT - photo library and raw developer for Windows RT and ARM32 Windows'
        Comments = 'unofficial build of LightCraft by the ArtCraft team'; Url = 'https://github.com/hamed7ir/craft-rt'
        ProgId = 'LightCraftRT.Photo'; TypeName = 'Photo'; TypesText = 'photos and raw files'
        Ext = @('.jpg', '.jpeg', '.png', '.tif', '.tiff', '.heic', '.dng', '.cr2', '.cr3', '.nef', '.arw', '.orf', '.rw2', '.raf')
        Accent = '0xf2a516'; DocIcon = '0'; Icon = 'F:\craft-rt\src\lightcraft\assets\app-icon\lightcraft.ico'
    }
    # upstream's MSI: .figcraft (its own format) plus "Open with" for SVG, PNG, JPEG and Sketch; here all "Open with"
    'figcraft' = @{
        Name = 'FigCraft RT'; Exe = 'figcraft.exe'; Exes = @('figcraft.exe', 'figcraft-cli.exe')
        Desc = 'FigCraft RT - interface design for Windows RT and ARM32 Windows'
        Comments = 'unofficial build of FigCraft by the ArtCraft team'; Url = 'https://github.com/hamed7ir/craft-rt'
        ProgId = 'FigCraftRT.Design'; TypeName = 'FigCraft design'; TypesText = 'FigCraft designs, SVG, Sketch and images'
        Ext = @('.figcraft', '.svg', '.sketch', '.png', '.jpg', '.jpeg')
        Accent = '0x02da96'; DocIcon = '0'; Icon = 'F:\craft-rt\src\figcraft\assets\app-icon\figcraft.ico'
    }
    # upstream's MSI registers no types; here "Open with" (never the default) for FilmCraft projects
    'filmcraft' = @{
        Name = 'FilmCraft RT'; Exe = 'filmcraft.exe'; Exes = @('filmcraft.exe', 'filmcraft-cli.exe')
        Desc = 'FilmCraft RT - video editing for Windows RT and ARM32 Windows'
        Comments = 'unofficial build of FilmCraft by the ArtCraft team'; Url = 'https://github.com/hamed7ir/craft-rt'
        ProgId = 'FilmCraftRT.Project'; TypeName = 'FilmCraft project'; TypesText = 'FilmCraft projects'
        Ext = @('.fcproj', '.filmcraft')
        Accent = '0x8b5cf6'; DocIcon = '0'; Icon = 'F:\craft-rt\src\filmcraft\assets\app-icon\filmcraft.ico'
    }
    # upstream's MSI registers no types; here "Open with" (never the default) for EffectCraft projects
    'effectcraft' = @{
        Name = 'EffectCraft RT'; Exe = 'effectcraft.exe'; Exes = @('effectcraft.exe', 'effectcraft-cli.exe')
        Desc = 'EffectCraft RT - motion graphics and visual effects for Windows RT and ARM32 Windows'
        Comments = 'unofficial build of EffectCraft by the ArtCraft team'; Url = 'https://github.com/hamed7ir/craft-rt'
        ProgId = 'EffectCraftRT.Project'; TypeName = 'EffectCraft project'; TypesText = 'EffectCraft projects'
        Ext = @('.ecproj', '.ecprojx')
        Accent = '0xe0368f'; DocIcon = '0'; Icon = 'F:\craft-rt\src\effectcraft\assets\app-icon\effectcraft.ico'
    }
}
$a = $apps[$App]
$icon = $a.Icon
foreach ($p in @($Package, $setupCs, $icon, (Join-Path $Package $a.Exe))) { if (-not (Test-Path $p)) { throw "missing: $p" } }
Add-Type -AssemblyName System.IO.Compression.FileSystem
function Sha256([string]$p) { (Get-FileHash $p -Algorithm SHA256).Hash.ToLowerInvariant() }
function CsList($items) { ($items | ForEach-Object { '"' + $_ + '"' }) -join ', ' }
if (Test-Path $Work) { throw "$Work exists already (a fresh folder is needed; move the old one away)" }
New-Item -ItemType Directory -Force (Join-Path $Work 'payload') | Out-Null
$list = New-Object System.Collections.Generic.List[string]
$res  = New-Object System.Collections.Generic.List[string]
$files = Get-ChildItem -Path $Package -Recurse -File | Sort-Object FullName
foreach ($f in $files) {
    $rel  = $f.FullName.Substring($Package.Length).TrimStart('\')
    $relf = $rel -replace '\\', '/'
    $gz   = Join-Path $Work ('payload\' + $rel + '.gz')
    New-Item -ItemType Directory -Force (Split-Path $gz) | Out-Null
    $in = [System.IO.File]::OpenRead($f.FullName); $outS = [System.IO.File]::Create($gz)
    $z  = New-Object System.IO.Compression.GZipStream($outS, [System.IO.Compression.CompressionLevel]::Optimal)
    $in.CopyTo($z); $z.Dispose(); $outS.Dispose(); $in.Dispose()
    $list.Add((Sha256 $f.FullName) + "`t" + $f.Length + "`t" + $relf)
    $res.Add('/resource:"' + $gz + '",payload/' + $relf + '.gz')
}
[System.IO.File]::WriteAllLines((Join-Path $Work 'payload.list'), $list, (New-Object System.Text.UTF8Encoding($false)))
"payload: $($list.Count) files from $Package"
$vp = @(($Version -replace '[^0-9.]', '').Split('.') | Where-Object { $_ -ne '' } | ForEach-Object { [int]$_ }) + @(0, 0, 0, 0)
$asmVersion = ($vp[0..3] -join '.')
$procs = $a.Exes | ForEach-Object { [System.IO.Path]::GetFileNameWithoutExtension($_) }
$info = @"
using System.Reflection;
[assembly: AssemblyTitle("$($a.Name) Setup")]
[assembly: AssemblyProduct("$($a.Name)")]
[assembly: AssemblyCompany("$($a.Name) ($($a.Comments))")]
[assembly: AssemblyCopyright("$($a.Name): Hamed Ghorbani. MIT OR Apache-2.0")]
[assembly: AssemblyVersion("$asmVersion")]
[assembly: AssemblyInformationalVersion("$Version $Flavor")]
namespace CraftRtSetup
{
    internal static class Info
    {
        internal const string AppVersion = "$Version";
        internal const string Flavor = "$Flavor";
        internal const string AppName = "$($a.Name)";
        internal const string ExeName = "$($a.Exe)";
        internal static readonly string[] Exes = { $(CsList $a.Exes) };
        internal static readonly string[] ProcessNames = { $(CsList $procs) };
        internal const string ShortcutDesc = "$($a.Desc)";
        internal const string Comments = "$($a.Comments)";
        internal const string Url = "$($a.Url)";
        internal const string DataNote = "Your settings (%APPDATA%\\$($a.Name)) and your documents stay.";
        internal const string ProgId = "$($a.ProgId)";
        internal const string TypeName = "$($a.TypeName)";
        internal const string TypesText = "$($a.TypesText)";
        internal static readonly string[] Extensions = { $(CsList $a.Ext) };
        internal const int DocIcon = $($a.DocIcon);
        internal const int Accent = $($a.Accent);
    }
}
"@
[System.IO.File]::WriteAllText((Join-Path $Work 'SetupInfo.cs'), $info, (New-Object System.Text.UTF8Encoding($false)))
. (Join-Path $PSScriptRoot 'csc-common.ps1')
New-Item -ItemType Directory -Force $Out | Out-Null
$setupExe = Join-Path $Out (($a.Name -replace ' ', '-') + "-Setup-$Version-$Flavor.exe")
$rsp = New-Object System.Collections.Generic.List[string]
$rsp.AddRange([string[]]@(
    '/nostdlib+', '/nologo', '/target:winexe', '/platform:anycpu', '/optimize+', '/langversion:7.3', '/codepage:65001',
    '/deterministic+',
    ('/out:"' + $setupExe + '"'),
    ('/win32icon:"' + $icon + '"'),
    ('/resource:"' + $icon + '",setup.icon.ico'),
    ('/resource:"' + (Join-Path $Work 'payload.list') + '",payload.list'),
    ('/r:"' + (Join-Path $refs 'mscorlib.dll') + '"'),
    ('/r:"' + (Join-Path $refs 'System.dll') + '"'),
    ('/r:"' + (Join-Path $refs 'System.Core.dll') + '"'),
    ('/r:"' + (Join-Path $refs 'System.Drawing.dll') + '"'),
    ('/r:"' + (Join-Path $refs 'System.Windows.Forms.dll') + '"')))
$rsp.AddRange([string[]]$res)
$rsp.Add('"' + $setupCs + '"')
$rsp.Add('"' + (Join-Path $Work 'SetupInfo.cs') + '"')
$rspFile = Join-Path $Work 'csc.rsp'
[System.IO.File]::WriteAllLines($rspFile, $rsp, (New-Object System.Text.UTF8Encoding($false)))
& $csc /noconfig "@$rspFile"
if ($LASTEXITCODE -ne 0) { throw "Setup build failed ($LASTEXITCODE)" }
$helper = Join-Path $Work 'asmfacts.ps1'
@'
param([string]$p)
$a = [System.Reflection.Assembly]::ReflectionOnlyLoadFrom($p)
'A=' + [System.Reflection.AssemblyName]::GetAssemblyName($p).ProcessorArchitecture
'R=' + (($a.GetReferencedAssemblies() | ForEach-Object { $_.Name + ' ' + $_.Version }) -join ', ')
'@ | Set-Content -Path $helper -Encoding UTF8
$ps = Join-Path $env:WINDIR 'System32\WindowsPowerShell\v1.0\powershell.exe'
$facts = & $ps -NoProfile -NonInteractive -ExecutionPolicy Bypass -File $helper $setupExe
"$facts"
if (-not ($facts -match '^A=MSIL$')) { throw 'Setup is not MSIL' }
if (($facts | Where-Object { $_ -like 'R=*' }) -match '\b[1-9]\.[1-9]\.\d+\.\d+|\b4\.[1-9]\.') { throw 'Setup references assemblies newer than 4.0' }
"OK  $setupExe  $((Get-Item $setupExe).Length) bytes  sha256 $(Sha256 $setupExe)"
