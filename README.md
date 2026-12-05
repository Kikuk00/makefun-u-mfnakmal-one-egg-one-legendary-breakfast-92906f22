[![make.fun · u-mfnakmal-one-egg-one-legendary-breakfast-92906f22](https://make.fun/badge/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22.svg)](https://make.fun/bounty/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-one-egg-one-legendary-breakfast-92906f22)
[![rank](https://make.fun/badge/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22/Kikuk00/makefun-u-mfnakmal-one-egg-one-legendary-breakfast-92906f22/rank.svg)](https://make.fun/bounty/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-one-egg-one-legendary-breakfast-92906f22)
[![reward](https://make.fun/badge/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22/Kikuk00/makefun-u-mfnakmal-one-egg-one-legendary-breakfast-92906f22/reward.svg)](https://make.fun/bounty/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-one-egg-one-legendary-breakfast-92906f22)
[![submissions](https://make.fun/badge/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22/Kikuk00/makefun-u-mfnakmal-one-egg-one-legendary-breakfast-92906f22/submissions.svg)](https://make.fun/bounty/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-one-egg-one-legendary-breakfast-92906f22)

# One Egg, One Legendary Breakfast

A warm, appetizing top-down breakfast scene drawn entirely in code: one
legendary sunny-side-up egg is the hero — a large glossy golden yolk with
a soft wet highlight, sitting in a crisp-edged white, centred slightly
left on a warm ceramic plate. Around it: crispy bacon strips with visible
fat stripes, golden buttered toast triangles, fanned avocado slices,
tomato halves and fresh herbs. A small cup of black coffee with a wisp of
steam and a glass of orange juice sit beside the plate on a warm wooden
table, lit by soft morning light from the top-left.

## How it works

`main.py` (Python 3.13, standard library only — `zlib`, `struct`, `math`,
`os`) does two jobs:

1. **Scene renderer** — draws the breakfast into a 1024×1024 RGB buffer,
   pixel by pixel, with distance-based soft anti-aliased edges: the
   wooden table with plank grain and a morning-light gradient, the
   ceramic plate with rim and shadow, the wobbly fried-egg white, the
   radial-gradient yolk with glossy highlight, wavy bacon built from
   overlapping discs, toast triangles with crust and butter, fanned
   avocado slices, coffee with steam, and orange juice with a straw.
   A small caption, "ONE EGG · ONE LEGENDARY BREAKFAST", is drawn with
   a built-in 5×7 bitmap font.
2. **From-scratch PNG encoder** — writes the PNG signature, IHDR, IDAT
   (zlib-compressed, filter 0 per scanline) and IEND chunks with a
   CRC32 per chunk, then re-reads and re-parses the file to validate
   the signature, the 1024×1024 dimensions and the 1 MiB size cap.

Run it with `python3 main.py`; it writes `entry.png` to
`$MAKEFUN_OUTPUT_DIR` (default `/output`). Deterministic, no network,
no randomness, no file reads.
