# gridcraft rt

gridcraft rt 0.20.0 is an unofficial arm32 build of [GridCraft](https://github.com/storytold/gridcraft) 0.20.0 by the artcraft team, for windows rt 8.1 and windows 10
arm32. state: released.

## what changes

`rt/edits/gridcraft-rt.py`:

```text
GridCraft RT changes to upstream's GridCraft v0.20.0, in three steps (each also usable alone, in this order):
  arm32     eframe's glow renderer (OpenGL ES through ANGLE) on 32-bit Arm and in the x86 test build (`--cfg
            craft_rt_angle`) instead of wgpu (Windows RT has no Direct3D 12 or Vulkan, and ANGLE gives the tablets
            OpenGL ES 2.0, below wgpu's minimum). wgpu only ever appears in apps/gridcraft (graphics.rs, main.rs): the
            spreadsheet itself is egui's own drawing. Direct3D 9 first (glutin patch), Direct3D 11 once when that
            doesn't start. Windows RT 8.1 programs at subsystem 6.02.
  identity  GridCraft RT: its own name, data folder (%APPDATA%\GridCraft RT), version info and update source
            (github.com/hamed7ir/craft-rt releases).
  debrand   no ArtCraft marks (docs/brand/LICENSE-brand.txt: a published changed version must remove them): the About
            text and links, the macOS Help menu links. Plain text "Based on GridCraft by the ArtCraft team." stays.
  python -I gridcraft-rt.py <tree> [arm32] [identity] [debrand]   (no step names = all three)
```

## build

from upstream's release tag `v0.20.0`:

```
python -I rt/edits/gridcraft-rt.py <the app's source>
python -I rt/build/build.py gridcraft arm32 --variant thin
```

the setup and the kits: `rt/RECIPE.md`.

## licence

gridcraft is mit or apache 2.0, by its authors. `LICENSE-MIT`, `LICENSE-APACHE` and `NOTICE` here are upstream's.
