# deckcraft rt

deckcraft rt 0.20.0 is an unofficial arm32 build of [DeckCraft](https://github.com/storytold/deckcraft) 0.20.0 by the artcraft team, for windows rt 8.1 and windows 10
arm32. state: released.

## what changes

`rt/edits/deckcraft-rt.py`:

```text
DeckCraft RT changes to upstream's DeckCraft v0.20.0, in three steps (each also usable alone, in this order):
  arm32     eframe's glow renderer (OpenGL ES through ANGLE) on 32-bit Arm and in the x86 test build (`--cfg
            craft_rt_angle`) instead of wgpu (Windows RT has no Direct3D 12 or Vulkan, and ANGLE gives the tablets
            OpenGL ES 2.0, below wgpu's minimum); wgpu is only set up in apps/deckcraft (graphics.rs, main.rs), slides
            are drawn by vello_cpu. Direct3D 9 first (glutin patch); when ANGLE doesn't start before the app exists,
            once more in a fresh process with its Direct3D 11 renderer. Windows RT 8.1 programs at subsystem 6.02.
            (cpal's windows 0.54 is patched for ARM32 in rt\build\build.py; DeckCraft doesn't print.)
  identity  DeckCraft RT: its own name, data folder (%APPDATA%\DeckCraft RT: settings, recovery, dictionary), version
            info and update source (github.com/hamed7ir/craft-rt releases).
  debrand   no ArtCraft marks (docs/brand/LICENSE-brand.txt: a published changed version must remove them): the
            community links (engine/src/links.rs: Help, About, the File view, the CLI, MCP) point at the fork, and
            the "Join ... on Discord" links are gone.
  python -I deckcraft-rt.py <tree> [arm32] [identity] [debrand]   (no step names = all three)
```

## build

from upstream's release tag `v0.20.0`:

```
python -I rt/edits/deckcraft-rt.py <the app's source>
python -I rt/build/build.py deckcraft arm32 --variant thin
```

the setup and the kits: `rt/RECIPE.md`.

## licence

deckcraft is mit or apache 2.0, by its authors. `LICENSE-MIT`, `LICENSE-APACHE` and `NOTICE` here are upstream's.
