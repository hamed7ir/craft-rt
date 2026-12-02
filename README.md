# craft rt

![craft rt: 13 craft apps for surface rt and surface 2 on windows rt 8.1 and windows 10 arm32](rt/branding/poster.png)

arm32 builds of the craft apps for windows rt 8.1 and windows 10 arm32 (surface rt, surface 2 and other 32-bit arm
tablets). unofficial: not made by storytold or the artcraft team. each app is based on the app of the same name by
the artcraft team.

the apps draw with opengl es through angle (the tablets have no direct3d 12 or vulkan), have neon ports of the hot
code, and keep their settings in their own folders, so they never mix with an official build. they are thinlto
builds (pdfcraft and photocraft with pgo too), tested on a surface 2.

## apps

| app | based on | state |
|---|---|---|
| [pdfcraft rt](apps/pdfcraft) | [pdfcraft](https://github.com/storytold/pdfcraft) 0.22.0 | released |
| [photocraft rt](apps/photocraft) | [photocraft](https://github.com/storytold/photocraft) 0.23.1 | released |
| [gridcraft rt](apps/gridcraft) | [gridcraft](https://github.com/storytold/gridcraft) 0.20.0 | released |
| [wordcraft rt](apps/wordcraft) | [wordcraft](https://github.com/storytold/wordcraft) 0.19.1 | released |
| [deckcraft rt](apps/deckcraft) | [deckcraft](https://github.com/storytold/deckcraft) 0.20.0 | released |
| [vectorcraft rt](apps/vectorcraft) | [vectorcraft](https://github.com/storytold/vectorcraft) 0.24.1 | released |
| [soundcraft rt](apps/soundcraft) | [soundcraft](https://github.com/storytold/soundcraft) 0.21.0 | released |
| [designcraft rt](apps/designcraft) | [designcraft](https://github.com/storytold/designcraft) 0.22.0 | released |
| [cadcraft rt](apps/cadcraft) | [cadcraft](https://github.com/storytold/cadcraft) 0.21.0 | released |
| [lightcraft rt](apps/lightcraft) | [lightcraft](https://github.com/storytold/lightcraft) 0.22.0 | released |
| [figcraft rt](apps/figcraft) | [figcraft](https://github.com/storytold/figcraft) 0.19.0 | released |
| [filmcraft rt](apps/filmcraft) | [filmcraft](https://github.com/storytold/filmcraft) 0.21.0 | released |
| [effectcraft rt](apps/effectcraft) | [effectcraft](https://github.com/storytold/effectcraft) 0.26.0 | released |

downloads are on the [releases](../../releases) page: one release per app version, named like `pdfcraft-rt-0.22.0`.
each has a setup (per user, no admin needed) and SHA256SUMS. the apps look here for their own new versions. the pgo
profiles of pdfcraft and photocraft are in one zip on the `pgo-profiles` release.

if you installed pdfcraft rt 0.22.0 or photocraft rt 0.23.1 from their old repositories (pdfcraft-rt, photocraft-rt):
install them again from here once. those first builds looked for updates there, and those repositories are gone.

## what's here

- `rt/`: everything that turns an app's upstream release into its rt build: the build script, the scripts that make
  the app changes, the patches for crates, the setup, the device kits, the checks and this page's poster. how to
  build: `rt/RECIPE.md`.
- `apps/<app>/`: what changes in that app, its upstream version, and its licence files.

there is no copy of the apps' source here: a build starts from the upstream release tag, and the app's edit scripts
in `rt/edits/` make the rt changes.

## licences

the apps are mit or apache 2.0, by their authors; their licence files are in `apps/<app>/`. this repository's own
files are mit or apache 2.0 too. the patches keep the licences of the crates they change. angle (in the downloads)
is bsd. the artcraft name, wordmark and mark are the artcraft team's trademarks: none of the rt builds carry them.
the poster shows the apps' own icons, which are mit or apache 2.0 like the apps.

problems with an rt build go to this repository's issues, not to the upstream apps.
