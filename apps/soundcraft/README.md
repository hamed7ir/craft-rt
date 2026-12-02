# soundcraft rt

soundcraft rt 0.21.0 is an unofficial arm32 build of [SoundCraft](https://github.com/storytold/soundcraft) 0.21.0 by the artcraft team, for windows rt 8.1 and windows 10
arm32. state: released.

## what changes

`rt/edits/soundcraft-rt.py`:

```text
SoundCraft RT changes to upstream's SoundCraft v0.21.0, in three steps (each also usable alone, in this order):
  arm32     eframe's glow renderer (OpenGL ES through ANGLE) on 32-bit Arm and in the x86 test build (`--cfg
            craft_rt_angle`) instead of wgpu (Windows RT has no Direct3D 12 or Vulkan, and ANGLE gives the tablets
            OpenGL ES 2.0, below wgpu's minimum); wgpu is only set up in apps/soundcraft (graphics.rs, main.rs), the
            timeline and mixer are plain egui. Direct3D 9 first (glutin patch); when ANGLE doesn't start before the
            app exists, once more in a fresh process with its Direct3D 11 renderer. Windows RT 8.1 programs at
            subsystem 6.02. (cpal's and midir's windows 0.62 and accesskit_windows 0.35.2 are patched in
            rt\build\build.py; SoundCraft doesn't print.)
  identity  SoundCraft RT: its own name, data folder (%APPDATA%\SoundCraft RT: preferences, autosave, presets, logs),
            version info and update source (github.com/hamed7ir/craft-rt releases).
  debrand   no ArtCraft marks (docs/brand/LICENSE-brand.txt: a published changed version must remove them): About
            says what this build is and points at the fork instead of ArtCraft's site and Discord.
  python -I soundcraft-rt.py <tree> [arm32] [identity] [debrand]   (no step names = all three)
```

## build

from upstream's release tag `v0.21.0`:

```
python -I rt/edits/soundcraft-rt.py <the app's source>
python -I rt/build/build.py soundcraft arm32 --variant thin
```

the setup and the kits: `rt/RECIPE.md`.

## licence

soundcraft is mit or apache 2.0, by its authors. `LICENSE-MIT`, `LICENSE-APACHE` and `NOTICE` here are upstream's.
