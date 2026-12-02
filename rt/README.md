# rt

the build kit of every craft rt app: it turns an app's upstream release into its arm32 build. how to build:
[RECIPE.md](RECIPE.md).

- `build/`: build.py (cargo with llvm-rt's rustc: arm32 thumb-2, and an x86 test build that draws like arm32), the
  scripts that make patched copies of crates (windows-sys and windows for arm32, wgpu with no backend, the neon
  ports, craft-update for one repository) and the pgo wrapper.
- `patches/`: egui (eframe on egl only on arm32, egui_glow's vertex arrays on opengl es 2.0), the crates, and in
  `apps/` the two app changes of the first releases that were made by hand (pdfcraft's arm32 build, photocraft's
  opengl es 2.0 canvas), which their edit scripts apply.
- `crates/neon-a32`: the neon shim. arm64's neon names on 32-bit arm, without the armv8 ones the tablets can't run.
- `edits/`: one script per app (two or three for pdfcraft and photocraft) that makes the app changes: opengl es on
  angle, what windows rt lacks, its own name, folders and update source, no artcraft marks.
- `installer/`: the per-user setup (from venetium's and mdm rt's), .net 4.0 winforms, anycpu.
- `kit/`: the device kits (preview, gpu, neon, pgo, release candidate), the setup's package folder and the 7z packer.
- `neon-check/`: a self-test for the tablets: the ported neon code against the plain code.
- `tools/`: check-pe (every import is in windows rt 8.1's dlls), check-armv7-insns (nothing armv8, vfpv4 or fp16),
  setup-test, each app's x86 test run, pgo-merge, the sample files.
- `repo/`: this repository's readme and licences, and the script that puts it together.
- `branding/`: the readme poster (html, screenshots, the apps' icons) and its render script.

the pgo profiles (counted on a surface 2) are one zip on the `pgo-profiles` release, not kept here: `pgo/README.md`.

everything here is mit or apache 2.0, like the apps. the patches keep the licences of the crates they change.
