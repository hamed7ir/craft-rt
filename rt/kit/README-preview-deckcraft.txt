@APP@ preview kit (@VERSION@, built @DATE@)
==========================================

the first arm32 build of deckcraft, the presentation app by the artcraft team, for windows rt 8.1 and windows 10
arm32. it draws with opengl es through angle, like pdfcraft rt, and has the neon ports. it isn't tuned yet (no
thinlto, no pgo): this kit is only to see that it starts and works.

deckcraft has no portable mode here: its settings and recovery copies go to %APPDATA%\@DATA@. delete that folder
to reset it.

1. copy this folder to the tablet and run run.cmd.
2. try it: open sample.pptx from this folder, add a slide, type a title and some bullets, insert a picture and a
   shape, change the theme or the layout, move and resize things, undo and redo.
3. play the slide show (f5) and click through it. if you have a video or a sound file, insert it on a slide and
   play it in the show: that's the new part for the tablets (sound through windows' audio, video decoded by the
   cpu, so a small video is a better first try).
4. save as .pptx, close deckcraft, open the file again. a .pptx of your own too if you have one.
5. if the window stays empty or looks wrong: close it and try run-d3d11.cmd (angle's direct3d 11 renderer).
6. if something goes wrong: run run-log.cmd, do the same again, close deckcraft, run collect.cmd and send me the
   results folder (zipped).

either tablet is fine, both is better: the surface rt (rt 8.1) and the surface 2.

what to tell me: which tablet and windows, does it start, how it feels, does sound or video play, anything broken.
