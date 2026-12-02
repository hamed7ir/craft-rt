# photocraft rt

photocraft rt 0.23.1 is an unofficial arm32 build of [PhotoCraft](https://github.com/storytold/photocraft) 0.23.1 by the artcraft team, for windows rt 8.1 and windows 10
arm32. state: released.

## what changes

`rt/edits/photocraft-arm32.py`:

```text
PhotoCraft RT ARM32 build changes: eframe's glow renderer (OpenGL ES through ANGLE) on 32-bit Arm and in the x86
test build (`--cfg craft_rt_angle`), chosen explicitly (with wgpu and glow both on, eframe defaults to wgpu); wgpu
itself stays (PhotoCraft's GPU canvas code) but is built without backends there (rt\build\make-wgpu-patches.py),
so `cc.wgpu_render_state` is None and PhotoCraft draws through its CPU compositor ("without it the CPU path is
used", app/gpu.rs). Windows RT 8.1 programs at subsystem 6.02. Run once: python -I photocraft-arm32.py <tree>
```

`rt/edits/photocraft-identity.py`:

```text
PhotoCraft RT identity and brand removal (as pdfcraft-identity.py + pdfcraft-debrand.py): own data folders, names,
version info, About notice, update check on the fork; no ArtCraft name/links in the UI (docs/brand/LICENSE-brand.txt:
a distributed modified version must remove the ArtCraft marks; plain "based on PhotoCraft by the ArtCraft team" ok).
Run once in the PhotoCraft tree: python -I photocraft-identity.py <tree>
```

`rt/edits/photocraft-tablets.py`:

```text
PhotoCraft RT for the tablets, on upstream's PhotoCraft v0.23.1 after photocraft-arm32.py and photocraft-identity.py
(run third): the canvas on OpenGL ES 2.0 through ANGLE (crates/rt-gles2, a small GL ES 2.0 renderer for the image
tiles, and crates/ui-egui/src/canvas/gles_canvas.rs; set PHOTOCRAFT_CPU_CANVAS or the CPU rendering mode for the
CPU canvas instead), on_exit with eframe's GL context, prntvpt.dll delay-loaded in the app and the cli (trimmed
Windows may lack the print-capabilities DLL), and when ANGLE's Direct3D 9 renderer doesn't start before the app
exists, once more in a fresh process with its Direct3D 11 renderer. The change is the diff
rt\patches\apps\photocraft-tablets-0.23.1.patch (made by hand for the 11-27 release; this script applies it).
  python -I photocraft-tablets.py <tree>
```

## build

from upstream's release tag `v0.23.1`:

```
python -I rt/edits/photocraft-arm32.py <the app's source>
python -I rt/edits/photocraft-identity.py <the app's source>
python -I rt/edits/photocraft-tablets.py <the app's source>
python -I rt/build/build.py photocraft arm32 --variant thin --pgo use=<photocraft-arm32.profdata from the pgo-profiles release>
```

the setup and the kits: `rt/RECIPE.md`.

## licence

photocraft is mit or apache 2.0, by its authors. `LICENSE-MIT`, `LICENSE-APACHE` and `NOTICE` here are upstream's.
