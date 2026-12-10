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
from itertools import permutations

# ---- static tables -------------------------------------------------
# MD[tile * 16 + pos]: Manhattan distance from pos to tile's goal.
# DELTA[(tile << 8) | (blank << 4) | newpos]: change in MD when
# tile slides from newpos into blank. PKX[same index]: XOR mask
# swapping the tile's nibble between the two cells of the packed
# 64-bit board (cell p at bits (15 - p) * 4).
MD = [0] * 256
for _t in range(1, 16):
    _gr, _gc = divmod(_t - 1, 4)
    for _p in range(16):
        MD[(_t << 4) | _p] = abs((_p >> 2) - _gr) + abs((_p & 3) - _gc)
GROW = [0] * 16
GCOL = [0] * 16
for _t in range(1, 16):
    GROW[_t], GCOL[_t] = divmod(_t - 1, 4)
DELTA = [0] * 4096
PKX = [0] * 4096
for _t in range(16):
    _mdb = MD[_t << 4:(_t << 4) + 16]
    for _bp in range(16):
        _base = (_t << 8) | (_bp << 4)
        _pkb = _t << ((15 - _bp) << 2)
        for _np in range(16):
            DELTA[_base | _np] = _mdb[_bp] - _mdb[_np]
            PKX[_base | _np] = _pkb | (_t << ((15 - _np) << 2))

# MOVES[blank]: legal blank slides as tuples (newpos, letter,
# horizontal, line, from, to, sh_old, sh_new, sh_cross,
# delta_index), listed D, L, R, U at every blank cell. line/from/to
# name the row (horizontal slide) or column (vertical slide) the
# tile travels along; the shifts locate the tile's nibble in the
# line patterns before/after the slide and in the crossing line.
def _moves_from(p):
    r, c = p >> 2, p & 3
    out = []
    for step, ch, horiz in ((4, 'D', 0), (-1, 'L', 1), (1, 'R', 1), (-4, 'U', 0)):
        np_ = p + step
        if np_ < 0 or np_ > 15:
            continue
        if horiz and (np_ >> 2) != r:
            continue
        if horiz:
            line, frm, to = r, c, np_ & 3
        else:
            line, frm, to = c, r, np_ >> 2
        out.append((np_, ch, horiz, line, frm, to,
                    (3 - frm) << 2, (3 - to) << 2, (3 - line) << 2,
                    (p << 4) | np_))
    return tuple(out)


MOVES = tuple(_moves_from(_p) for _p in range(16))

# Linear-conflict cost of one line: the tiles belonging to the
# line, in board order, must end in goal order; each tile outside
# a longest increasing subsequence has to step aside and return,
# costing 2 moves. LCSEQ caches that cost for every sequence of
# up to four goal coordinates (packed two bits each, plus length);
# ROWLC/COLLC cache it per 16-bit line pattern, filled lazily
# (255 = unknown).
LCSEQ = [0] * 1280


def _lc_of_seq(seq):
    # 2 * (len - LIS length), by patience piles.
    tails = []
    for x in seq:
        lo, hi = 0, len(tails)
        while lo < hi:
            mid = (lo + hi) >> 1
            if tails[mid] < x:
                lo = mid + 1
            else:
                hi = mid
        if lo == len(tails):
            tails.append(x)
        else:
            tails[lo] = x
    return 2 * (len(seq) - len(tails))


for _ln in range(5):
    for _seq in permutations((0, 1, 2, 3), _ln):
        _pk = 0
        for _i, _x in enumerate(_seq):
            _pk |= _x << (2 * _i)
        LCSEQ[_ln * 256 + _pk] = _lc_of_seq(_seq)
ROWLC = [bytearray(b'\xff' * 65536) for _ in range(4)]
COLLC = [bytearray(b'\xff' * 65536) for _ in range(4)]


def _line_lc(table, line, pat, is_row):
    pk = 0
    ln = 0
    if is_row:
        for shift in (12, 8, 4, 0):
            t = (pat >> shift) & 15
            if t and GROW[t] == line:
                pk |= GCOL[t] << (ln << 1)
                ln += 1
    else:
        for shift in (12, 8, 4, 0):
            t = (pat >> shift) & 15
            if t and GCOL[t] == line:
                pk |= GROW[t] << (ln << 1)
                ln += 1
    v = LCSEQ[(ln << 8) | pk]
    table[line][pat] = v
    return v


