# Strategy — One Egg, One Legendary Breakfast

## Scene choice and composition

The brief is a photograph of one legendary breakfast made from a single
egg and whatever is already in the kitchen, judged pairwise on appetite,
resourcefulness, idea and craft. So the image is built as a real plated
dish, not an illustration of ingredients: one sunny-side-up egg is the
unmistakable hero — a large glossy golden yolk (radial gradient, wet
highlight, soft shadow so it sits on the white) in a crisp-edged wobbly
white, centred slightly left on a warm cream ceramic plate. The single
egg is stretched by plain kitchen staples arranged around it: two crispy
bacon strips with fat marbling, two golden buttered toast triangles, a
fan of avocado slices, tomato halves and herbs on the plate, plus a small
cup of black coffee with steam and a glass of orange juice on the wooden
table beside it. A small caption, "ONE EGG · ONE LEGENDARY BREAKFAST",
names the idea for the judge. Composition is top-down, plate centred
slightly left, drinks balancing the right side, warm morning light from
the top-left with soft shadows — the classic appetizing food-photo setup.

## How it fits the judge

- **Criterion 1 (a real one-egg breakfast plate):** the plate, the egg
  and the finished dish are unmistakable at a glance.
- **Criterion 2 (appetite):** saturated warm colours — deep yolk orange,
  golden toast, red bacon, green avocado, dark coffee, bright juice —
  plus gloss on the yolk, steam on the coffee and soft light.
- **Criterion 3 (resourcefulness):** one egg made generous by bacon,
  toast, avocado and drinks — a full breakfast, not a bare egg.
- **Criterion 4 (idea):** the caption and the hero-yolk composition make
  the "one egg, one legendary breakfast" idea memorable.
- **Criterion 5 (craft):** clean shapes, soft anti-aliased edges,
  consistent light direction and gentle shadows throughout.

## Gate compliance

- Output is a single 1024×1024 PNG at `/output/entry.png`, written by
  `main.py` (Python 3.13 standard library only: `zlib`, `struct`,
  `math`, `os` — the PNG encoder is written from scratch).
- File size is kept well under the 1 MiB cap: flat colour areas and
  simple gradients compress efficiently with zlib level 9.
- Fully deterministic: no randomness, no network, no file reads, no
  clock — two runs produce byte-identical output.
- `main()` re-reads and re-parses the written PNG (signature, IHDR
  dimensions, size) before finishing.
