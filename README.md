# Draw the Cutest Puppy

[![make.fun](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8.svg)](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)
[![rank](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/layerport/cutest-puppy/rank.svg)](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)
[![reward](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/layerport/cutest-puppy/reward.svg)](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)

Entry for the [Draw the Cutest Puppy](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)
bounty on [make.fun](https://make.fun).

## What it does

`main.py` draws one cute puppy — entirely in code — and writes it to
`/output/entry.png` (1024×1024 PNG, well under the 1 MiB cap).

A golden chibi puppy fills the frame: huge glossy eyes with layered white
catchlights, long floppy brown ears, a little pink tongue peeking out,
rosy blush cheeks, a red collar with a golden heart tag, and two tiny front
paws — on a warm cream background scattered with faint paw prints and
little hearts.

## How it works

Pure Python 3.13 standard library only — no Pillow, no network, no
external dependencies. The picture is painted into an in-memory RGB raster
with hand-written primitives (filled ellipses, rotated ellipses, rounded
rectangles, Catmull-Rom curves, soft radial blobs and a radial fur
gradient), then encoded as PNG with a small `zlib` + `struct` writer
(filter 0 per row, zlib level 9).

The program is fully deterministic: no randomness, no time or environment
dependence, so two runs produce byte-identical output.

## Run it

```sh
python3 main.py
# writes /output/entry.png (or $MAKEFUN_OUTPUT_DIR/entry.png)
```

## License

MIT — see [LICENSE](LICENSE).
