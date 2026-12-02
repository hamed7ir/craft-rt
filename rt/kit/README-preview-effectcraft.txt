@APP@ preview kit (@VERSION@, built @DATE@)
==========================================

the first arm32 build of effectcraft, the motion graphics and visual effects app by the artcraft team, for windows rt
8.1 and windows 10 arm32. it draws with opengl es through angle, like pdfcraft rt, and has the neon ports. frames are
composited and rendered by the cpu here (upstream composites on the gpu with wgpu, which the tablets can't run), so
keep the first tries small: short comps, 720p or less, preview at half or quarter resolution. the sam 2 roto brush
model is not in this build (the classical roto brush and mobilesam are). this is the thinlto build that gets
released (no pgo): if it works for you, it goes out as it is.

effectcraft has no portable mode here: its settings, logs and crash recovery go to %APPDATA%\@DATA@ and its disk
cache to %LOCALAPPDATA%\@DATA@. delete those folders to reset it.

1. copy this folder to the tablet and run run.cmd.
2. open the demo project (file menu or the start screen) and play it. tell me how smooth playback is.
3. make a new comp, add a text layer and a solid, animate the position with two keyframes, add an effect (a blur or
   a glow), play it back.
4. import a short video or a picture of your own and put it in the comp.
5. save the project, close effectcraft, open it again.
6. render a short comp from the render queue as h.264 (720p or smaller) and play the file in another app. tell me
   how long it took.
7. if the window stays empty or looks wrong: close it and try run-d3d11.cmd (angle's direct3d 11 renderer).
8. if something goes wrong: run run-log.cmd, do the same again, close effectcraft, run collect.cmd and send me the
   results folder (zipped).

either tablet is fine, both is better: the surface rt (rt 8.1) and the surface 2.

what to tell me: which tablet and windows, does it start, how playback and rendering feel, anything broken.
