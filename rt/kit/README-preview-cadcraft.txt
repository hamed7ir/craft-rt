@APP@ preview kit (@VERSION@, built @DATE@)
==========================================

the first arm32 build of cadcraft, the cad and drafting app by the artcraft team, for windows rt 8.1 and windows 10
arm32. it draws with opengl es through angle, like pdfcraft rt, and has the neon ports. the drawing area is drawn
by the cpu here (upstream draws it on the gpu with wgpu, which the tablets can't run). it isn't tuned yet (no
thinlto, no pgo): this kit is only to see that it starts and works.

cadcraft has no portable mode here: its settings, autosave files and logs go to %APPDATA%\@DATA@. delete that
folder to reset it.

1. copy this folder to the tablet and run run.cmd.
2. try it: open sample.dxf from this folder (or help > open sample drawing). pan and zoom with a finger, the pen and
   the mouse wheel, select things, move and copy them.
3. draw: lines, circles, rectangles, text and dimensions, from the tool sets panel and the draw menu, and by typing
   commands at the command line (like "circle" or "line"). undo and redo.
4. save as .dwg and .dxf, close cadcraft, open the files again. a .dwg or .dxf of your own too if you have one.
5. tell me how smooth pan and zoom feel on a big drawing: that's the part the cpu draws.
6. if the window stays empty or looks wrong: close it and try run-d3d11.cmd (angle's direct3d 11 renderer).
7. if something goes wrong: run run-log.cmd, do the same again, close cadcraft, run collect.cmd and send me the
   results folder (zipped).

either tablet is fine, both is better: the surface rt (rt 8.1) and the surface 2.

what to tell me: which tablet and windows, does it start, how pan and zoom feel, anything broken.
