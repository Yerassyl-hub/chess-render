"""Chess army battle simulator -> reel spec.
usage: battle.py <countA> <typeA> <countB> <typeB> <seed> <out.json> [maxplies]
Side A (white) starts at the bottom (high rows), side B (dark) at the top. Pawns of A move to row 0,
pawns of B to row H-1; a pawn that reaches the far row breaks through and wins the battle."""
import random, json, sys, math
nA, tA, nB, tB, seed, out = int(sys.argv[1]), sys.argv[2], int(sys.argv[3]), sys.argv[4], int(sys.argv[5]), sys.argv[6]
MAXP = int(sys.argv[7]) if len(sys.argv) > 7 else 1400
random.seed(seed)
import os
W = int(os.environ.get('BW', 24)); H = int(os.environ.get('BH', W))
V = {'P': 1, 'N': 3, 'B': 3.2, 'R': 5, 'Q': 9, 'K': 4}
board = {}; P0 = []; pid = 0
def place(n, typ, side):
    global pid
    width = int(os.environ['PW']) if (os.environ.get('PW') and n > 40) else 20 if n > 40 else (16 if n > 16 else max(4, min(16, n)))
    rows = math.ceil(n / width); k = 0
    for i in range(rows):
        r = (i + (1 if typ == 'P' and n < 100 else 0)) if side == 'B' else H - 1 - i - (1 if typ == 'P' and n < 100 else 0)
        m = min(width, n - k); c0 = (W - m) // 2
        for j in range(m):
            board[(c0 + j, r)] = (side, typ, pid); P0.append([pid, side, typ, c0 + j, r]); pid += 1; k += 1
if tA == 'ARMY':
    W, H = 24, int(sys.argv[8]) if len(sys.argv) > 8 else 26
    BACK = 'RNBQKBNR'
    def armies(n, side):
        global pid
        layers = []; left = n
        while left > 0: k = min(3, left); layers.append(k); left -= k
        for li, k in enumerate(layers):
            c0 = (W - 8 * k) // 2
            back_r = 2 * li if side == 'B' else H - 1 - 2 * li
            pawn_r = back_r + (1 if side == 'B' else -1)
            for a in range(k):
                for j in range(8):
                    for r, ty in ((back_r, BACK[j]), (pawn_r, 'P')):
                        board[(c0 + 8 * a + j, r)] = (side, ty, pid); P0.append([pid, side, ty, c0 + 8 * a + j, r]); pid += 1
    armies(nA, 'A'); armies(nB, 'B')
else:
    place(nA, tA, 'A'); place(nB, tB, 'B')
