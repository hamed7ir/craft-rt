# branding/: the readme poster

| file | made by | what |
|---|---|---|
| `poster.png` | `poster/poster.html` + `make-poster.py` | the readme poster, 2880x1299 (7-zip rt's poster layout and purple) |
| `poster/shots/*.jpg` | `../tools/poster-shots.py` and the apps' checks (`../tools/<app>-check.py`) | screenshots of the x86 test builds, which draw like the arm32 ones; made smaller as jpeg |
| `poster/icons/*.png` | copied from each app's `assets/app-icon/hicolor/128x128` | the apps' own icons (mit or apache 2.0) |

again, for new versions: new shots into `poster/shots/`, the versions in `poster/poster.html`, then

```
python -I rt\branding\make-poster.py rt\branding\poster.png <new chrome profile folder>
```

(it renders with headless chrome and a throwaway profile; move the old poster.png away first.)
