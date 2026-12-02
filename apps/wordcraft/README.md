# wordcraft rt

wordcraft rt 0.19.1 is an unofficial arm32 build of [WordCraft](https://github.com/storytold/wordcraft) 0.19.1 by the artcraft team, for windows rt 8.1 and windows 10
arm32. state: released.

## what changes

`rt/edits/wordcraft-rt.py`:

```text
WordCraft RT changes to upstream's WordCraft v0.19.1, in three steps (each also usable alone, in this order):
  arm32     eframe's glow renderer (OpenGL ES through ANGLE) on 32-bit Arm and in the x86 test build (`--cfg
            craft_rt_angle`) instead of wgpu (Windows RT has no Direct3D 12 or Vulkan, and ANGLE gives the tablets
            OpenGL ES 2.0, below wgpu's minimum); wgpu is only set up in apps/wordcraft (graphics.rs, main.rs), pages
            are drawn by vello_cpu. Direct3D 9 first (glutin patch); when ANGLE doesn't start before the app exists,
            once more in a fresh process with its Direct3D 11 renderer. Printing's DLLs delay-loaded with a check
            before the first call. Windows RT 8.1 programs at subsystem 6.02.
  identity  WordCraft RT: its own name, data folder (%APPDATA%\WordCraft RT: settings, logs, recovery), version info
            and update source (github.com/hamed7ir/craft-rt releases).
  debrand   no ArtCraft marks (docs/brand/LICENSE-brand.txt: a published changed version must remove them): the
            About text and links, the Discord button and link, the MCP server's links, the sample's link. Plain text
            "Based on WordCraft by the ArtCraft team." and the copyright notice stay.
  python -I wordcraft-rt.py <tree> [arm32] [identity] [debrand]   (no step names = all three)
```

## build

from upstream's release tag `v0.19.1`:

```
python -I rt/edits/wordcraft-rt.py <the app's source>
python -I rt/build/build.py wordcraft arm32 --variant thin
```

the setup and the kits: `rt/RECIPE.md`.

## licence

wordcraft is mit or apache 2.0, by its authors. `LICENSE-MIT`, `LICENSE-APACHE` and `NOTICE` here are upstream's.
