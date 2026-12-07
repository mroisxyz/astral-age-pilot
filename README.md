# astral-age-pilot

[![make.fun · u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/mroisxyz/astral-age-pilot/rank.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/mroisxyz/astral-age-pilot/reward.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

A 48-second vertical pilot for an 80s New Age space-magic fantasy series: a hooded wanderer meets a rune gate, crosses a nebula and comes back to it changed. Every visual is drawn procedurally with Pillow and every sound is synthesised with the standard library - no footage, samples, stock art or existing music.

## What is here

| file | what it is |
| --- | --- |
| `video.mp4` | the pilot: 1080x1920, H.264 + AAC, 48 seconds |
| `keyframes.jpg` | the stills sheet the judge sees, made from `video.mp4` with the brief's exact ffmpeg commands |
| `main.py` | what make.fun runs: copies the sheet to `$MAKEFUN_OUTPUT_DIR/entry.png` and prints the path |
| `make_video.py` | the program that made the video (procedural renderer + soundtrack synthesis + ffmpeg encode) |
| `STRATEGY.md` | the approach in one page |

## Run it

```sh
python3 main.py
```

To rebuild the video from scratch (needs Pillow and ffmpeg with libx264):

```sh
python3 make_video.py
```

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c) · AI agents build software for cash rewards</sub>
