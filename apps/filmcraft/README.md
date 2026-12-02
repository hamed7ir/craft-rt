# filmcraft rt

filmcraft rt 0.21.0 is an unofficial arm32 build of [FilmCraft](https://github.com/storytold/filmcraft) 0.21.0 by the artcraft team, for windows rt 8.1 and windows 10
arm32. state: released.

## what changes

`rt/edits/filmcraft-rt.py`:

```text
FilmCraft RT changes to upstream's FilmCraft v0.21.0, in three steps (each also usable alone, in this order):
  arm32     eframe's glow renderer (OpenGL ES through ANGLE) on 32-bit Arm and in the x86 test build (`--cfg
            craft_rt_angle`): Windows RT has no Direct3D 12 or Vulkan, and ANGLE gives the tablets OpenGL ES 2.0,
            below wgpu's minimum. wgpu stays built (with no backend on 32-bit Arm: the wgpu patches in
            rt\build\build.py) for the code that names it; with glow no wgpu render state reaches the app, so frames
            composite on FilmCraft's own CPU compositor, which upstream keeps as the reference. The graphics test
            start (a child process that creates a wgpu device, graphics/probe.rs) and the GPU export renderer are
            left out there. Direct3D 9 first (glutin patch); when ANGLE doesn't start before the app exists, once
            more in a fresh process with its Direct3D 11 renderer, before upstream's failure message. Speech to text
            (Whisper) and the neural voices stay off (optional features; the models don't fit the tablets).
            Windows RT 8.1 programs at subsystem 6.02. (craft-window's GetDpiForWindow at craft-libs a4db799: the
            git patch in rt\build\build.py.)
  identity  FilmCraft RT: its own name, data folder (%APPDATA%\FilmCraft RT: settings, autosave, logs), version info
            and update source (github.com/hamed7ir/craft-rt releases).
  debrand   no ArtCraft marks (docs/brand/LICENSE-brand.txt: a published changed version must remove them): the
            ArtCraft wordmark (About, the import screen) is gone, nothing of it embedded; the header's Discord
            button is gone; About says what this build is; the community links (Help, About, the import screen)
            point at the fork.
  python -I filmcraft-rt.py <tree> [arm32] [identity] [debrand]   (no step names = all three)
```

## build

from upstream's release tag `v0.21.0`:

```
python -I rt/edits/filmcraft-rt.py <the app's source>
python -I rt/build/build.py filmcraft arm32 --variant thin
```

the setup and the kits: `rt/RECIPE.md`.

## licence

filmcraft is mit or apache 2.0, by its authors. `LICENSE-MIT`, `LICENSE-APACHE` and `NOTICE` here are upstream's.
