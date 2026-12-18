import os
import sys

# Static tables. GR/GC[tile]: goal row/column.
GR = [0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3]
GC = [0, 0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2]
P5 = (1, 5, 25, 125)

# Pattern-database tables, decoded lazily by load_pdb so a file of
# only easy boards never pays for them. Four tables cover the eight
# tile groups (four goal rows, four goal columns) by board symmetry:
# an edge row of four tiles, a middle row of four (in two variants,
# for the blank's goal cell in the bottom row or the top row after a
# vertical flip), and an edge row of three (the last row/column hold
# only three tiles beside the blank's goal cell). A group's table
# entry is the exact minimum number of moves of that group's tiles
# alone (other tiles treated as ghosts the blank passes through
# freely, the blank itself tracked, ending on its goal cell, and the
# starting blank cell minimized over) to bring them home; groups in
# one orientation are disjoint, so their entries sum to an admissible
# heuristic, and the row sum and column sum are combined by maximum.
# MAP[g][p] sends a board cell to the canonical table's coordinates
# for group g. Table indices whose tile positions collide can never
# be queried (a group's tiles always sit on distinct cells); those
# entries hold the tiles' Manhattan-distance sum instead of a marker
# byte, which keeps the compressed blob small. The blob is decoded
# with binascii rather than the base64 module, whose import pulls in
# far more machinery than the decode itself.
_B64 = (
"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"
)
TABG = None
_ID = list(range(16))
_FV = [(3 - (p >> 2)) * 4 + (p & 3) for p in range(16)]
_TR = [(p & 3) * 4 + (p >> 2) for p in range(16)]
_FT = [_FV[_TR[p]] for p in range(16)]
MAP = (_ID, _ID, _FV, _ID, _TR, _TR, _FT, _TR)

# Blank slides per cell in D, L, R, U order (the canonical order):
# (new cell, letter, tile shift). The board is packed four bits per
# cell, cell p at bits (15 - p) * 4, so the tile at newpos is
# (packed >> shift) & 15 and sliding it XORs a mask into the packed
# board. Search-specific move tables (PMOVES for the pattern search,
# LMOVES for the linear-conflict search) are built from this only
# when the corresponding search first runs, so each file pays for
# just the machinery it uses.
SLIDES = []
for _bp in range(16):
    _r, _c = _bp >> 2, _bp & 3
    _ms = []
    for _step, _ch in ((4, 'D'), (-1, 'L'), (1, 'R'), (-4, 'U')):
        _np = _bp + _step
        if 0 <= _np <= 15 and abs((_np & 3) - _c) + abs((_np >> 2) - _r) == 1:
            _ms.append((_np, _ch, (15 - _np) << 2))
    SLIDES.append(tuple(_ms))
PMOVES = None
LMOVES = None
T5 = None
NODE_LIMIT = 400


class _Abort(Exception):
    pass


