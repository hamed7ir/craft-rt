# effectcraft rt

effectcraft rt 0.26.0 is an unofficial arm32 build of [EffectCraft](https://github.com/storytold/effectcraft) 0.26.0 by the artcraft team, for windows rt 8.1 and windows 10
arm32. state: released.

## what changes

`rt/edits/effectcraft-rt.py`:

```text
EffectCraft RT changes to upstream's EffectCraft v0.26.0, in three steps (each also usable alone, in this order):
  arm32     eframe's glow renderer (OpenGL ES through ANGLE) on 32-bit Arm and in the x86 test build (`--cfg
            craft_rt_angle`): Windows RT has no Direct3D 12 or Vulkan, and ANGLE gives the tablets OpenGL ES 2.0,
            below wgpu's minimum. wgpu stays built (with no backend on 32-bit Arm: the wgpu patches in
            rt\build\build.py) for the code that names it; with glow no wgpu render state reaches the app, so the
            viewer, previews and exports composite on EffectCraft's CPU renderer, which upstream keeps as the
            reference for its GPU compositor. The glow switch is in the UI crate too, so effectcraft-cli (it links
            that crate, and PGO builds compile it alone) gets the same eframe. Direct3D 9 first (glutin patch); when
            ANGLE doesn't start before the app exists, once more in a fresh process with its Direct3D 11
            renderer, before upstream's failure message. The SAM 2 Roto Brush model (candle, whose NEON code is
            64-bit Arm only) is left out there, as upstream does for the web: the classical engine and MobileSAM
            stay. Windows RT 8.1 programs at subsystem 6.02. (sysinfo 0.37's ntapi reads and craft-window's
            GetDpiForWindow at craft-libs 8fa4db6: the patches in rt\build\build.py.)
  identity  EffectCraft RT: its own name, folders (%APPDATA%\EffectCraft RT: settings, logs, crash recovery;
            %LOCALAPPDATA%\EffectCraft RT: the disk cache), version info and update source
            (github.com/hamed7ir/craft-rt releases).
  debrand   no ArtCraft marks (docs/brand/LICENSE-brand.txt: a published changed version must remove them): the
            ArtCraft mark (the Tools bar's About button, About) is EffectCraft's own app icon instead, nothing of the
            mark embedded; the header's Discord pill is gone; About says what this build is; the community links
            (Help, About, the start screen) point at the fork, the other apps at their Craft RT pages.
  python -I effectcraft-rt.py <tree> [arm32] [identity] [debrand]   (no step names = all three)
```

## build

from upstream's release tag `v0.26.0`:

```
python -I rt/edits/effectcraft-rt.py <the app's source>
python -I rt/build/build.py effectcraft arm32 --variant thin
```

the setup and the kits: `rt/RECIPE.md`.

## licence

effectcraft is mit or apache 2.0, by its authors. `LICENSE-MIT`, `LICENSE-APACHE` and `NOTICE` here are upstream's.
