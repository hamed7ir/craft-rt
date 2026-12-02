@APP@ release candidate (@VERSION@, built @DATE@)
===================================================

this is what i'd release: the gpu canvas, the neon code, and pgo from your counting session (the compiler laid
out and optimised the code you used there). it should be the fastest one so far, and the exe got 9 mb smaller.

1. copy this folder to the tablet. it runs portable from here (settings and logs stay in this folder), or
   install it with the setup.
2. run run-neon-check.cmd once. it tests the neon code against plain code, prints pass or fail for each part
   and how much faster neon is, and writes neon-check.txt. it didn't come back last time, i'd like to see it.
3. run run.cmd and use @APP@ like in the counting session: photos and sample-big.png, zoom and scroll,
   adjustments, filters, layers, the brush, crop, image size, export. compare with the neon-2 kit if you still
   have it. run-cpu.cmd starts it with the cpu canvas, to compare the gpu canvas.
4. the setup (@SETUP@) installs for your user only (no admin): start menu, "open with" for pictures, and an
   uninstall entry in apps. it keeps settings in %APPDATA%\@APP@, not in this folder.
5. if something goes wrong: run-log.cmd, then collect.cmd, and send me the results folder (zipped).

if you can, try it on the surface rt too: so far only the surface 2 ran the gpu canvas and the neon code.

what to tell me: which tablet and windows, the neon-check result, faster or not, anything broken.
