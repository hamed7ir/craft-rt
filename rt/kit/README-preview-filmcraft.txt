@APP@ preview kit (@VERSION@, built @DATE@)
==========================================

the first arm32 build of filmcraft, the video editor by the artcraft team, for windows rt 8.1 and windows 10 arm32.
it draws with opengl es through angle, like pdfcraft rt, and has the neon ports. video is decoded, composited and
exported by the cpu here (upstream composites on the gpu with wgpu, which the tablets can't run), so keep the first
tries small: short clips, 720p or less. speech to text and the ai voices are not in this build. this is the thinlto
build that gets released (no pgo): if it works for you, it goes out as it is.

filmcraft has no portable mode here: its settings, autosave copies and logs go to %APPDATA%\@DATA@. delete that
folder to reset it.

1. copy this folder to the tablet and run run.cmd.
2. open the demo project (file menu or the start screen) and play it. tell me how smooth playback is.
3. import a short video of your own (from the tablet's camera is good), put it on the timeline, cut it, add a title
   and a transition, change the volume, play it back.
4. save the project, close filmcraft, open it again.
5. export a short part as mp4 (h.264, 720p or smaller) and play the file in another app. tell me how long it took.
6. if the window stays empty or looks wrong: close it and try run-d3d11.cmd (angle's direct3d 11 renderer).
7. if something goes wrong: run run-log.cmd, do the same again, close filmcraft, run collect.cmd and send me the
   results folder (zipped).

either tablet is fine, both is better: the surface rt (rt 8.1) and the surface 2.

what to tell me: which tablet and windows, does it start, how playback and export feel, anything broken.