def solve(board):
    # Canonical shortest sequence for one board.
    board = board[:]
    rows = [0, 0, 0, 0]
    cols = [0, 0, 0, 0]
    rlc = [0, 0, 0, 0]
    clc = [0, 0, 0, 0]
    md = 0
    bp = 0
    packed = 0
    for p in range(16):
        t = board[p]
        packed |= t << ((15 - p) << 2)
        if t == 0:
            bp = p
        else:
            md += MD[(t << 4) | p]
        rows[p >> 2] |= t << ((3 - (p & 3)) << 2)
        cols[p & 3] |= t << ((3 - (p >> 2)) << 2)
    if md == 0:
        return ''
    rsum = 0
    csum = 0
    for r in range(4):
        v = ROWLC[r][rows[r]]
        if v == 255:
            v = _line_lc(ROWLC, r, rows[r], True)
        rlc[r] = v
        rsum += v
    for c in range(4):
        v = COLLC[c][cols[c]]
        if v == 255:
            v = _line_lc(COLLC, c, cols[c], False)
        clc[c] = v
        csum += v
    path = [''] * 64
    tt = {}
    state = [md + rsum + csum, 1 << 30]

    def dfs(bp, g, md, rsum, csum, pb, packed, bound,
            board=board, rows=rows, cols=cols, rlc=rlc, clc=clc,
            MOVES=MOVES, ROWLC=ROWLC, COLLC=COLLC, DELTA=DELTA,
            PKX=PKX, GROW=GROW, GCOL=GCOL,
            path=path, tt=tt, ttget=tt.get, state=state):
        ng = g + 1
        budget_r = bound - ng
        nb = state[1]
        for mv in MOVES[bp]:
            np_, ch, horiz, a, b, c, sh1, sh2, sh3, idxb = mv
            if np_ == pb:
                continue
            t = board[np_]
            tidx = (t << 8) | idxb
            nmd = md + DELTA[tidx]
            # Only one line's conflict cost can change: the tile's
            # goal column (horizontal slide) or goal row (vertical
            # slide), and only when the slide enters or leaves it.
            # aff names that line (0-3 column, 4-7 row), -1 none.
            nrsum = rsum
            ncsum = csum
            aff = -1
            v = 0
            if horiz:
                gc = GCOL[t]
                if gc == b or gc == c:
                    ncp = cols[gc] ^ (t << sh3)
                    v = COLLC[gc][ncp]
                    if v == 255:
                        v = _line_lc(COLLC, gc, ncp, False)
                    ncsum = csum + v - clc[gc]
                    aff = gc
            else:
                gr = GROW[t]
                if gr == b or gr == c:
                    nrp = rows[gr] ^ (t << sh3)
                    v = ROWLC[gr][nrp]
                    if v == 255:
                        v = _line_lc(ROWLC, gr, nrp, True)
                    nrsum = rsum + v - rlc[gr]
                    aff = gr + 4
            f = ng + nmd + nrsum + ncsum
            if f > bound:
                if f < nb:
                    nb = f
                    state[1] = f
                continue
            if nmd == 0:
                path[g] = ch
                return ng
            npacked = packed ^ PKX[tidx]
            if ttget(npacked, -1) >= budget_r:
                continue
            tt[npacked] = budget_r
            board[bp] = t
            board[np_] = 0
            path[g] = ch
            m1 = (t << sh1) | (t << sh2)
            m2 = t << sh3
            la, lb = (rows, cols) if horiz else (cols, rows)
            la[a] ^= m1
            lb[b] ^= m2
            lb[c] ^= m2
            if aff >= 0:
                lst = clc if aff < 4 else rlc
                ov = lst[aff & 3]
                lst[aff & 3] = v
                r = dfs(np_, ng, nmd, nrsum, ncsum, bp, npacked, bound)
                lst[aff & 3] = ov
            else:
                r = dfs(np_, ng, nmd, nrsum, ncsum, bp, npacked, bound)
            la[a] ^= m1
            lb[b] ^= m2
            lb[c] ^= m2
            board[bp] = 0
            board[np_] = t
            if r:
                return r
            nb = state[1]
        return 0

    while True:
        state[1] = 1 << 30
        tt[packed] = state[0]
        r = dfs(bp, 0, md, rsum, csum, -1, packed, state[0])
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
    nums = [int(x) for x in data.split()]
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
