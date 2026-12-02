@APP@ preview kit (@VERSION@, built @DATE@)
==========================================

the first arm32 build of wordcraft, the word processor by the artcraft team, for windows rt 8.1 and windows 10 arm32.
it draws with opengl es through angle, like pdfcraft rt, and has the neon ports. it isn't tuned yet (no thinlto,
no pgo): this kit is only to see that it starts and works.

wordcraft has no portable mode: its settings, logs and recovery copies go to %APPDATA%\@DATA@. delete that folder
to reset it.

1. copy this folder to the tablet and run run.cmd.
2. try it: type a few paragraphs, make some text bold and italic, pick a heading style, a bullet list, a table,
   insert a picture, change the page margins or orientation, find and replace, undo and redo, zoom in and out,
   scroll a long document.
3. save it as .docx, close wordcraft, open the file again. open sample.docx from this folder too (saved by
   wordcraft rt on the server), and a .docx, .odt or .rtf of your own if you have one.
4. if the window stays empty or looks wrong: close it and try run-d3d11.cmd (angle's direct3d 11 renderer).
5. if something goes wrong: run run-log.cmd, do the same again, close wordcraft, run collect.cmd and send me the
   results folder (zipped).

either tablet is fine, both is better: the surface rt (rt 8.1) and the surface 2.

what to tell me: which tablet and windows, does it start, how typing and scrolling feel, anything broken.