D8 = [(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]
KN = [(1,2),(2,1),(-1,2),(-2,1),(1,-2),(2,-1),(-1,-2),(-2,-1)]
SLIDE = {'B': D8[4:], 'R': D8[:4], 'Q': D8}
def fwd(side): return -1 if side == 'A' else 1
def inb(c, r): return 0 <= c < W and 0 <= r < H
def moves(sq):
    side, typ, _ = board[sq]; c, r = sq; o = []
    def tgt(x, y):
        if not inb(x, y): return
        p = board.get((x, y))
        if p is None: o.append(((x, y), False))
        elif p[0] != side: o.append(((x, y), True))
    if typ in SLIDE:
        for dc, dr in SLIDE[typ]:
            x, y = c + dc, r + dr
            while inb(x, y):
                p = board.get((x, y))
                if p is not None:
                    if p[0] != side: o.append(((x, y), True))
                    break
                o.append(((x, y), False)); x += dc; y += dr
    elif typ == 'N':
        for dc, dr in KN: tgt(c + dc, r + dr)
    elif typ == 'K':
        for dc, dr in D8: tgt(c + dc, r + dr)
    else:  # pawn
        f = fwd(side)
        if inb(c, r + f) and (c, r + f) not in board: o.append(((c, r + f), False))
        for dc in (-1, 1):
            p = board.get((c + dc, r + f))
            if p is not None and p[0] != side: o.append(((c + dc, r + f), True))
    return o
def attackers(sq, side):  # (count, min value) of `side` pieces attacking sq
    c, r = sq; n = 0; mv = 99
    def hit(x, y, types):
        p = board.get((x, y))
        return p is not None and p[0] == side and p[1] in types
    for dc, dr in KN:
        if hit(c + dc, r + dr, 'N'): n += 1; mv = min(mv, V['N'])
    for dc, dr in D8:
        if hit(c + dc, r + dr, 'K'): n += 1; mv = min(mv, V['K'])
    f = fwd(side)
    for dc in (-1, 1):
        if hit(c + dc, r - f, 'P'): n += 1; mv = min(mv, 1)
    for i, (dc, dr) in enumerate(D8):
        x, y = c + dc, r + dr
        while inb(x, y):
            p = board.get((x, y))
            if p is not None:
                if p[0] == side and (p[1] == 'Q' or (p[1] == 'R' and i < 4) or (p[1] == 'B' and i >= 4)):
                    n += 1; mv = min(mv, V[p[1]])
                break
            x += dc; y += dr
    return n, mv
def val(p, sq):
    if p[1] != 'P': return V[p[1]]
    prog = (H - 1 - sq[1]) if p[0] == 'A' else sq[1]
    rem = H - 1 - prog
    return 1 + 6 * (prog / (H - 1)) ** 4 + {1: 14, 2: 8, 3: 4, 4: 2}.get(rem, 0)
def rem_of(sq, side): return sq[1] if side == 'A' else H - 1 - sq[1]
def path_of(sq, side):
    f = fwd(side); out = [sq]; y = sq[1] + f
    while inb(sq[0], y): out.append((sq[0], y)); y += f
    return out
def loss(sq, enemy):
    n, mv = attackers(sq, enemy)
    if not n: return 0
    me = board[sq]; d, _ = attackers(sq, me[0])
    v = val(me, sq)
    return v if not d else max(0, v - mv)
log = []; turn = 'A' if (tA != 'P') else 'B'
if tB == 'P' and tA != 'P': turn = 'A'
quiet = 0; result = None
CAREFUL = os.environ.get('CAREFUL', '')
for ply in range(MAXP):
    enemy = 'B' if turn == 'A' else 'A'
    mine = [k for k, v in board.items() if v[0] == turn]; ens = [k for k, v in board.items() if v[0] == enemy]
    thr = {p: loss(p, enemy) for p in mine}
    agg = min(1.0, max(0.0, (quiet - 24) / 30))
    best = None
    RUN = []
    for e in ens:
        if board[e][1] == 'P':
            rm = rem_of(e, enemy)
            if rm <= H // 2: RUN.append((rm, e))
    RUN.sort(); RUN = [(e, ((H - 1 - rm) / (H - 1)) ** 3 * 6, set(path_of(e, enemy))) for rm, e in RUN[:4]]
    for sq in mine:
        pc = board[sq]
        if RUN and pc[1] != 'P':
            t0 = set(t for t, _ in moves(sq)) | {sq}
            ctrl0 = sum(dg for e, dg, pth in RUN if t0 & pth)
        for d, cap in moves(sq):
            vict = board.get(d)
            gain = val(vict, d) if cap else 0
            if pc[1] == 'P' and d[1] in (0, H - 1): gain += 1000
            board.pop(sq); board[d] = pc
            l = loss(d, enemy)
            dbon = 0
            if RUN and pc[1] != 'P':
                t1 = set(t for t, _ in moves(d)) | {d}
                dbon = sum(dg for e, dg, pth in RUN if t1 & pth) - ctrl0
                e0, dg0, _ = RUN[0]
                dbon += 0.15 * dg0 * (max(abs(sq[0] - e0[0]), abs(sq[1] - e0[1])) - max(abs(d[0] - e0[0]), abs(d[1] - e0[1]))) / 4
            for p, lv in thr.items():
                if lv and p != sq and lv > l: l = max(l, loss(p, enemy))
            if pc[1] != 'P' or True:  # exposure through the vacated square (sliders only)
                for i, (dc, dr) in enumerate(D8):
                    x, y = sq[0] + dc, sq[1] + dr; a = None
                    while inb(x, y):
                        if (x, y) in board: a = (x, y); break
                        x += dc; y += dr
                    if a and board[a][0] == turn and a != d:
                        ll = loss(a, enemy)
                        if ll > l: l = ll
            board.pop(d); board[sq] = pc
            if vict: board[d] = vict
            sc = gain - l * (1 - 0.8 * agg) if turn not in CAREFUL else gain - 1.5 * l
            if pc[1] == 'P': sc += 0.12 + 0.02 * ((H - 1 - d[1]) if turn == 'A' else d[1])
            else:
                dist = min(max(abs(d[0] - e[0]), abs(d[1] - e[1])) for e in ens)
                dist0 = min(max(abs(sq[0] - e[0]), abs(sq[1] - e[1])) for e in ens)
                sc += (dist0 - dist) * ((0.06 + 0.6 * agg) if turn not in CAREFUL else 0.15)
            sc += dbon + random.random() * 0.3
            if best is None or sc > best[0]: best = (sc, sq, d, cap)
    if best is None: turn = enemy; continue
    _, sq, d, cap = best
    pc = board[sq]; ev = {'s': turn, 'id': pc[2], 'from': list(sq), 'to': list(d)}
    if cap: ev['cap'] = board[d][2]; quiet = 0
    else: quiet += 1
    board[d] = board.pop(sq); log.append(ev)
    if pc[1] == 'P' and d[1] in (0, H - 1): result = (turn, 'breakthrough'); break
    nA_ = sum(1 for v in board.values() if v[0] == 'A'); nB_ = len(board) - nA_
    if nA_ == 0: result = ('B', 'wipe'); break
    if nB_ == 0: result = ('A', 'wipe'); break
    if quiet > int(os.environ.get('QL', 160)): result = (None, 'stall'); break
    turn = enemy
left = {s: sum(1 for v in board.values() if v[0] == s) for s in 'AB'}
caps = sum(1 for e in log if 'cap' in e)
print(json.dumps({'W':W,'H':H,'args': sys.argv[1:6], 'plies': len(log), 'result': result, 'left': left, 'caps': caps}))
json.dump({'W': W, 'H': H, 'A': [nA, tA], 'B': [nB, tB], 'P0': P0, 'log': log, 'result': result, 'left': left}, open(out, 'w'))
