"""Canonical optimal 15-puzzle solver for the Speedrun bounty.

Reads one test file from /input/<id>.in (one solvable 4x4 board per
line, sixteen integers 0..15 in row-major order, 0 the blank) and
writes /output/<id>.out with one line per board: the shortest move
sequence that reaches 1 2 3 ... 15 0, moves named by the direction
the blank travels (U/D/L/R). Among equally short sequences the
answer is the first in the order D, L, R, U.

The search is IDA* over Manhattan distance plus linear conflicts,
both kept current move by move, with a transposition table. Moves
are tried in D, L, R, U order and the first solution found at the
optimal bound is returned: depth-first exploration enumerates
root-to-leaf paths in lexicographic order, the bound never exceeds
the optimum (it starts at the admissible heuristic and jumps to
the smallest exceeded f), and every prune only removes subtrees
that provably contain no solution within the current budget (a
transposition entry certifies that its state's true distance
exceeds the budget it was stored with, so states on the canonical
path, whose distance equals their remaining budget, are never
pruned). The returned sequence is therefore exactly the canonical
shortest one.
"""
import os
import sys

# ---- static tables -------------------------------------------------
# GR/GC[tile]: goal row/column. T5: linear-conflict cost of one
# line by its base-5 index (one digit per cell: 0 for the blank
# or a tile whose goal line is elsewhere, else the tile's goal
# coordinate along the line plus 1). The line's tiles in board
# order must end in goal order; each tile outside a longest
# increasing subsequence steps aside and returns, costing 2, so
# T5[idx] = 2 * (tiles - LIS length). The 625 costs (each 0, 2, 4
# or 6) are packed two bits apiece below and expanded at startup.
GR = [0] * 16
GC = [0] * 16
for _t in range(1, 16):
    GR[_t], GC[_t] = divmod(_t - 1, 4)
_T5P = b'\x00P\x05\x15P\x00Q\x95j\xa9\x95V\t\x15U\xa5VZ%PTAUi\x95\x00Q\x05\x15PUR\x95j\xa9\x95V\x99\xaa\xff\xfa\xab\xafz\xa9\xa9\xea\xaf\xbe\xea\x95\xa6Z\xaa\xfa\xaaW\x99j\xa9\x95\xaa\x0e\x15U\xa5VZ%U\xa9\xa6\x9aj\xaa\xa5\xa6\xaa\xbf\xfa\xaaW\x9aj\xa9\xea\xab^e\xaa\xa5V\xaa:PTAUi\x95T\xa5Zj\xaa\xa9BEU\xa9\xa5\x96Zi\xaa\xa5\xaa\xafz\x95\xa9\x96Z\xa9\xea\x00Q\x05\x15PUR\x95j\xa9\x95\xa6\n\x15U\xa5VZ*PTAUi\xa5U\xa6Zj\xa5\xaa\x03'
T5 = bytearray(625)
for _i in range(625):
    T5[_i] = ((_T5P[_i >> 2] >> (2 * (_i & 3))) & 3) * 2
P5 = (1, 5, 25, 125)

# MOVES[blank]: legal blank slides as [newpos, letter, tile
# shift, combos, child moves], listed D, L, R, U at every blank
# cell. combos[tile] = (md delta, packed-board XOR mask, line1,
# delta1, line2, delta2, line3, delta3): everything sliding that
# tile into the blank changes. Lines 0-3 are rows, 4-7 columns;
# a zero delta means that line's base-5 index (and so its
# conflict cost) is unchanged. A slide touches at most three
# lines: its own row/column and the two crossing lines. The
# board is packed four bits per cell, cell p at bits (15 - p)
# * 4, so the tile at newpos is (packed >> shift) & 15 and
# sliding it XORs the mask in. Each slide carries the child
# cell's move list, so the search never indexes MOVES by cell.
def _build_moves():
    MD = [abs((p >> 2) - GR[t]) + abs((p & 3) - GC[t])
          for t in range(16) for p in range(16)]
    moves = []
    for bp in range(16):
        r, c = bp >> 2, bp & 3
        ms = []
        shb = (15 - bp) << 2
        for step, ch in ((4, 'D'), (-1, 'L'), (1, 'R'), (-4, 'U')):
            np_ = bp + step
            if np_ < 0 or np_ > 15 or (step in (-1, 1) and (np_ >> 2) != r):
                continue
            shn = (15 - np_) << 2
            combos = []
            for t in range(16):
                mdd = MD[(t << 4) | bp] - MD[(t << 4) | np_]
                pkx = (t << shb) | (t << shn)
                gr, gc = GR[t], GC[t]
                if step in (-1, 1):
                    c1, c2 = c, np_ & 3
                    d1 = (gc + 1) * (P5[c1] - P5[c2]) if gr == r else 0
                    d2 = (gr + 1) * P5[r] if gc == c1 else 0
                    d3 = -(gr + 1) * P5[r] if gc == c2 else 0
                    combos.append((mdd, pkx, r, d1, 4 + c1, d2, 4 + c2, d3))
                else:
                    r1, r2 = r, np_ >> 2
                    d1 = (gr + 1) * (P5[r1] - P5[r2]) if gc == c else 0
                    d2 = (gc + 1) * P5[c] if gr == r1 else 0
                    d3 = -(gc + 1) * P5[c] if gr == r2 else 0
                    combos.append((mdd, pkx, 4 + c, d1, r1, d2, r2, d3))
            ms.append([np_, ch, shn, tuple(combos), None])
        moves.append(ms)
    for ms in moves:
        for e in ms:
            e[4] = moves[e[0]]
    return moves


