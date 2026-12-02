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

## build

from upstream's release tag `v0.23.1`:

```
python -I rt/edits/photocraft-arm32.py <the app's source>
python -I rt/edits/photocraft-identity.py <the app's source>
python -I rt/build/build.py photocraft arm32
```

the setup and the kits: `rt/RECIPE.md`.

## licence

photocraft is mit or apache 2.0, by its authors. `LICENSE-MIT`, `LICENSE-APACHE` and `NOTICE` here are upstream's.
