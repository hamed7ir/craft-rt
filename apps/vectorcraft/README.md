# vectorcraft rt

vectorcraft rt 0.24.1 is an unofficial arm32 build of [VectorCraft](https://github.com/storytold/vectorcraft) 0.24.1 by the artcraft team, for windows rt 8.1 and windows 10
arm32. state: released.

## what changes

`rt/edits/vectorcraft-rt.py`:

```text
VectorCraft RT changes to upstream's VectorCraft v0.24.1, in three steps (each also usable alone, in this order):
  arm32     upstream already builds without wgpu (`--no-default-features --features accessibility`: build.py passes
            that for this app); eframe's glow renderer (OpenGL ES through ANGLE) is added on 32-bit Arm and in the x86
            test build (`--cfg craft_rt_angle`): Windows RT has no Direct3D 12 or Vulkan, and ANGLE gives the tablets
            OpenGL ES 2.0, below wgpu's minimum; the canvas is rasterized by vello_cpu. Direct3D 9 first (glutin
            patch); when ANGLE doesn't start before the app exists, once more in a fresh process with its Direct3D
            11 renderer. Printing's DLLs delay-loaded with a check before the first call. Subsystem 6.02.
  identity  VectorCraft RT: its own name, settings folder (%APPDATA%\VectorCraft RT; a portable copy keeps
            VectorCraftData beside the exe), version info and update source (github.com/hamed7ir/craft-rt).
  debrand   no ArtCraft marks (docs/brand/LICENSE-brand.txt: a published changed version must remove them): the
            Discord button (app bar, About, Home), the Help links to ArtCraft's site and Discord, "Part of ArtCraft"
            in About. Plain text "Based on VectorCraft by the ArtCraft team." and the license line stay.
  python -I vectorcraft-rt.py <tree> [arm32] [identity] [debrand]   (no step names = all three)
```

## build

from upstream's release tag `v0.24.1`:

```
python -I rt/edits/vectorcraft-rt.py <the app's source>
python -I rt/build/build.py vectorcraft arm32 --variant thin
```

the setup and the kits: `rt/RECIPE.md`.

## licence

vectorcraft is mit or apache 2.0, by its authors. `LICENSE-MIT`, `LICENSE-APACHE` and `NOTICE` here are upstream's.
