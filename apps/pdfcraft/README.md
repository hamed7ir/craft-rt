# pdfcraft rt

pdfcraft rt 0.22.0 is an unofficial arm32 build of [PdfCraft](https://github.com/storytold/pdfcraft) 0.22.0 by the artcraft team, for windows rt 8.1 and windows 10
arm32. state: released.

## what changes

`rt/edits/pdfcraft-arm32.py`:

```text
PdfCraft RT arm32 build of upstream's PdfCraft v0.22.0 (run first, before pdfcraft-single-instance.py,
pdfcraft-identity.py and pdfcraft-debrand.py): eframe draws with glow, OpenGL ES through ANGLE, on 32-bit Arm and in
the x86 test build of that path (`--cfg craft_rt_angle`): Windows RT has no Direct3D 12 or Vulkan for wgpu, so wgpu
is not built there (eframe's wgpu feature only on other targets, in the app and the UI crate) and the wgpu-only code
(the GPU compositor module, adapter checks, Direct3D 12 presentation) is left out. ANGLE's Direct3D 9 renderer first
(Craft RT's glutin patch); when it doesn't start before the app exists, its Direct3D 11 renderer once more. The
renderer is logged. Windows RT 8.1 programs at subsystem 6.02. The change is the diff
rt\patches\apps\pdfcraft-arm32-0.22.0.patch (made by hand for the 11-27 release; this script applies it).
  python -I pdfcraft-arm32.py <tree>
```

`rt/edits/pdfcraft-single-instance.py`:

```text
PdfCraft RT: single instance on every Windows. Upstream's handoff runs over a Unix domain socket (uds_windows),
which Windows has only since 10 1803: Windows RT 8.1 and Windows 10 build 15035 (the Surface 2's) don't, so every
launch opened its own window there. This swaps the Windows transport for a loopback TCP port plus a token in the
instance file (same private %LOCALAPPDATA% folder, same name); claim_at / hand_off / serve / receive and the
one-line protocol stay as they are. Run once: python -I pdfcraft-single-instance.py <tree>
```

`rt/edits/pdfcraft-identity.py`:

```text
PdfCraft RT identity: own data folders, window title, version info, About notice, update check on the fork.
Run once in the PdfCraft tree (python -I pdfcraft-identity.py <tree>); asserts every edit applies exactly.
```

`rt/edits/pdfcraft-debrand.py`:

```text
PdfCraft RT: no ArtCraft marks (docs/brand/LICENSE-brand.txt: a distributed modified version must remove the
ArtCraft name, wordmark and mark, and may say in plain text that it is based on PdfCraft by the ArtCraft team).
Also: help links to the fork, not to the official community. Run once: python -I pdfcraft-debrand.py <tree>
```

## build

from upstream's release tag `v0.22.0`:

```
python -I rt/edits/pdfcraft-arm32.py <the app's source>
python -I rt/edits/pdfcraft-single-instance.py <the app's source>
python -I rt/edits/pdfcraft-identity.py <the app's source>
python -I rt/edits/pdfcraft-debrand.py <the app's source>
python -I rt/build/build.py pdfcraft arm32 --variant thin --pgo use=<pdfcraft-arm32.profdata from the pgo-profiles release>
```

the setup and the kits: `rt/RECIPE.md`.

## licence

pdfcraft is mit or apache 2.0, by its authors. `LICENSE-MIT`, `LICENSE-APACHE` and `NOTICE` here are upstream's.
