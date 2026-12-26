"""Exact 15-puzzle solver: A* over three additive pattern-database divisions.

Each division partitions the 15 tiles into three groups of five.  For every
group a precomputed table (in table.txt, lzma-compressed and base64-encoded;
base64 rather than base85 because its decoder is much faster)
gives, for each placement of the group's five tiles, a lower bound on the
number of moves of those tiles needed to bring them home: the minimum, over
all blank positions, of the disjoint pattern-database distance in which a
move costs 1 when it slides a group tile and 0 otherwise.  Summing the three
groups of a division is admissible because every move slides a tile of
exactly one group, and the heuristic is the maximum of the three division
sums.  A* with bucket queues by f = g + h therefore proves the optimum; the
heuristic is not consistent (the blank is minimised out), so a state may be
reopened when a cheaper path to it is found and the bucket pointer can move
back down.
"""

import base64
import lzma
import os

# Three divisions of the tiles into groups of five.
DIVISIONS = (
    ((1, 2, 5, 6, 3), (4, 7, 8, 11, 12), (9, 10, 13, 14, 15)),
    ((1, 5, 9, 13, 2), (6, 10, 14, 3, 7), (11, 15, 4, 8, 12)),
    ((1, 2, 3, 4, 5), (6, 7, 8, 9, 10), (11, 12, 13, 14, 15)),
)

# Neighbouring cells of each cell, row-major.
ADJ = tuple(
    tuple(
        c + d
        for d in (-4, 4, -1, 1)
        if 0 <= c + d < 16 and abs((c + d) % 4 - c % 4) + abs((c + d) // 4 - c // 4) == 1
    )
    for c in range(16)
)

GOAL = sum(t << (4 * (t - 1)) for t in range(1, 16))


def load_tables():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "table.txt"), "rb") as fh:
        lines = fh.read().split()
    tables = [lzma.decompress(base64.b64decode(line)) for line in lines]
    # For each tile, one entry per division with the shifts and masks the
    # successor loop needs precomputed: (division, table, key shift, key
    # mask, group-value shift, group-value mask, group key shift).
    tile_info = [[] for _ in range(16)]
    flat = 0
    for di, division in enumerate(DIVISIONS):
        for group in division:
            for idx, tile in enumerate(group):
                key_shift = 20 * flat + 4 * idx
                tile_info[tile].append(
                    (
                        di,
                        tables[flat],
                        key_shift,
                        ~(15 << key_shift),
                        5 * flat,
                        ~(31 << (5 * flat)),
                        20 * flat,
                    )
                )
            flat += 1
    return tables, tile_info


TABLES, TILE_INFO = load_tables()


def solve(board):
    """Return the fewest single-tile slides that solve one board."""
    if board == list(range(1, 16)) + [0]:
        return 0
    code = 0
    pos = [0] * 16
    for i, tile in enumerate(board):
        code |= tile << (4 * i)
        pos[tile] = i
    blank = pos[0]

    # keys packs the five 4-bit tile positions of each of the nine groups
    # (20 bits per group); hs packs each group's table value in 5 bits;
    # dhp packs the three division sums in 6 bits each.
    keys = 0
    hs = 0
    dh = [0, 0, 0]
    flat = 0
    for di, division in enumerate(DIVISIONS):
        for group in division:
            key = 0
            for idx, tile in enumerate(group):
                key |= pos[tile] << (4 * idx)
            keys |= key << (20 * flat)
            value = TABLES[flat][key]
            hs |= value << (5 * flat)
            dh[di] += value
            flat += 1
    h = max(dh)
    dhp = dh[0] | dh[1] << 6 | dh[2] << 12

    buckets = [[] for _ in range(200)]
    buckets[h].append((code, keys, 0, blank, -1, hs, dhp))
    best = {code: 0}
    best_get = best.get
    tile_info = TILE_INFO
    adj = ADJ
    f = h
    while f < 200:
        bucket = buckets[f]
        if not bucket:
            f += 1
            continue
        code, keys, g, blank, prev, hs, dhp = bucket.pop()
        if code == GOAL:
            return g
        if best_get(code) != g:
            continue
        ng = g + 1
        min_push = 999
        d0 = dhp & 63
        d1 = (dhp >> 6) & 63
        d2 = (dhp >> 12) & 63
        for nb in adj[blank]:
            if nb == prev:
                continue
            tile = (code >> (4 * nb)) & 15
            ncode = code ^ (tile << (4 * blank)) ^ (tile << (4 * nb))
            if best_get(ncode, 999) <= ng:
                continue
            nkeys = keys
            nhs = hs
            nd0, nd1, nd2 = d0, d1, d2
            for di, table, key_shift, key_mask, hs_shift, hs_mask, group_shift in tile_info[tile]:
                nkeys = nkeys & key_mask | (blank << key_shift)
                new_value = table[(nkeys >> group_shift) & 1048575]
                old_value = (hs >> hs_shift) & 31
                if new_value != old_value:
                    nhs = nhs & hs_mask | (new_value << hs_shift)
                    if di == 0:
                        nd0 += new_value - old_value
                    elif di == 1:
                        nd1 += new_value - old_value
                    else:
                        nd2 += new_value - old_value
            nh = nd0 if nd0 >= nd1 and nd0 >= nd2 else (nd1 if nd1 >= nd2 else nd2)
            best[ncode] = ng
            # Pathmax: never let a child's f drop below its parent's, which
            # keeps bucket order valid for this inconsistent heuristic.
            nf = ng + nh
            if nf < f:
                nf = f
            buckets[nf].append(
                (ncode, nkeys, ng, nb, blank, nhs, nd0 | nd1 << 6 | nd2 << 12)
            )
            if nf < min_push:
                min_push = nf
        if min_push < f:
            f = min_push
    raise ValueError("unsolvable board")


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = os.listdir(in_dir)[0]
    with open(os.path.join(in_dir, name), "rb") as fh:
        numbers = list(map(int, fh.read().split()))
    answers = [
        str(solve(numbers[i : i + 16])) for i in range(0, len(numbers), 16)
    ]
    os.makedirs(out_dir, exist_ok=True)
    out_name = name.rsplit(".", 1)[0] + ".out"
    with open(os.path.join(out_dir, out_name), "w") as fh:
        fh.write("\n".join(answers) + "\n")


if __name__ == "__main__":
    main()
