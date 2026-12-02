# cadcraft rt

cadcraft rt 0.21.0 is an unofficial arm32 build of [CADCraft](https://github.com/storytold/cadcraft) 0.21.0 by the artcraft team, for windows rt 8.1 and windows 10
arm32. state: released.

## what changes

`rt/edits/cadcraft-rt.py`:

```text
CADCraft RT changes to upstream's CADCraft v0.21.0, in three steps (each also usable alone, in this order):
  arm32     eframe's glow renderer (OpenGL ES through ANGLE) on 32-bit Arm and in the x86 test build (`--cfg
            craft_rt_angle`): Windows RT has no Direct3D 12 or Vulkan, and ANGLE gives the tablets OpenGL ES 2.0,
            below wgpu's minimum. wgpu stays built (with no backend on 32-bit Arm, as for PhotoCraft RT: the
            wgpu patches in rt\build\build.py) because the canvas's GPU path names it; with glow no wgpu render
            state reaches the app, so the canvas draws on its CPU path, which upstream keeps for that case.
            Direct3D 9 first (glutin patch); when ANGLE doesn't start before the app exists, once more in a fresh
            process with its Direct3D 11 renderer (the single-instance socket is AF_UNIX: none on Windows RT 8.1
            or Windows 10 15035, so that start never hands off). Windows RT 8.1 programs at subsystem 6.02.
  identity  CADCraft RT: its own name, folders (%APPDATA%\CADCraft RT: settings, logs, autosave, workspace, and
            eframe's storage too; %LOCALAPPDATA%\CADCraft RT: the single-instance socket), version info and update
            source (github.com/hamed7ir/craft-rt releases).
  debrand   no ArtCraft marks (docs/brand/LICENSE-brand.txt: a published changed version must remove them): About
            says what this build is and points at the fork instead of ArtCraft's site and Discord.
  python -I cadcraft-rt.py <tree> [arm32] [identity] [debrand]   (no step names = all three)
```

## build

from upstream's release tag `v0.21.0`:

```
python -I rt/edits/cadcraft-rt.py <the app's source>
python -I rt/build/build.py cadcraft arm32 --variant thin
```

the setup and the kits: `rt/RECIPE.md`.

## licence

cadcraft is mit or apache 2.0, by its authors. `LICENSE-MIT`, `LICENSE-APACHE` and `NOTICE` here are upstream's.
