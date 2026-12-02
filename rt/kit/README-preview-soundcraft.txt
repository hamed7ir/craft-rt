@APP@ preview kit (@VERSION@, built @DATE@)
==========================================

the first arm32 build of soundcraft, the audio workstation by the artcraft team, for windows rt 8.1 and windows 10
arm32. it draws with opengl es through angle, like pdfcraft rt, and has the neon ports. it isn't tuned yet (no
thinlto, no pgo): this kit is only to see that it starts and works.

soundcraft has no portable mode here: its settings, autosave copies and logs go to %APPDATA%\@DATA@. delete that
folder to reset it.

1. copy this folder to the tablet and run run.cmd.
2. try it: import sample.wav from this folder (file menu, or drag it in), press play and listen. add a track, move
   and cut clips, try the mixer (volume, pan, mute, solo) and add an effect.
3. record a little from the microphone (arm a track, then record). sound and recording go through windows' audio.
4. if you have a midi keyboard, plug it in: it should show up in setup > midi > midi input devices and play.
5. save the session (.scraft), close soundcraft, open it again. bounce the mix to a wav and play that in another app.
6. if the sound crackles or stops: try a bigger buffer size in setup > playback engine and tell me which size works.
7. if the window stays empty or looks wrong: close it and try run-d3d11.cmd (angle's direct3d 11 renderer).
8. if something goes wrong: run run-log.cmd, do the same again, close soundcraft, run collect.cmd and send me the
   results folder (zipped).

either tablet is fine, both is better: the surface rt (rt 8.1) and the surface 2.

what to tell me: which tablet and windows, does it start, is the sound clean, does recording and midi work, anything
broken.