MOVES = _build_moves()


def solve(board):
    # Canonical shortest sequence for one board.
    idx = [0] * 8
    lcv = [0] * 8
    md = 0
    bp = 0
    packed = 0
    for p in range(16):
        t = board[p]
        packed |= t << ((15 - p) << 2)
        if t == 0:
            bp = p
        else:
            r, c = p >> 2, p & 3
            md += abs(r - GR[t]) + abs(c - GC[t])
            if GR[t] == r:
                idx[r] += (GC[t] + 1) * P5[c]
            if GC[t] == c:
                idx[4 + c] += (GR[t] + 1) * P5[r]
    if md == 0:
        return ''
    lc = 0
    for i in range(8):
        v = T5[idx[i]]
        lcv[i] = v
        lc += v
    path = [''] * 64
    tt = {}
    state = [md + lc, 1 << 30]

    def dfs(moves, bp, g, md, lc, pb, packed, bound,
            T5=T5, idx=idx, lcv=lcv, path=path, tt=tt,
            ttget=tt.get, state=state):
        ng = g + 1
        budget_r = bound - ng
        nb = state[1]
        for np_, ch, sh, combos, cmoves in moves:
            if np_ == pb:
                continue
            mdd, pkx, l1, d1, l2, d2, l3, d3 = combos[(packed >> sh) & 15]
            nmd = md + mdd
            nlc = lc
            if d1:
                nlc += T5[idx[l1] + d1] - lcv[l1]
            if d2:
                nlc += T5[idx[l2] + d2] - lcv[l2]
            if d3:
                nlc += T5[idx[l3] + d3] - lcv[l3]
            f = ng + nmd + nlc
            if f > bound:
                if f < nb:
                    nb = f
                    state[1] = f
                continue
            if nmd == 0:
                path[g] = ch
                return ng
            npacked = packed ^ pkx
            if ttget(npacked, -1) >= budget_r:
                continue
            tt[npacked] = budget_r
            path[g] = ch
            o1 = o2 = o3 = 0
            if d1:
                idx[l1] += d1
                o1 = lcv[l1]
                lcv[l1] = T5[idx[l1]]
            if d2:
                idx[l2] += d2
                o2 = lcv[l2]
                lcv[l2] = T5[idx[l2]]
            if d3:
                idx[l3] += d3
                o3 = lcv[l3]
                lcv[l3] = T5[idx[l3]]
            r = dfs(cmoves, np_, ng, nmd, nlc, bp, npacked, bound)
            if d1:
                idx[l1] -= d1
                lcv[l1] = o1
            if d2:
                idx[l2] -= d2
                lcv[l2] = o2
            if d3:
                idx[l3] -= d3
                lcv[l3] = o3
            if r:
                return r
            nb = state[1]
        return 0

    while True:
        state[1] = 1 << 30
        tt[packed] = state[0]
        r = dfs(MOVES[bp], bp, 0, md, lc, -1, packed, state[0])
        if r:
            return ''.join(path[:r])
        state[0] = state[1]


def solvable(board):
    # Parity test: inversions among the tiles (blank ignored) plus
    # the blank's row counted from the bottom (1-based) is odd
    # exactly for solvable boards. The bounty guarantees solvable
    # boards; the test keeps a hypothetical unsolvable one from
    # searching forever.
    seen = 0
    inv = 0
    blank_row = 3
    for p in range(15, -1, -1):
        t = board[p]
        if t == 0:
            blank_row = p >> 2
        else:
            inv += (seen & ((1 << t) - 1)).bit_count()
            seen |= 1 << t
    return (inv + (4 - blank_row)) & 1 == 1


def main():
    if len(sys.argv) > 2:
        inpath, outpath = sys.argv[1], sys.argv[2]
    else:
        in_dir = os.environ.get('MAKEFUN_INPUT_DIR', '/input')
        out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
        names = [n for n in os.listdir(in_dir) if n.endswith('.in')]
        inpath = in_dir + '/' + names[0]
        outpath = out_dir + '/' + names[0][:-3] + '.out'
    with open(inpath, 'rb') as fh:
        data = fh.read()
    # One board per line, sixteen integers; splitting the whole
    # file into integers also tolerates a missing final newline.
    # A leading board count is accepted as a fallback.
    nums = list(map(int, data.split()))
    if nums and len(nums) == 1 + 16 * nums[0]:
        boards = [nums[1 + 16 * i:17 + 16 * i] for i in range(nums[0])]
    else:
        boards = [nums[16 * i:16 * i + 16] for i in range(len(nums) // 16)]
    cache = {}
    for b in boards:
        k = bytes(b)
        if k not in cache:
            cache[k] = solve(b) if solvable(b) else ''
    out = [cache[bytes(b)] for b in boards]
    os.makedirs(os.path.dirname(outpath) or '.', exist_ok=True)
    with open(outpath, 'w') as fh:
        fh.write('\n'.join(out) + ('\n' if out else ''))
    # The grader reads /output as another user; keep it readable.
    os.chmod(outpath, 0o644)


if __name__ == '__main__':
    main()
