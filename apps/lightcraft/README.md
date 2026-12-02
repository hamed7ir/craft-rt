# lightcraft rt

lightcraft rt 0.22.0 is an unofficial arm32 build of [LightCraft](https://github.com/storytold/lightcraft) 0.22.0 by the artcraft team, for windows rt 8.1 and windows 10
arm32. state: released.

## what changes

`rt/edits/lightcraft-rt.py`:

```text
LightCraft RT changes to upstream's LightCraft v0.22.0, in three steps (each also usable alone, in this order):
  arm32     the window on eframe's glow renderer (OpenGL ES through ANGLE) on 32-bit Arm and in the x86 test build
            (`--cfg craft_rt_angle`): Windows RT has no Direct3D 12 or Vulkan, and ANGLE gives the tablets OpenGL
            ES 2.0, below wgpu's minimum. Upstream already ships glow as the last window renderer of its chain
            (window_gpu.rs); here it is the only one. GPU compute is off there too: photos develop on the CPU
            pipeline, which upstream keeps as the reference. wgpu stays built (with no backend on 32-bit Arm, the
            wgpu patches in rt\build\build.py). Direct3D 9 first (glutin patch); when ANGLE doesn't start before the
            window came up, once more in a fresh process with its Direct3D 11 renderer (before upstream's relaunch
            with the next renderer, of which there is none here). No AI masks there (SAM 3 through candle: the
            model doesn't fit a 32-bit tablet, and candle-core's NEON code is aarch64-only). Windows RT 8.1
            programs at subsystem 6.02.
  identity  LightCraft RT: its own name, settings folder (%APPDATA%\LightCraft RT: settings, logs, models), version
            info and update source (github.com/hamed7ir/craft-rt releases); Edit in PhotoCraft also finds
            PhotoCraft RT where its Setup puts it.
  debrand   no ArtCraft marks (docs/brand/LICENSE-brand.txt: a published changed version must remove them): the
            Discord buttons (About, top bar) are gone, About says what this build is, the community links (Help,
            About) point at the fork, and the ArtCraft website items are gone.
  python -I lightcraft-rt.py <tree> [arm32] [identity] [debrand]   (no step names = all three)
```

## build

from upstream's release tag `v0.22.0`:

```
python -I rt/edits/lightcraft-rt.py <the app's source>
python -I rt/build/build.py lightcraft arm32 --variant thin
```

the setup and the kits: `rt/RECIPE.md`.

## licence

lightcraft is mit or apache 2.0, by its authors. `LICENSE-MIT`, `LICENSE-APACHE` and `NOTICE` here are upstream's.
