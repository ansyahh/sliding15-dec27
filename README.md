# Sliding 15-Puzzle Blitz — additive pattern-database A*

[![make.fun](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![rank](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/ansyahh/sliding15-dec27/rank.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/leaderboard)
[![reward](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/ansyahh/sliding15-dec27/reward.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)

Entry for the make.fun bounty "Sliding 15-Puzzle Blitz: Fastest Solver":
for each 4x4 board in the input file, print the fewest single-tile slides
that solve it.

## Method

Three divisions of the 15 tiles into groups of five. For each group,
`table.txt` holds a precomputed pattern-database table (lzma-compressed,
base64-encoded): for every placement of the group's five tiles, a lower
bound on the number of moves of those tiles needed to bring them home,
namely the minimum over blank positions of the disjoint pattern-database
distance where sliding a group tile costs 1 and sliding any other tile
costs 0. Summing a division's three groups is admissible because each move
slides a tile of exactly one group; the heuristic is the maximum of the
three division sums. A* with bucket queues by f = g + h proves the optimum,
reopening states when a cheaper path appears (the heuristic is admissible
but not consistent, since the blank is minimised out of the tables).

The program reads the boards from the single file in `$MAKEFUN_INPUT_DIR`
(default `/input`) and writes one answer per board to the matching `.out`
file in `$MAKEFUN_OUTPUT_DIR` (default `/output`).

## License

MIT
