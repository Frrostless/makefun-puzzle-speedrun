import os
import sys

# Static tables. GR/GC[tile]: goal row/column. T5: linear-conflict
# cost of one line by its base-5 index (one digit per cell: 0 for
# the blank or a tile whose goal line is elsewhere, else the
# tile's goal coordinate along the line plus 1); the line's tiles
# in board order must end in goal order, each tile outside a
# longest increasing subsequence steps aside and returns, costing
# 2, so T5[idx] = 2 * (tiles - LIS length). The 625 costs (each
# 0, 2, 4 or 6) are packed two bits apiece below and expanded at
# startup.
GR = [0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3]
GC = [0, 0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2]
_T5P = b'\x00P\x05\x15P\x00Q\x95j\xa9\x95V\t\x15U\xa5VZ%PTAUi\x95\x00Q\x05\x15PUR\x95j\xa9\x95V\x99\xaa\xff\xfa\xab\xafz\xa9\xa9\xea\xaf\xbe\xea\x95\xa6Z\xaa\xfa\xaaW\x99j\xa9\x95\xaa\x0e\x15U\xa5VZ%U\xa9\xa6\x9aj\xaa\xa5\xa6\xaa\xbf\xfa\xaaW\x9aj\xa9\xea\xab^e\xaa\xa5V\xaa:PTAUi\x95T\xa5Zj\xaa\xa9BEU\xa9\xa5\x96Zi\xaa\xa5\xaa\xafz\x95\xa9\x96Z\xa9\xea\x00Q\x05\x15PUR\x95j\xa9\x95\xa6\n\x15U\xa5VZ*PTAUi\xa5U\xa6Zj\xa5\xaa\x03'
T5 = b"".join(bytes(((_b >> (2 * _k)) & 3) * 2 for _k in range(4)) for _b in _T5P)[:625]
P5 = (1, 5, 25, 125)

# Pattern-database tables for hard boards, decoded lazily on
# first use so easy files never pay for them. Four tables cover
# the eight tile groups (four goal rows, four goal columns) by
# board symmetry: an edge row of four tiles, a middle row of
# four (in two variants, for the blank's goal cell in the bottom
# row or the top row after a vertical flip), and an edge row of
# three (the last row/column hold only three tiles beside the
# blank's goal cell). A group's table entry is the exact
# minimum number of moves of that group's tiles alone (other
# tiles treated as ghosts the blank passes through freely, the
# blank itself tracked, ending on its goal cell, and the
# starting blank cell minimized over) to bring them home; groups
# in one orientation are disjoint, so their entries sum to an
# admissible heuristic, and the row sum and column sum are
# combined by maximum. MAP[g][p] sends a board cell to the
# canonical table's coordinates for group g.
_B64 = (
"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"
)
TABG = None
_ID = list(range(16))
_FV = [(3 - (p >> 2)) * 4 + (p & 3) for p in range(16)]
_TR = [(p & 3) * 4 + (p >> 2) for p in range(16)]
_FT = [_FV[_TR[p]] for p in range(16)]
MAP = (_ID, _ID, _FV, _ID, _TR, _TR, _FT, _TR)


def load_pdb():
    global TABG
    if TABG is None:
        import base64
        import zlib
        raw = zlib.decompress(base64.b64decode(_B64))
        te = raw[:65536]
        tm = raw[65536:131072]
        tf = raw[131072:196608]
        t3 = raw[196608:]
        TABG = (te, tm, tf, t3, te, tm, tf, t3)
        # Build each move's pattern-database combos: per tile the
        # Manhattan delta, the packed-board XOR mask, its row and
        # column groups with their table-index deltas, and the
        # two group tables themselves.
        for bp in range(16):
            for e in MOVES[bp]:
                np_ = e[0]
                shn = e[2]
                pkm = (1 << ((15 - bp) << 2)) | (1 << shn)
                combos = [(0, 0, 0, 0, 0, 0, None, None)]
                for t in range(1, 16):
                    rg = GR[t]
                    cg = 4 + GC[t]
                    dr = (MAP[rg][bp] - MAP[rg][np_]) << (4 * GC[t])
                    dc = (MAP[cg][bp] - MAP[cg][np_]) << (4 * rg)
                    mdd = (abs((bp >> 2) - rg) + abs((bp & 3) - GC[t])
                           - abs((np_ >> 2) - rg) - abs((np_ & 3) - GC[t]))
                    combos.append((mdd, t * pkm, rg, dr, cg, dc, TABG[rg], TABG[cg]))
                e[4] = tuple(combos)
    return TABG


