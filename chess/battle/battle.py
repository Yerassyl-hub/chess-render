"""Chess army battle simulator -> reel spec.
usage: battle.py <countA> <typeA> <countB> <typeB> <seed> <out.json> [maxplies]
Side A (white) starts at the bottom (high rows), side B (dark) at the top. Pawns of A move to row 0,
pawns of B to row H-1; a pawn that reaches the far row breaks through and wins the battle."""
import random, json, sys, math
nA, tA, nB, tB, seed, out = int(sys.argv[1]), sys.argv[2], int(sys.argv[3]), sys.argv[4], int(sys.argv[5]), sys.argv[6]
MAXP = int(sys.argv[7]) if len(sys.argv) > 7 else 1400
random.seed(seed)
W = H = 24
V = {'P': 1, 'N': 3, 'B': 3.2, 'R': 5, 'Q': 9, 'K': 4}
board = {}; P0 = []; pid = 0
def place(n, typ, side):
    global pid
    width = 20 if n > 40 else (16 if n > 16 else max(4, min(16, n)))
    rows = math.ceil(n / width); k = 0
    for i in range(rows):
        r = (i + (1 if typ == 'P' and n < 100 else 0)) if side == 'B' else H - 1 - i - (1 if typ == 'P' and n < 100 else 0)
        m = min(width, n - k); c0 = (W - m) // 2
        for j in range(m):
            board[(c0 + j, r)] = (side, typ, pid); P0.append([pid, side, typ, c0 + j, r]); pid += 1; k += 1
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
    return 1 + 6 * (prog / (H - 1)) ** 4
def loss(sq, enemy):
    n, mv = attackers(sq, enemy)
    if not n: return 0
    me = board[sq]; d, _ = attackers(sq, me[0])
    v = val(me, sq)
    return v if not d else max(0, v - mv)
log = []; turn = 'A' if (tA != 'P') else 'B'
if tB == 'P' and tA != 'P': turn = 'A'
quiet = 0; result = None
for ply in range(MAXP):
    enemy = 'B' if turn == 'A' else 'A'
    mine = [k for k, v in board.items() if v[0] == turn]; ens = [k for k, v in board.items() if v[0] == enemy]
    thr = {p: loss(p, enemy) for p in mine}
    agg = min(1.0, max(0.0, (quiet - 24) / 30))
    best = None
    for sq in mine:
        pc = board[sq]
        for d, cap in moves(sq):
            vict = board.get(d)
            gain = val(vict, d) if cap else 0
            if pc[1] == 'P' and d[1] in (0, H - 1): gain += 1000
            board.pop(sq); board[d] = pc
            l = loss(d, enemy)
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
            sc = gain - l * (1 - 0.8 * agg)
            if pc[1] == 'P': sc += 0.12 + 0.02 * ((H - 1 - d[1]) if turn == 'A' else d[1])
            else:
                dist = min(max(abs(d[0] - e[0]), abs(d[1] - e[1])) for e in ens)
                dist0 = min(max(abs(sq[0] - e[0]), abs(sq[1] - e[1])) for e in ens)
                sc += (dist0 - dist) * (0.06 + 0.6 * agg)
            sc += random.random() * 0.3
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
    if quiet > 160: result = (None, 'stall'); break
    turn = enemy
left = {s: sum(1 for v in board.values() if v[0] == s) for s in 'AB'}
caps = sum(1 for e in log if 'cap' in e)
print(json.dumps({'args': sys.argv[1:6], 'plies': len(log), 'result': result, 'left': left, 'caps': caps}))
json.dump({'W': W, 'H': H, 'A': [nA, tA], 'B': [nB, tB], 'P0': P0, 'log': log, 'result': result, 'left': left}, open(out, 'w'))
