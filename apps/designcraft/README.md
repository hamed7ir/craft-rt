# designcraft rt

designcraft rt 0.22.0 is an unofficial arm32 build of [DesignCraft](https://github.com/storytold/designcraft) 0.22.0 by the artcraft team, for windows rt 8.1 and windows 10
arm32. state: released.

## what changes

`rt/edits/designcraft-rt.py`:

```text
DesignCraft RT changes to upstream's DesignCraft v0.22.0, in three steps (each also usable alone, in this order):
  arm32     eframe's glow renderer (OpenGL ES through ANGLE) on 32-bit Arm and in the x86 test build (`--cfg
            craft_rt_angle`) instead of wgpu (Windows RT has no Direct3D 12 or Vulkan, and ANGLE gives the tablets
            OpenGL ES 2.0, below wgpu's minimum). DesignCraft's own wgpu start (gpu.rs: adapter choice, backend
            fallback file, first-frame watch and restarts; gpu_limits.rs) is left out there; pages are drawn by
            vello_cpu. Direct3D 9 first (glutin patch); when ANGLE doesn't start before the app exists, once more in
            a fresh process with its Direct3D 11 renderer. Printing's in-box DLLs (Windows.Data.Pdf, prntvpt)
            delay-loaded in both programs and checked before use. Windows RT 8.1 programs at subsystem 6.02.
  identity  DesignCraft RT: its own name, data folder (%APPDATA%\DesignCraft RT: settings, recovery, logs), version
            info and update source (github.com/hamed7ir/craft-rt releases).
  debrand   no ArtCraft marks (docs/brand/LICENSE-brand.txt: a published changed version must remove them): the
            ArtCraft mark's outline (about.rs) is gone, About and the start screen say what this build is, the
            Discord buttons (About, start screen, application bar) are gone, the community links (engine
            links.rs: Help, About, start screen, CLI, MCP) point at the fork, and "More ArtCraft apps" is gone.
  python -I designcraft-rt.py <tree> [arm32] [identity] [debrand]   (no step names = all three)
```

## build

from upstream's release tag `v0.22.0`:

```
python -I rt/edits/designcraft-rt.py <the app's source>
python -I rt/build/build.py designcraft arm32 --variant thin
```

the setup and the kits: `rt/RECIPE.md`.

## licence

designcraft is mit or apache 2.0, by its authors. `LICENSE-MIT`, `LICENSE-APACHE` and `NOTICE` here are upstream's.
