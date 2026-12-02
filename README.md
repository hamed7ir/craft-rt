# craft rt

arm32 builds of the craft apps for windows rt 8.1 and windows 10 arm32 (surface rt, surface 2 and other 32-bit arm
tablets). unofficial: not made by storytold or the artcraft team. each app is based on the app of the same name by
the artcraft team.

the apps draw with opengl es through angle (the tablets have no direct3d 12 or vulkan), have neon ports of the hot
code, and keep their settings in their own folders, so they never mix with an official build.

## apps

| app | based on | state |
|---|---|---|
| [pdfcraft rt](apps/pdfcraft) | [pdfcraft](https://github.com/storytold/pdfcraft) 0.22.0 | released |
| [photocraft rt](apps/photocraft) | [photocraft](https://github.com/storytold/photocraft) 0.23.1 | released |
| [gridcraft rt](apps/gridcraft) | [gridcraft](https://github.com/storytold/gridcraft) 0.20.0 | testing |
| [wordcraft rt](apps/wordcraft) | [wordcraft](https://github.com/storytold/wordcraft) 0.19.1 | testing |
| [deckcraft rt](apps/deckcraft) | [deckcraft](https://github.com/storytold/deckcraft) 0.20.0 | testing |
| [vectorcraft rt](apps/vectorcraft) | [vectorcraft](https://github.com/storytold/vectorcraft) 0.24.1 | testing |
| [soundcraft rt](apps/soundcraft) | [soundcraft](https://github.com/storytold/soundcraft) 0.21.0 | testing |
| [designcraft rt](apps/designcraft) | [designcraft](https://github.com/storytold/designcraft) 0.22.0 | testing |
| [cadcraft rt](apps/cadcraft) | [cadcraft](https://github.com/storytold/cadcraft) 0.21.0 | testing |
| [lightcraft rt](apps/lightcraft) | [lightcraft](https://github.com/storytold/lightcraft) 0.22.0 | testing |
| [figcraft rt](apps/figcraft) | [figcraft](https://github.com/storytold/figcraft) 0.19.0 | testing |

downloads are on the [releases](../../releases) page: one release per app version, named like `pdfcraft-rt-0.22.0`.
each has a setup (per user, no admin needed) and SHA256SUMS. the apps look here for their own new versions. the pgo
profiles the releases are built with are in one zip on the `pgo-profiles` release.

## what's here

- `rt/`: everything that turns an app's upstream release into its rt build: the build script, the scripts that make
  the app changes, the patches for crates, the setup, the device kits and the checks. how to build: `rt/RECIPE.md`.
- `apps/<app>/`: what changes in that app, its upstream version, and its licence files.

there is no copy of the apps' source here: a build starts from the upstream release tag, and the app's edit script
in `rt/edits/` makes the rt changes.

## licences

the apps are mit or apache 2.0, by their authors; their licence files are in `apps/<app>/`. this repository's own
files are mit or apache 2.0 too. the patches keep the licences of the crates they change. angle (in the downloads)
is bsd. the artcraft name, wordmark and mark are the artcraft team's trademarks: none of the rt builds carry them.

problems with an rt build go to this repository's issues, not to the upstream apps.
