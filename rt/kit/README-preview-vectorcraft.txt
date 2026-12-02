@APP@ preview kit (@VERSION@, built @DATE@)
==========================================

the first arm32 build of vectorcraft, the vector illustration app by the artcraft team, for windows rt 8.1 and
windows 10 arm32. it draws with opengl es through angle, like pdfcraft rt, and has the neon ports. it isn't tuned
yet (no thinlto, no pgo): this kit is only to see that it starts and works.

it runs portable from this folder: its settings stay in the VectorCraftData folder next to the program.

1. copy this folder to the tablet and run run.cmd.
2. try it: open sample.svg from this folder, or make a new document. draw with the pen and the shape tools,
   pick colours and gradients, move, scale and rotate things, add some text, try the pencil with a finger or the
   pen, zoom in and out, undo and redo.
3. save it as .vectorcraft, close vectorcraft, open the file again. export a png. open an .svg of your own too.
4. if the window stays empty or looks wrong: close it and try run-d3d11.cmd (angle's direct3d 11 renderer).
5. if something goes wrong: run run-log.cmd, do the same again, close vectorcraft, run collect.cmd and send me the
   results folder (zipped).

either tablet is fine, both is better: the surface rt (rt 8.1) and the surface 2.

what to tell me: which tablet and windows, does it start, how drawing feels, anything broken.
