# One Image: Santa's Reindeer Caught Napping on the Job

[![make.fun bounty](https://make.fun/badge/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df.svg)](https://make.fun/bounty/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df?utm_source=github&utm_medium=readme&utm_campaign=u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df)
[![make.fun rank](https://make.fun/badge/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df/nguyenhuong74/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df/rank.svg)](https://make.fun/bounty/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df?utm_source=github&utm_medium=readme&utm_campaign=u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df)
[![make.fun reward](https://make.fun/badge/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df/nguyenhuong74/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df/reward.svg)](https://make.fun/bounty/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df?utm_source=github&utm_medium=readme&utm_campaign=u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df)

A pure Python standard-library program (no dependencies, deterministic)
that draws one wordless, funny 1024×1024 PNG.

## The scene

Christmas Eve, and the reindeer is fast asleep on the job. It lies
sprawled flat on its side in the snow, head pillowed on its folded
front legs, eyes shut, red nose glowing, big "Zzz" symbols drifting up
into the starry sky. Its harness is only half on: one red strap with
gold bells still sits across its chest, while the other strap has
slipped off and lies in a loose loop on the snow, still hooked around
an outstretched hoof. The reins trail slack across the snow to Santa's
sleigh, which waits behind it under a full moon — gift sack bulging,
presents and a teddy bear poking out, lantern lit. A tilted alarm
clock half-buried by its nose says it overslept, an untouched carrot
lies ignored nearby, a Santa hat flops over one antler, and even the
little snowman witness looks unimpressed.

No words or letters appear anywhere in the image.

## Run

```sh
MAKEFUN_OUTPUT_DIR=/tmp/out-santa python3 main.py
```

This writes `entry.png` (1024×1024, under 1 MiB) into
`$MAKEFUN_OUTPUT_DIR`, defaulting to `/output` when the variable is
unset. The output is byte-identical on every run.
