@APP@ preview kit (@VERSION@, built @DATE@)
==========================================

the first arm32 build of designcraft, the page layout app by the artcraft team, for windows rt 8.1 and windows 10
arm32. it draws with opengl es through angle, like pdfcraft rt, and has the neon ports. it isn't tuned yet (no
thinlto, no pgo): this kit is only to see that it starts and works.

designcraft has no portable mode here: its settings, recovery copies and logs go to %APPDATA%\@DATA@. delete that
folder to reset it.

1. copy this folder to the tablet and run run.cmd.
2. designcraft draws its own title bar: move the window with it, maximize, restore and resize it, and close it.
3. try it: open sample.designcraft from this folder (or help > sample document). go through the pages, zoom in and
   out, type in a text frame, draw a frame and place a picture, change styles and colours, undo and redo.
4. make a new document, add pages, try the tools with a finger and the pen.
5. save it, close designcraft, open the file again. export a pdf and open it in pdfcraft rt. an .idml of your own
   too if you have one.
6. if you have a printer set up, print a page.
7. if the window stays empty or looks wrong: close it and try run-d3d11.cmd (angle's direct3d 11 renderer).
8. if something goes wrong: run run-log.cmd, do the same again, close designcraft, run collect.cmd and send me the
   results folder (zipped).

either tablet is fine, both is better: the surface rt (rt 8.1) and the surface 2.

what to tell me: which tablet and windows, does it start, does the title bar work, how it feels, anything broken.
