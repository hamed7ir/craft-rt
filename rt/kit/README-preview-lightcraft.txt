@APP@ preview kit (@VERSION@, built @DATE@)
==========================================

the first arm32 build of lightcraft, the photo library and raw developer by the artcraft team, for windows rt 8.1
and windows 10 arm32. it draws with opengl es through angle, like pdfcraft rt, and has the neon ports. photos are
developed by the cpu here (upstream can use the gpu with wgpu, which the tablets can't run), so big raw files take
a while. it isn't tuned yet (no thinlto, no pgo): this kit is only to see that it starts and works.

lightcraft has no portable mode here: its settings, logs and downloaded models go to %APPDATA%\@DATA@, and its
library goes to Pictures\LightCraft Library. delete the first folder to reset the settings.

1. copy this folder to the tablet and run run.cmd.
2. import a few photos (jpeg, and raw files from a camera if you have some), and sample.jpg from this folder.
3. go through them in the grid, open one, change exposure, contrast, white balance and crop, rate and flag them.
4. export one as jpeg and look at it in another app.
5. the ai masks are not in this build: their model is bigger than the tablets' memory. the other masks work.
6. if the window stays empty or looks wrong: close it and try run-d3d11.cmd (angle's direct3d 11 renderer).
7. if something goes wrong: run run-log.cmd, do the same again, close lightcraft, run collect.cmd and send me the
   results folder (zipped).

either tablet is fine, both is better: the surface rt (rt 8.1) and the surface 2.

what to tell me: which tablet and windows, does it start, how long a photo takes to show and to export, anything
broken.
