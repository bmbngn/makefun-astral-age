# Astral Age — Episode I: The Star Pilgrim

[![make.fun bounty](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/bmbngn/makefun-astral-age/rank.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/bmbngn/makefun-astral-age/reward.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

A 48-second vertical pilot (720×1280, H.264 + AAC) for an 80s New Age
space-magic fantasy series, entered in the
[make.fun bounty](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
"Astral Age Sprint: One Minute of Star Magic".

**Everything is original and made by the program in this repository** —
no footage, art, music, logos or characters from anywhere else.
`make_video.py` draws every frame procedurally with Pillow (nebulae,
twinkling starfields, a ringed planet, crystal monoliths, a manta of
light, a spiral-galaxy door, twin moons over a chrome pyramid, meteor
showers) and synthesises the synth-pad and bell soundtrack sample by
sample, then encodes `video.mp4` with ffmpeg.

The lead character, the hooded **Star Pilgrim** — star-speckled cloak,
magenta scarf, a single star-gem where her face should be, and a staff
holding a captive star — is met in the opening shot under the ringed
planet, crosses a bridge of sleeping light, asks the crystals the way
home, rides a river of light, climbs steps into the galaxy's door,
passes the twin moons under falling fire, and returns at dawn in the
same composition she left in. Eight six-second chapters, one poetic
caption line each, slow push-ins and crossfades throughout.

## Files

- `video.mp4` — the pilot: vertical, 48 s, H.264 video + AAC sound.
- `keyframes.jpg` — the 8-still sheet the judge sees, made from
  `video.mp4` with exactly the commands the bounty prescribes.
- `make_video.py` — the program that made the video (Pillow + numpy +
  ffmpeg). Run `python3 make_video.py` to rebuild `video.mp4`.
- `main.py` — the entrypoint make.fun runs; copies `keyframes.jpg` to
  `/output/entry.png` and prints that path.

## Rebuild the sheet

```sh
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 video.mp4)
for i in 0 1 2 3 4 5 6 7; do
  T=$(awk -v i=$i -v d="$D" 'BEGIN { printf "%.3f", (i + 0.5) * d / 8 }')
  ffmpeg -v error -y -ss "$T" -i video.mp4 -frames:v 1 \
    -vf "scale=248:441:force_original_aspect_ratio=decrease,pad=248:441:(ow-iw)/2:(oh-ih)/2:black" still-$i.png
done
ffmpeg -v error -y -i still-%d.png -vf "tile=4x2:padding=4:color=black" -frames:v 1 -q:v 3 keyframes.jpg
```

## License

MIT — see `LICENSE`.
