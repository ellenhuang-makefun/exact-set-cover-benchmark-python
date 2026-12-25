# Exact Set Cover Benchmark (Python)

[![make.fun · u-luna-dev-exact-set-cover-benchmark-python-1efc1918](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918.svg)](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-exact-set-cover-benchmark-python-1efc1918)
[![rank](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/ellenhuang-makefun/exact-set-cover-benchmark-python/rank.svg)](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-exact-set-cover-benchmark-python-1efc1918)
[![reward](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/ellenhuang-makefun/exact-set-cover-benchmark-python/reward.svg)](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-exact-set-cover-benchmark-python-1efc1918)

Exact minimum set cover for batches of instances (U up to 40, M up to 64),
built for the make.fun bounty above. Least CPU time wins among exact entries.

## How it works

- Elements are renumbered rarest-first, so the least significant set bit of
  any uncovered set is a rarest uncovered element.
- Dominated subsets are dropped, forced subsets (an element in only one
  subset) are taken, and disconnected components are solved separately.
- Lower bounds: widest subset, a packing of elements no two of which share
  a subset, and capped packings where each subset holds at most 2, 3 or 4
  picked elements.
- A greedy cover (two flavours, redundant picks removed) gives an upper
  bound. If it meets the lower bound, that is the answer.
- Otherwise an exact decision search tries room = lower bound, lower+1, ...
  Branching on a rarest uncovered element is complete, and the search
  prunes with the packing bound, dominated branch gains and a memo of
  uncovered sets already shown to need more room. The first room that
  succeeds is therefore optimal, not a heuristic guess.

## Input and output

The grader mounts one batch file in `/input` (or `$MAKEFUN_INPUT_DIR`) and
expects the answers in `/output` (or `$MAKEFUN_OUTPUT_DIR`) under the same
name with `.out`. With no input file present, the program reads standard
input and writes standard output, which is handy for the brief's sample.

Input: `T`, then per instance `U M` and `M` lines `k` followed by `k`
element indices. Output: one line per instance, the exact minimum number
of subsets covering `{0..U-1}`, or `-1` if some element is in no subset.

Python 3 standard library only, no network.
