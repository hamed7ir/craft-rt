@APP@ pgo kit (@VERSION@, counting build of @DATE@)
================================================

this is a counting build of @APP@ (with the neon code of the neon-2 kit). while you use it, it counts which code
runs how often, and when you close it, it writes those counts into profiles\. from them i build the release with
pgo: the compiler then lays out and optimises the code that really runs, like for venetium and mdm rt. it runs
slower than a normal build, that's expected. it runs portable: its settings and logs stay in this folder.

one tablet is enough, either one, rt 8.1 or windows 10. the surface 2 is faster, so the minutes go further there.

1. close @APP@ if it's running (also a normal kit copy).
2. run run-pgo.cmd. it checks that counting works (one second), then starts @APP@.
3. use it for 5 to 10 minutes, like normal work:
   - open sample.pdf, sample-images.pdf and a few of your own pdfs: a long text one, one with pictures or a
     scan if you have it.
   - scroll through all the pages, zoom in and out, fit width.
   - search for a word (ctrl+f), select some text and copy it.
   - add a highlight and a comment on a page.
   - organize pages: rotate one, move one, delete one.
   - if one of your pdfs has a form, fill a field.
   - save one as a new file into this kit folder.
   - try a tool from all tools, for example compress a pdf, into this kit folder.
4. close @APP@ with the x of its window (not from task manager). wait until @EXE@ is gone from task manager.
5. run collect-pgo.cmd. there should be one or more count-*.profraw files of several mb.

send back the profiles folder (zip it with 7-zip rt). after that you can delete this kit.
