# Craft RT build recipe

Every Craft app is storytold's own Rust workspace, built with cargo. An app's source is its upstream release tag
(`git clone --depth 1 --branch v<version> https://github.com/storytold/<app>`) with its edit script from `edits/`
run on it (`python -I edits/<app>-rt.py src\<app>`, then `cargo update --workspace --offline`, which adds only the
edges the script asks for). PdfCraft and PhotoCraft have several scripts, run in this order: `pdfcraft-arm32.py`,
`pdfcraft-single-instance.py`, `pdfcraft-identity.py`, `pdfcraft-debrand.py`; `photocraft-arm32.py`,
`photocraft-identity.py`, `photocraft-tablets.py` (the two that apply `patches/apps/` carry the first releases'
hand-made changes; their lock lines are in the patches, so no `cargo update` after them). Each app's `apps/<app>`
page lists its scripts. `build/build.py <app> arm32|x86` sets the compiler, the cross-compiling configuration
and the patched dependencies; the Setup and the kits are made from its output. Releases go to hamed7ir/craft-rt
tagged `<app>-rt-<version>`; build.py sets CRAFT_RT_TAG_PREFIX so each app's update check takes only its own
(`build/make-update-patches.py` makes the craft-update patch for a new craft-libs revision). Nothing is written into the source tree except Cargo.lock for the length of a build (its `[patch]` entries),
put back afterwards, also when the build fails. If a build is killed, `git diff Cargo.lock` shows only the patch
entries; `git checkout -- Cargo.lock` puts it back.

## Layout

One root folder (`CRAFTRT_ROOT`, on the build server `F:\craft-rt`):

