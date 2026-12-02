@APP@ preview kit (@VERSION@, built @DATE@)
==========================================

the first arm32 build of gridcraft, the spreadsheet by the artcraft team, for windows rt 8.1 and windows 10 arm32.
it draws with opengl es through angle, like pdfcraft rt, and has the neon ports. it isn't tuned yet (no thinlto,
no pgo): this kit is only to see that it starts and works.

gridcraft has no portable mode: its settings and logs go to %APPDATA%\@DATA@. delete that folder to reset it.

1. copy this folder to the tablet and run run.cmd.
2. try it: file > new and pick a sample (household budget, quarterly sales dashboard...). type numbers and formulas
   like =sum(b2:b9) or =if(c2>100,"big","small"), fill a column down, sort and filter, add a chart, format some
   cells, undo and redo, scroll a long sheet, zoom in and out.
3. save it as .xlsx, close gridcraft, open the file again. open sales-dashboard.xlsx from this folder too (saved
   by gridcraft rt on the server), and an .xlsx, .csv or .ods of your own if you have one.
4. if the window stays empty or looks wrong: close it and try run-d3d11.cmd (angle's direct3d 11 renderer).
5. if something goes wrong: run run-log.cmd, do the same again, close gridcraft, run collect.cmd and send me the
   results folder (zipped).

either tablet is fine, both is better: the surface rt (rt 8.1) and the surface 2.

what to tell me: which tablet and windows, does it start, how it feels (typing, scrolling), anything broken.