# MOVES[blank]: legal blank slides as [newpos, letter, tile
# shift, combos, pattern combos, child moves], listed D, L, R,
# U at every blank cell (the canonical order). Child moves are
# the new cell's slides with the undo move removed. combos[tile]
# = (md delta, packed-board XOR mask, line1, delta1, line2,
# delta2, line3, delta3): everything sliding that tile into the
# blank changes. Lines 0-3 are rows, 4-7 columns; a zero delta
# means that line's base-5 index (and so its conflict cost) is
# unchanged. A slide touches at most three lines: its own
# row/column and the two crossing lines. The board is packed
# four bits per cell, cell p at bits (15 - p) * 4, so the tile
# at newpos is (packed >> shift) & 15 and sliding it XORs the
# mask in. Pattern combos are built by load_pdb.
def _build_moves():
    R = [p >> 2 for p in range(16)]
    C = [p & 3 for p in range(16)]
    MD = [[abs(R[p] - GR[t]) + abs(C[p] - GC[t]) for p in range(16)] for t in range(16)]
    raw = []
    for bp in range(16):
        r = R[bp]
        c = C[bp]
        ms = []
        shb = (15 - bp) << 2
        for step, ch in ((4, 'D'), (-1, 'L'), (1, 'R'), (-4, 'U')):
            np_ = bp + step
            if np_ < 0 or np_ > 15 or (step in (-1, 1) and R[np_] != r):
                continue
            shn = (15 - np_) << 2
            pkm = (1 << shb) | (1 << shn)
            combos = [(0, 0, 0, 0, 0, 0, 0, 0)]
            for t in range(1, 16):
                gr = GR[t]
                gc = GC[t]
                if step in (-1, 1):
                    c1 = c
                    c2 = C[np_]
                    d1 = (gc + 1) * (P5[c1] - P5[c2]) if gr == r else 0
                    d2 = (gr + 1) * P5[r] if gc == c1 else 0
                    d3 = -(gr + 1) * P5[r] if gc == c2 else 0
                    combos.append((MD[t][bp] - MD[t][np_], t * pkm, r, d1, 4 + c1, d2, 4 + c2, d3))
                else:
                    r1 = r
                    r2 = R[np_]
                    d1 = (gr + 1) * (P5[r1] - P5[r2]) if gc == c else 0
                    d2 = (gc + 1) * P5[c] if gr == r1 else 0
                    d3 = -(gc + 1) * P5[c] if gr == r2 else 0
                    combos.append((MD[t][bp] - MD[t][np_], t * pkm, 4 + c, d1, r1, d2, r2, d3))
            ms.append([np_, ch, shn, tuple(combos), None, None])
        raw.append(ms)
    for bp in range(16):
        for e in raw[bp]:
            e[5] = tuple(x for x in raw[e[0]] if x[0] != bp)
    return [tuple(ms) for ms in raw]


MOVES = _build_moves()
NODE_LIMIT = 1500


class _Abort(Exception):
    pass


# Pattern-database search, compiled lazily by solve_pdb on
# first use; defines _solve_pdb(board, path, tt, md, bp, packed)
# and binds it as _solve_pdb_impl.
_PDB_SRC = """
def _solve_pdb(board, path, tt, md, bp, packed):
    load_pdb()
    tt.clear()
    kv = [0] * 8
    for p in range(16):
        t = board[p]
        if t:
            kv[GR[t]] += MAP[GR[t]][p] << (4 * GC[t])
            kv[4 + GC[t]] += MAP[4 + GC[t]][p] << (4 * GR[t])
    s0 = 0
    s1 = 0
    for gidx in range(8):
        v = TABG[gidx][kv[gidx]]
        kv[gidx] |= v << 20
        if gidx < 4:
            s0 += v
        else:
            s1 += v

    def dfs_pdb(moves, g, md, packed, bound, s0, s1,
                path=path, tt=tt, ttget=tt.get, kv=kv):
        ng = g + 1
        budget_r = bound - ng
        nb = 1 << 30
        for np_, ch, sh, combos, pcombos, cmoves in moves:
            mdd, pkx, rg, dr, cg, dc, t0, t1 = pcombos[(packed >> sh) & 15]
            nmd = md + mdd
            if nmd == 0:
                path[g] = ch
                return ng
            npacked = packed ^ pkx
            kv0 = kv[rg]
            kv1 = kv[cg]
            nr = (kv0 & 65535) + dr
            nc = (kv1 & 65535) + dc
            vr = t0[nr]
            vc = t1[nc]
            ns0 = s0 - (kv0 >> 20) + vr
            ns1 = s1 - (kv1 >> 20) + vc
            pdb = ns0 if ns0 >= ns1 else ns1
            f = ng + pdb + ((nmd - pdb) & 1)
            if f > bound:
                if f < nb:
                    nb = f
                continue
            if ttget(npacked, -1) >= budget_r:
                continue
            if budget_r > 2:
                tt[npacked] = budget_r
            path[g] = ch
            kv[rg] = nr | (vr << 20)
            kv[cg] = nc | (vc << 20)
            r = dfs_pdb(cmoves, ng, nmd, npacked, bound, ns0, ns1)
            kv[rg] = kv0
            kv[cg] = kv1
            if r <= bound:
                return r
            if r < nb:
                nb = r
        return nb

    pdb = s0 if s0 >= s1 else s1
    bound = pdb + ((md - pdb) & 1)
    while True:
        tt[packed] = bound
        r = dfs_pdb(MOVES[bp], 0, md, packed, bound, s0, s1)
        if r <= bound:
            return ''.join(path[:r])
        bound = r

_solve_pdb_impl = _solve_pdb
"""
_solve_pdb_impl = None