# The linear-conflict search (load_lc and solve_lc) is kept as
# source text and compiled on first use, like the pattern tables
# are decoded on first use: a file that goes straight to the
# pattern search never pays to compile code it will not run, and
# compiling this file at startup is a visible share of a short
# file's measured time.
_LC_SRC = r"""
def load_lc():
    global LMOVES, T5
    if LMOVES is not None:
        return
    # T5: linear-conflict cost of one line by its base-5 index (one
    # digit per cell: 0 for the blank or a tile whose goal line is
    # elsewhere, else the tile's goal coordinate along the line plus
    # 1); the line's tiles in board order must end in goal order,
    # each tile outside a longest increasing subsequence steps aside
    # and returns, costing 2, so T5[idx] = 2 * (tiles - LIS length).
    # The 625 costs (each 0, 2, 4 or 6) are packed two bits apiece
    # and expanded here.
    t5p = b'\x00P\x05\x15P\x00Q\x95j\xa9\x95V\t\x15U\xa5VZ%PTAUi\x95\x00Q\x05\x15PUR\x95j\xa9\x95V\x99\xaa\xff\xfa\xab\xafz\xa9\xa9\xea\xaf\xbe\xea\x95\xa6Z\xaa\xfa\xaaW\x99j\xa9\x95\xaa\x0e\x15U\xa5VZ%U\xa9\xa6\x9aj\xaa\xa5\xa6\xaa\xbf\xfa\xaaW\x9aj\xa9\xea\xab^e\xaa\xa5V\xaa:PTAUi\x95T\xa5Zj\xaa\xa9BEU\xa9\xa5\x96Zi\xaa\xa5\xaa\xafz\x95\xa9\x96Z\xa9\xea\x00Q\x05\x15PUR\x95j\xa9\x95\xa6\n\x15U\xa5VZ*PTAUi\xa5U\xa6Zj\xa5\xaa\x03'
    T5 = b"".join(bytes(((_b >> (2 * _k)) & 3) * 2
                        for _k in range(4)) for _b in t5p)[:625]
    # LMOVES[blank]: [new cell, letter, tile shift, combos, child
    # moves] per slide. combos[tile] = (Manhattan delta, packed XOR
    # mask, line1, delta1, line2, delta2, line3, delta3): a slide
    # touches at most three lines (its own row/column and the two
    # crossing lines; lines 0-3 are rows, 4-7 columns), and a zero
    # delta means that line's base-5 index is unchanged.
    lmoves = []
    for bp in range(16):
        r, c = bp >> 2, bp & 3
        entries = []
        for np_, ch, shn in SLIDES[bp]:
            pkm = (1 << ((15 - bp) << 2)) | (1 << shn)
            combos = [(0, 0, 0, 0, 0, 0, 0, 0)]
            for t in range(1, 16):
                gr, gc = GR[t], GC[t]
                mdd = (abs(r - gr) + abs(c - gc)
                       - abs((np_ >> 2) - gr) - abs((np_ & 3) - gc))
                if (np_ >> 2) == r:  # horizontal slide
                    c2 = np_ & 3
                    d1 = (gc + 1) * (P5[c] - P5[c2]) if gr == r else 0
                    d2 = (gr + 1) * P5[r] if gc == c else 0
                    d3 = -(gr + 1) * P5[r] if gc == c2 else 0
                    combos.append((mdd, t * pkm, r, d1, 4 + c, d2,
                                   4 + c2, d3))
                else:  # vertical slide
                    r2 = np_ >> 2
                    d1 = (gr + 1) * (P5[r] - P5[r2]) if gc == c else 0
                    d2 = (gc + 1) * P5[c] if gr == r else 0
                    d3 = -(gc + 1) * P5[c] if gr == r2 else 0
                    combos.append((mdd, t * pkm, 4 + c, d1, r, d2,
                                   r2, d3))
            entries.append([np_, ch, shn, tuple(combos), None])
        lmoves.append(entries)
    for bp in range(16):
        for e in lmoves[bp]:
            e[4] = tuple(x for x in lmoves[e[0]] if x[0] != bp)
    LMOVES = [tuple(entries) for entries in lmoves]



def solve_lc(board, md, bp, packed):
    # IDA* over Manhattan distance plus linear conflicts, both kept
    # current move by move, with a transposition table; canonical
    # by the same argument as solve_pdb. Raises _Abort once the
    # search grows past NODE_LIMIT nodes, so the caller can switch
    # a hard board to the pattern search instead of grinding here.
    load_lc()
    idx = [0] * 8
    for p in range(16):
        t = board[p]
        if t:
            r, c = p >> 2, p & 3
            if GR[t] == r:
                idx[r] += (GC[t] + 1) * P5[c]
            if GC[t] == c:
                idx[4 + c] += (GR[t] + 1) * P5[r]
    lcv = [T5[idx[i]] for i in range(8)]
    lc = sum(lcv)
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
        for _np, ch, sh, combos, cmoves in moves:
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

    bound = md + lc
    while True:
        tt[packed] = bound
        r = dfs(LMOVES[bp], 0, md, lc, packed, bound)
        if r <= bound:
            return ''.join(path[:r])
        bound = r


"""


