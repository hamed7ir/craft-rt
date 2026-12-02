@APP@ neon kit (@VERSION@, built @DATE@)
=====================================

this one has the neon (simd) ports in it, on top of the gpu canvas of the last kit. the arm cpus in surface rt
and surface 2 have neon, but several libraries the apps use only had neon code for 64-bit arm, so on rt they ran
plain one-value-at-a-time code. now these use neon on rt too: jpeg decoding, color management, png/zlib
checksums and compression, text search, svg drawing, scaling the pictures inside pdf files, and the vector
renderer (pdf pages, vector layers).

1. copy this folder to the tablet (any folder you can write to).
2. run run-neon-check.cmd first. it tests the new neon code against the plain code and prints PASS or FAIL for
   each part, and how much faster neon is. it takes a minute or two. it writes neon-check.txt here.
3. then run run.cmd and use @APP@ as usual: open sample-big.png, your own photos (jpeg especially), zoom, scroll,
   try a few filters. it should feel faster than kit 2 / the gpu kit, and look the same.
   run-cpu.cmd starts it with the cpu canvas like kit 2 (to compare the gpu canvas, like the last kit).
4. if something looks wrong or crashes: run-log.cmd, then collect.cmd.
5. close @APP@, run collect.cmd and send me the results folder (zipped). it copies only logs, neon-check.txt and
   system info, no pictures.

what to tell me: surface rt or surface 2, rt 8.1 or win10 15035, the neon-check result (any FAIL?), and if
anything looks different or crashed.

setup: @SETUP@

where things go: this kit runs portable (portable.txt beside the exe), so settings, logs and recovery files stay
in the ...Data folder next to @EXE@; delete the kit folder and they are gone. only the small single-instance
file goes to %LOCALAPPDATA%\@LOCAL@. the official app's folders are never touched.
