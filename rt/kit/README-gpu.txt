@APP@ gpu pilot kit (@VERSION@, built @DATE@)
============================================

this one tests the first gpu path for the picture itself. the window and menus were already drawn by the gpu
(opengl es on angle: direct3d 9 on surface rt and surface 2). now the picture on the canvas is drawn by the gpu
too: it goes up once as tiles, and zoom, scroll, rotate, the checkerboard, the pixel grid and the shadow are done
by the gpu. editing (filters, layers, brushes) still works out the picture on the cpu like before.

1. copy this folder to the tablet (any folder you can write to).
2. run run.cmd and open sample-big.png (6000x4000) from the kit, then sample.png and a few of your own photos.
   zoom in and out (pinch, ctrl+wheel or the zoom box), scroll around, try 100 %, 400 %, 1600 % and fit.
   at 1600 % look at the black and white checker squares in the four corners and the middle of sample-big.png:
   every square should be sharp, one picture pixel each, no blur, no gaps or lines between tiles.
   rotate the view too (view menu, rotate view) if you can.
3. then run run-cpu.cmd and do the same. it is the old way (cpu draws the picture). tell me which one feels
   faster when you zoom and scroll, and if anything looks different.
4. if the window or the picture stays black/white/garbled: try run-d3d11.cmd once, then run-log.cmd.
5. close @APP@, run collect.cmd and send me the results folder (zipped). it copies only logs and system info,
   no pictures.

what to tell me: surface rt or surface 2, rt 8.1 or win10 15035, run.cmd vs run-cpu.cmd speed, anything wrong
in the picture (where and at what zoom), and if it crashed.

setup: @SETUP@

where things go: this kit runs portable (portable.txt beside the exe), so settings, logs and recovery files stay
in the ...Data folder next to @EXE@; delete the kit folder and they are gone. only the small single-instance
file goes to %LOCALAPPDATA%\@LOCAL@. the official app's folders are never touched.
