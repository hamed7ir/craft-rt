# figcraft rt

figcraft rt 0.19.0 is an unofficial arm32 build of [FigCraft](https://github.com/storytold/figcraft) 0.19.0 by the artcraft team, for windows rt 8.1 and windows 10
arm32. state: released.

## what changes

`rt/edits/figcraft-rt.py`:

```text
FigCraft RT changes to upstream's FigCraft v0.19.0, in three steps (each also usable alone, in this order):
  arm32     eframe's glow renderer (OpenGL ES through ANGLE) on 32-bit Arm and in the x86 test build (`--cfg
            craft_rt_angle`): Windows RT has no Direct3D 12 or Vulkan, and ANGLE gives the tablets OpenGL ES 2.0,
            below wgpu's minimum. wgpu stays built (with no backend on 32-bit Arm: the wgpu patches in
            rt\build\build.py) for upstream's graphics plan (graphics.rs), which only restarts on wgpu errors; the
            canvas is drawn on the CPU (figcraft-render). Direct3D 9 first (glutin patch); when ANGLE doesn't start
            before the app exists, once more in a fresh process with its Direct3D 11 renderer, before the plan's own
            error report. Live sessions' TLS and certificate (collab-net) on aws-lc-rs instead of ring there: ring
            has no ARM32 Windows assembly. Windows RT 8.1 programs at subsystem 6.02. (craft-window's
            GetDpiForWindow at craft-libs d00725a: the git patch in rt\build\build.py.)
  identity  FigCraft RT: its own name, settings folder (%APPDATA%\FigCraft RT: preferences, recovery copies,
            plugins; FIGCRAFT_CONFIG_DIR still overrides), version info and update source (github.com/hamed7ir/
            figcraft-rt releases).
  debrand   no ArtCraft marks (docs/brand/LICENSE-brand.txt: a published changed version must remove them): About
            says what this build is and points at the fork instead of ArtCraft's site and Discord; Help opens
            upstream's documentation instead of ArtCraft's app page.
  python -I figcraft-rt.py <tree> [arm32] [identity] [debrand]   (no step names = all three)
```

## build

from upstream's release tag `v0.19.0`:

```
python -I rt/edits/figcraft-rt.py <the app's source>
python -I rt/build/build.py figcraft arm32 --variant thin
```

the setup and the kits: `rt/RECIPE.md`.

## licence

figcraft is mit or apache 2.0, by its authors. `LICENSE-MIT`, `LICENSE-APACHE` and `NOTICE` here are upstream's.