# The pattern search (load_pdb and solve_pdb) is likewise kept as
# source text and compiled on first use, so a file of easy boards
# never pays to compile it either; each file compiles only the
# search it actually runs.
_PDB_SRC = r"""
def load_pdb():
    global TABG, PMOVES
    if TABG is not None:
        return
    import binascii
    import zlib
    raw = zlib.decompress(binascii.a2b_base64(_B64))
    te = raw[:65536]
    tm = raw[65536:131072]
    tf = raw[131072:196608]
    t3 = raw[196608:]
    TABG = (te, tm, tf, t3, te, tm, tf, t3)
    # PMOVES[blank]: [letter, tile shift, combos, child moves] per
    # slide, child moves being the new cell's slides with the undo
    # move removed. combos[tile] = (Manhattan delta, packed-board
    # XOR mask, row group, row index delta, column group, column
    # index delta, row table, column table): everything sliding
    # that tile into the blank changes in the pattern heuristic.
    pmoves = []
    for bp in range(16):
        entries = []
        for np_, ch, shn in SLIDES[bp]:
            pkm = (1 << ((15 - bp) << 2)) | (1 << shn)
            combos = [(0, 0, 0, 0, 0, 0, None, None)]
            for t in range(1, 16):
                rg = GR[t]
                cg = 4 + GC[t]
                dr = (MAP[rg][bp] - MAP[rg][np_]) << (4 * GC[t])
                dc = (MAP[cg][bp] - MAP[cg][np_]) << (4 * rg)
                mdd = (abs((bp >> 2) - rg) + abs((bp & 3) - GC[t])
                       - abs((np_ >> 2) - rg) - abs((np_ & 3) - GC[t]))
                combos.append((mdd, t * pkm, rg, dr, cg, dc,
                               TABG[rg], TABG[cg]))
            entries.append([np_, ch, shn, tuple(combos), None])
        pmoves.append(entries)
    for bp in range(16):
        for e in pmoves[bp]:
            e[4] = tuple(x for x in pmoves[e[0]] if x[0] != bp)
    PMOVES = [tuple(entries) for entries in pmoves]



def solve_pdb(board, md, bp, packed):
    # IDA* over the pattern-database heuristic. Moves are tried in
    # D, L, R, U order and the first solution found at the optimal
    # bound is returned: depth-first exploration enumerates
    # root-to-leaf paths in lexicographic order, the bound never
    # exceeds the optimum (it starts at the admissible heuristic,
    # parity-adjusted to the Manhattan parity, and jumps to the
    # smallest exceeded f), and every prune only removes subtrees
    # that provably contain no solution within the current budget
    # (a transposition entry certifies that its state's true
    # distance exceeds the budget it was stored with, so states on
    # the canonical path, whose distance equals their remaining
    # budget, are never pruned). The returned sequence is therefore
    # exactly the canonical shortest one.
    kv = [0] * 8
    for p in range(16):
        t = board[p]
        if t:
            rg = GR[t]
            gc = GC[t]
            kv[rg] += MAP[rg][p] << (4 * gc)
            kv[4 + gc] += MAP[4 + gc][p] << (4 * rg)
    s0 = 0
    s1 = 0
    for gidx in range(8):
        v = TABG[gidx][kv[gidx]]
        kv[gidx] |= v << 20
        if gidx < 4:
            s0 += v
        else:
            s1 += v
    path = [''] * 80
    tt = {}

    def dfs(moves, g, md, packed, bound, s0, s1,
            path=path, tt=tt, ttget=tt.get, kv=kv):
        ng = g + 1
        budget_r = bound - ng
        nb = 1 << 30
        for _np, ch, sh, combos, cmoves in moves:
            mdd, pkx, rg, dr, cg, dc, t0, t1 = combos[(packed >> sh) & 15]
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
            # The bound and the Manhattan distance share a parity,
            # so pdb <= budget_r exactly when the parity-adjusted
            # f = ng + pdb + ((nmd - pdb) & 1) fits the bound.
            if pdb > budget_r:
                f = ng + pdb + ((nmd - pdb) & 1)
                if f < nb:
                    nb = f
                continue
            if budget_r > 10:
                if ttget(npacked, -1) >= budget_r:
                    continue
                tt[npacked] = budget_r
            path[g] = ch
            kv[rg] = nr | (vr << 20)
            kv[cg] = nc | (vc << 20)
            r = dfs(cmoves, ng, nmd, npacked, bound, ns0, ns1)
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
        r = dfs(PMOVES[bp], 0, md, packed, bound, s0, s1)
        if r <= bound:
            return ''.join(path[:r])
        bound = r


"""


def ensure_pdb():
    if 'load_pdb' not in globals():
        exec(_PDB_SRC, globals())
    load_pdb()


def setup(board):
    # (Manhattan distance, blank cell, packed board, solvable).
    # Parity test: inversions among the tiles (blank ignored) plus
    # the blank's row counted from the bottom (1-based) is odd
    # exactly for solvable boards. The bounty guarantees solvable
    # boards; the test keeps a hypothetical unsolvable one from
    # searching forever.
    md = 0
    bp = 0
    packed = 0
    seen = 0
    inv = 0
    for p in range(16):
        t = board[p]
        packed |= t << ((15 - p) << 2)
        if t == 0:
            bp = p
        else:
            md += abs((p >> 2) - GR[t]) + abs((p & 3) - GC[t])
            inv += (seen >> (t + 1)).bit_count()
            seen |= 1 << t
    return md, bp, packed, (inv + (4 - (bp >> 2))) & 1 == 1


def solve(board, st):
    md, bp, packed, ok = st
    if md == 0 or not ok:
        return ''
    if TABG is not None:
        return solve_pdb(board, md, bp, packed)
    try:
        if 'solve_lc' not in globals():
            exec(_LC_SRC, globals())
        return solve_lc(board, md, bp, packed)
    except _Abort:
        ensure_pdb()
        return solve_pdb(board, md, bp, packed)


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
        boards = [nums[16 * i:16 * i + 16]
                  for i in range(len(nums) // 16)]
    # Repeated boards are solved once. Whether the pattern tables
    # are worth decoding is decided from the whole file up front:
    # several boards at Manhattan distance 12 or more, a couple of
    # far boards, or one far board repay the decode many times
    # over in saved search, while a file of easy boards stays on
    # the cheaper linear-conflict search, whose node limit still
    # hands any unexpectedly hard board over to the pattern search.
    uniq = {}
    for b in boards:
        k = bytes(b)
        if k not in uniq:
            uniq[k] = b
    setups = {k: setup(b) for k, b in uniq.items()}
    mds = [st[0] for st in setups.values()]
    if (sum(1 for x in mds if x >= 12) >= 3
            or (sum(mds) >= 36 and max(mds) >= 18)
            or (len(mds) == 1 and mds[0] >= 16)):
        ensure_pdb()
    cache = {k: solve(b, setups[k]) for k, b in uniq.items()}
    out = [cache[bytes(b)] for b in boards]
    os.makedirs(os.path.dirname(outpath) or '.', exist_ok=True)
    with open(outpath, 'w') as fh:
        fh.write('\n'.join(out) + ('\n' if out else ''))
    # The grader reads /output as another user; keep it readable.
    os.chmod(outpath, 0o644)


if __name__ == '__main__':
    main()
