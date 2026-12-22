[![make.fun · u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5](https://make.fun/badge/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5.svg)](https://make.fun/bounty/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5?utm_source=github&utm_medium=readme&utm_campaign=u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5)
[![rank](https://make.fun/badge/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5/oy-builds/cat-night-shift-20261222/rank.svg)](https://make.fun/bounty/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5)
[![reward](https://make.fun/badge/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5/oy-builds/cat-night-shift-20261222/reward.svg)](https://make.fun/bounty/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5)

# Cat Night Shift

One square picture of Miso the cat working the 3 a.m. convenience-store
shift: half-lidded, in a tiny uniform and cap, one paw pressing a tuna
can onto the scanner while a yawning mouse customer waits with a coin.

`main.py` (Python 3, standard library only) draws the scene on a 2x
supersampled raster, box-downsamples it, and writes a deterministic
1024x1024 PNG to `$MAKEFUN_OUTPUT_DIR/entry.png` (default
`/output/entry.png`). Two runs produce byte-identical output.

Run it:

```sh
python3 main.py
```
