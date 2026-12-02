# pgo

the arm32 releases are built with these profiles. they're all in one zip, `craft-rt-pgo.zip`, attached to the
`pgo-profiles` release of hamed7ir/craft-rt (too big for git: github takes files up to 100 mb). each app's profile is
`<app>-arm32.profdata` inside it. the counts come from real sessions with a pgo kit on a surface 2 (tegra 4,
windows 10 arm32 15035), merged with `llvm-profdata merge` of llvm-rt 2.4 (the llvm of rustc-rt24):
`tools/pgo-merge.py`.

| file in the zip | size | sha256 | for |
|---|---|---|---|
| `pdfcraft-arm32.profdata` | 67,677,936 bytes | `f6843f8a792765bec21353b22f592e21c8c4ac54dd54355da6ab8ad6ae4be0ea` | pdfcraft rt 0.22.0 (2026-11-27) |
| `photocraft-arm32.profdata` | 74,828,680 bytes | `951ad2f5e26540416e648b8e1fc4f267cae89cbd788d7814bd2e992c53c36eed` | photocraft rt 0.23.1 (2026-11-27) |

the other apps are released with thinlto only: no pgo for now, it doubles the work for every new version. a profile
can come later for the ones we pick, into the same zip. unzip, then for example:

    python -I rt\build\build.py pdfcraft arm32 --variant thin --pgo use=<folder>\pdfcraft-arm32.profdata

the sessions so far:
- pdfcraft: sample.pdf, sample-images.pdf and other pdfs, scrolling, zoom, search, highlights and comments,
  organize pages, save, compress. 203,336 functions with counts; the top ones are hayro's pdf interpreter, the neon
  kernel of vello's drawing (so the neon port ran), zlib-rs and png.
- photocraft: strokes, adjustments, image size, crop, canvas size, a smart object, the big sample picture. 214,072
  functions with counts; the top ones are the layer compositing and the tile writing.

a profile fits the source it was counted on. a function changed since then gets no counts, and rust's names carry
each crate's build hash, which changes with its version, its features and its source. so a new upstream version
needs a new session: the counting build is `build.py <app> arm32 --variant thin --pgo gen --packages app
--no-check`. the pgo builds run one cargo per package (app and cli built together unify features and change the
names), with CARGO_INCREMENTAL=0 in both, which build.py does.
