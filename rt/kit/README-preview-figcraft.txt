@APP@ preview kit (@VERSION@, built @DATE@)
==========================================

the first arm32 build of figcraft, the interface design and prototyping app by the artcraft team, for windows rt
8.1 and windows 10 arm32. it draws with opengl es through angle, like pdfcraft rt, and has the neon ports. it isn't
tuned yet (no thinlto, no pgo): this kit is only to see that it starts and works.

figcraft has no portable mode here: its settings, recovery copies and plugins go to %APPDATA%\@DATA@. delete that
folder to reset it.

1. copy this folder to the tablet and run run.cmd.
2. figcraft draws its own title bar: move the window with it, maximize, restore and resize it, and close it.
3. try it: open sample.figcraft from this folder, or start from a template on the home screen. add frames,
   rectangles, text and images, move and resize them with a finger and the pen, change colours and fonts, try auto
   layout and components, undo and redo.
4. play a prototype (the play button) and click through it.
5. save it, close figcraft, open the file again. export a png and an svg. open an .svg of your own too.
6. if the window stays empty or looks wrong: close it and try run-d3d11.cmd (angle's direct3d 11 renderer).
7. if something goes wrong: run run-log.cmd, do the same again, close figcraft, run collect.cmd and send me the
   results folder (zipped).

either tablet is fine, both is better: the surface rt (rt 8.1) and the surface 2.

what to tell me: which tablet and windows, does it start, does the title bar work, how it feels, anything broken.
