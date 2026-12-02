@APP@ pgo kit (@VERSION@, counting build of @DATE@)
==================================================

this is a counting build of @APP@ (with the gpu canvas and the neon code of the neon-2 kit). while you use it,
it counts which code runs how often, and when you close it, it writes those counts into profiles\. from them i
build the release with pgo: the compiler then lays out and optimises the code that really runs, like for
venetium and mdm rt. it runs slower than a normal build, that's expected. it runs portable: its settings and
logs stay in this folder.

one tablet is enough, either one, rt 8.1 or windows 10. the surface 2 is faster, so the minutes go further there.

1. close @APP@ if it's running (also a normal kit copy).
2. run run-pgo.cmd. it checks that counting works (one second), then starts @APP@.
3. use it for 5 to 10 minutes, like normal work:
   - open sample-big.png, sample.png and 3 or 4 of your own photos (jpeg from a camera or phone, a png
     screenshot).
   - zoom in and out (pinch or ctrl+wheel), scroll around, fit the window, 100 %.
   - on a photo: adjustments like levels, curves, hue/saturation, brightness/contrast (move the sliders, ok).
   - filters: a gaussian blur, a sharpen or unsharp mask.
   - layers: a new layer, a few brush strokes, change its blend mode and opacity, a text layer.
   - a rectangle selection, crop to it. image size: make one picture half as big.
   - undo and redo a few times.
   - save one picture as png and one as jpeg, into this kit folder.
   - file > new, draw a bit, close it without saving.
4. close @APP@ with the x of its window (not from task manager). wait until @EXE@ is gone from task manager.
5. run collect-pgo.cmd. there should be one or more count-*.profraw files of several mb.

send back the profiles folder (zip it with 7-zip rt). after that you can delete this kit.