| folder | what |
|---|---|
| `rt\` | this folder (the repository's `rt/`). It has to be `rt\`: the NEON patches reach `rt\crates\neon-a32` by a relative path |
| `src\<app>` | the source: the upstream release tag with the app's edit script run on it (a clone with `core.autocrlf=false` and `core.eol=lf`) |
| `i18n\<rev>` | storytold/craft-i18n at the app's `craft-i18n.rev`, for the apps that have one (pdfcraft 866aff71, photocraft e02939ef, wordcraft e56d2624): all languages are built in |
| `cargo-home\` | the crates (`CARGO_HOME`) |
| `target\`, `build\patched\`, `out\` | written by build.py: cargo's target dir, the patched crate copies, the programs |

## What you need

| what | on the build server | override |
|---|---|---|
| rustc 1.100.0-nightly built on llvm-rt 2.4, with std (and profiler_builtins) for thumbv7a/i686/x86_64-pc-windows-msvc | `F:\cr\rustc-rt24` | `RT_RUST` |
| cargo of the same Rust build | `F:\rt22\rustc\build-rt24\x86_64-pc-windows-msvc\stage1-tools-bin\cargo.exe` | `RT_CARGO` |
| llvm-rt 2.4 (clang-cl, lld-link, llvm-lib, llvm-objdump, llvm-profdata, llvm-readobj) | `F:\cr\rt24-cr` | `RT_TOOLCHAIN` |
| MSVC 14.44 (the last one with ARM32 libraries) | `D:\Program Files\vs22buildtools\VC\Tools\MSVC\14.44.35207` | `RT_VCTOOLS` |
| Windows SDK: 10.0.26100 headers, 10.0.19041 ARM32 libraries | `D:\Windows Kits\10` | `RT_WINSDK` |
| Windows RT 8.1's System32 DLLs, for check-pe | `F:\7zip-rt\device-dlls\rt81` | `CRAFTRT_DEVICE_DLLS` |
| NASM, x86 test build only (aws-lc's x86 assembly) | `F:\kodi-rt\tools\nasm` | `RT_NASM` |
| Python 3 for the scripts | | |
| for Setup: Roslyn `csc.exe` (VS 2022), .NET Framework 4.x reference assemblies | see `installer/csc-common.ps1` | `CRAFTRT_CSC` |
| ANGLE for ARM32: Venetium 1.4's libEGL.dll, libGLESv2.dll, d3dcompiler_47.dll + its license | | |

The crates are fetched once, in each app's source folder (every later command runs offline):

```
cargo fetch --locked --config net.offline=false --target thumbv7a-pc-windows-msvc --target i686-pc-windows-msvc --target x86_64-pc-windows-msvc
```

The cargo home's `config.toml` has `[unstable] git = { shallow_deps = true }`, `gitoxide = { fetch = true }` (shallow
clones of the git dependencies) and `[net] offline = true`. The git dependencies are storytold's forks of egui
(pdfcraft 725a39f, photocraft 6d518fc) and winit, craft-libs and winprint.rs.

## ARM32 target

`thumbv7a-pc-windows-msvc` (Thumb-2, NEON), static CRT, PE subsystem 6.02, so the same programs run on Windows RT 8.1
and Windows 10 ARM32. Rust's std for this target aborts on panic. What ARM32 needs that upstream doesn't, all made
as patched copies by build.py (the registry's crates untouched):

- `windows-sys` 0.52/0.59/0.61, `windows` 0.62: no ARM32 definitions of the types whose layout differs between 32
  and 64 bits; `build/patch-windows-arm32.py` gives ARM32 the x86 ones (both are 32-bit Windows).
- `aws-lc-sys`: portable C (`-DOPENSSL_NO_ASM`, no ARM32 Windows assembly) and its thread-exit callback name.
- `ureq` (craft-update): rustls with aws-lc-rs instead of ring, which has no ARM32 Windows assembly.
- `sysinfo` (PhotoCraft): no ntapi on ARM32.
- `wgpu`, `wgpu-core`, `wgpu-hal` (PhotoCraft): built with no backend. RT has no Direct3D 12 or Vulkan, and ANGLE
  gives the tablets OpenGL ES 2.0, below wgpu's GL minimum; `build/make-wgpu-patches.py`.
- `eframe` (storytold/egui): no WGL on RT (no opengl32.dll), it draws through EGL: OpenGL ES on ANGLE
  (`patches/egui/0001`). `egui_glow`: vertex arrays emulated on OpenGL ES 2.0, where ANGLE hands out ES 3's
  glGenVertexArrays that fails there (`patches/egui/0002`).
- `glutin`: `CRAFT_ANGLE=d3d9|d3d11|d3d11-9_3|default` picks ANGLE's renderer; on ARM32 Direct3D 9 comes first
  (the Tegras), and the apps start once more with Direct3D 11 when it doesn't start.
- `accesskit_windows`: a UI Automation event or property this Windows doesn't know is ignored, not unwrapped (on
  RT 8.1 the touch keyboard is a UIA client, and the panic ended the program).
- NEON: `bytemuck`, `memchr`, `simd-adler32`, `zlib-rs`, `zune-jpeg`, `zune-core`, `tiny-skia`, `moxcms`,
  `fearless_simd` (vello), `pic-scale` have NEON code for aarch64 only. `build/make-neon-patches.py` turns it on for
  32-bit Arm through `crates/neon-a32`: `core::arch::arm` plus arm64's names, without the ARMv8 and VFPv4 ones that
  Cortex-A9 (Surface RT) can't run (SIGILL). It needs the nightly features `stdarch_arm_neon_intrinsics` and
  `arm_target_feature`; every NEON function gets `target_feature(enable = "neon,v7")`.

Every app change (the glow renderer, the OpenGL ES 2.0 canvases, what Windows RT lacks, names and folders, the update
source, no ArtCraft marks) is made by the scripts in `edits/`; nothing else is changed by hand.

## Build

```
python -I rt\build\build.py <app> arm32 --variant thin
python -I rt\build\build.py pdfcraft arm32 --variant thin --pgo use=<profile>
python -I rt\build\build.py photocraft arm32 --variant thin --pgo use=<profile>
```

`thin` = upstream's release profile (ThinLTO, opt-level 3) with 16 codegen units. Only PdfCraft and PhotoCraft have a
PGO profile (`pgo/README.md`: the zip on the `pgo-profiles` release); the other apps are released with ThinLTO only.
PGO builds run one cargo per package, CARGO_INCREMENTAL=0. Output: `out\<app>\arm32-thin\` (`<app>.exe`, the
GUI; `<app>-cli.exe`). After linking, build.py runs `tools/check-pe.py`: ARMNT, subsystem 6.02, static CRT, every
import exported by RT 8.1's DLLs (printing's `prntvpt.dll` and `windows.data.pdf.dll` are delay-loaded). Then:

```
python -I rt\tools\check-armv7-insns.py <llvm-objdump.exe> out\<app>\arm32-thin\<app>.exe
```

fails on any ARMv8, VFPv4 or half-precision instruction (data in `.text` is listed, not failed).

`--variant dev` (no LTO) is for compile checks, `x86` for the test build that draws like ARM32 (glow on ANGLE, no
wgpu; `tools/run-x86.py` runs it portable with Venetium x86's ANGLE).

## Setup

```
python -I rt\kit\make-package.py <app> out\<app>\arm32-thin <angle folder> <package folder>
powershell -File rt\installer\build-installer.ps1 -App <app> -Package <package folder> -Version <version>
python -X utf8 -I rt\tools\setup-test.py <app> <Setup.exe>
```

The package is the programs, ANGLE and `licenses\`. The Setup (AnyCPU .NET 4.0 WinForms, per user, no admin)
carries it as gzip resources with SHA-256: Start menu, "Open with" for the app's file types, uninstall entry,
updates in place. setup-test installs, updates and uninstalls it for this user and checks that HKCU\Software is the
same as before. A release is the Setup and SHA256SUMS.txt (no portable zip); the device kits carry the package
folder itself.

## PGO

1. Counting build: `build.py <app> arm32 --variant thin --pgo gen --packages app --no-check`
   (`out\<app>\arm32-thin-pgogen`). `build/pgo-rustc-wrapper.rs` keeps winsafe, windows-registry, winreg and
   rustls-cng out of counting: a counted function stays in the exe, and their Windows 10 imports would stop it on
   RT. xpsprint.dll and ktmw32.dll are delay-loaded. Check its imports by hand (check-pe is off for it).
2. Kit: `kit/make-kit.py <app> out\<app>\arm32-thin-pgogen <angle folder> <name> --mode pgo`, run on a tablet
   (run-pgo.cmd, collect-pgo.cmd), profiles back.
3. `tools/pgo-merge.py <app> <profiles folder>` (llvm-profdata of llvm-rt 2.4), then the build above with `--pgo use=`.