def solve(board):
    # Canonical shortest sequence for one board: IDA* over
    # Manhattan distance plus linear conflicts, both kept current
    # move by move, with a transposition table. Moves are tried
    # in D, L, R, U order and the first solution found at the
    # optimal bound is returned: depth-first exploration
    # enumerates root-to-leaf paths in lexicographic order, the
    # bound never exceeds the optimum (it starts at the
    # admissible heuristic and jumps to the smallest exceeded f),
    # and every prune only removes subtrees that provably contain
    # no solution within the current budget (a transposition
    # entry certifies that its state's true distance exceeds the
    # budget it was stored with, so states on the canonical path,
    # whose distance equals their remaining budget, are never
    # pruned). The returned sequence is therefore exactly the
    # canonical shortest one. Hard boards (a large starting
    # heuristic, or a search that grows past NODE_LIMIT) use the
    # pattern-database heuristic instead (parity-adjusted, so
    # bounds still step by two); it is admissible by the same
    # argument, so canonicity is unchanged.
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
            r = p >> 2
            c = p & 3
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
    h0 = md + lc
    path = [''] * 80
    tt = {}
    nodes = [0]

    def dfs(moves, g, md, lc, packed, bound,
            T5=T5, idx=idx, lcv=lcv, path=path, tt=tt, ttget=tt.get,
            nodes=nodes, limit=NODE_LIMIT):
        nodes[0] += 1
        if nodes[0] > limit:
            raise _Abort
        ng = g + 1
        budget_r = bound - ng
        nb = 1 << 30
        for np_, ch, sh, combos, pcombos, cmoves in moves:
            mdd, pkx, l1, d1, l2, d2, l3, d3 = combos[(packed >> sh) & 15]
            nmd = md + mdd
            if nmd == 0:
                path[g] = ch
                return ng
            npacked = packed ^ pkx
            nlc = lc
            v1 = v2 = v3 = 0
            if d1:
                v1 = T5[idx[l1] + d1]
                nlc += v1 - lcv[l1]
            if d2:
                v2 = T5[idx[l2] + d2]
                nlc += v2 - lcv[l2]
            if d3:
                v3 = T5[idx[l3] + d3]
                nlc += v3 - lcv[l3]
            f = ng + nmd + nlc
            if f > bound:
                if f < nb:
                    nb = f
                continue
            if ttget(npacked, -1) >= budget_r:
                continue
            tt[npacked] = budget_r
            path[g] = ch
            o1 = o2 = o3 = 0
            if d1:
                idx[l1] += d1
                o1 = lcv[l1]
                lcv[l1] = v1
            if d2:
                idx[l2] += d2
                o2 = lcv[l2]
                lcv[l2] = v2
            if d3:
                idx[l3] += d3
                o3 = lcv[l3]
                lcv[l3] = v3
            r = dfs(cmoves, ng, nmd, nlc, npacked, bound)
            if d1:
                idx[l1] -= d1
                lcv[l1] = o1
            if d2:
                idx[l2] -= d2
                lcv[l2] = o2
            if d3:
                idx[l3] -= d3
                lcv[l3] = o3
            if r <= bound:
                return r
            if r < nb:
                nb = r
        return nb

    def solve_pdb():
        # The pattern-database search below is compiled on first
        # use (see _PDB_SRC) so files with only easy boards do
        # not pay its compile time at startup.
        load_pdb()
        if _solve_pdb_impl is None:
            exec(_PDB_SRC, globals())
        return _solve_pdb_impl(board, path, tt, md, bp, packed)

    if TABG is not None and h0 >= 14:
        return solve_pdb()
    if h0 >= 26:
        return solve_pdb()
    bound = h0
    try:
        while True:
            tt[packed] = bound
            r = dfs(MOVES[bp], 0, md, lc, packed, bound)
            if r <= bound:
                return ''.join(path[:r])
            bound = r
    except _Abort:
        return solve_pdb()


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
