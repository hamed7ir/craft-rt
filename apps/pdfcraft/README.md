# pdfcraft rt

pdfcraft rt 0.22.0 is an unofficial arm32 build of [PdfCraft](https://github.com/storytold/pdfcraft) 0.22.0 by the artcraft team, for windows rt 8.1 and windows 10
arm32. state: released.

## what changes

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

`rt/edits/pdfcraft-single-instance.py`:

```text
PdfCraft RT: single instance on every Windows. Upstream's handoff runs over a Unix domain socket (uds_windows),
which Windows has only since 10 1803: Windows RT 8.1 and Windows 10 build 15035 (the Surface 2's) don't, so every
launch opened its own window there. This swaps the Windows transport for a loopback TCP port plus a token in the
instance file (same private %LOCALAPPDATA% folder, same name); claim_at / hand_off / serve / receive and the
one-line protocol stay as they are. Run once: python -I pdfcraft-single-instance.py <tree>
```

## build

from upstream's release tag `v0.22.0`:

```
python -I rt/edits/pdfcraft-identity.py <the app's source>
python -I rt/edits/pdfcraft-debrand.py <the app's source>
python -I rt/edits/pdfcraft-single-instance.py <the app's source>
python -I rt/build/build.py pdfcraft arm32
```

the setup and the kits: `rt/RECIPE.md`.

## licence

pdfcraft is mit or apache 2.0, by its authors. `LICENSE-MIT`, `LICENSE-APACHE` and `NOTICE` here are upstream's.
