import chess, json, sys, math
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from games import GAMES

def build(g):
    moves = g['san'].split()
    n = len(moves)
    F = n - g['focus']                      # first focus ply
    mmax = g.get('montage_max', 36)
    m0 = max(0, F - mmax)                   # montage start ply (position set up at t=0)
    b = chess.Board()
    for m in moves[:m0]: b.push_san(m)
    pieces = []; occ = {}
    for sq, p in b.piece_map().items():
        pid = len(pieces); pieces.append(dict(id=pid, sym=p.symbol(), sq=sq)); occ[sq] = pid
    norm = lambda i: i if i >= 0 else n + i
    caps = {norm(c[0]): (c[1], c[2]) for c in g['caps']}
    brill = {norm(i) for i in g['brill']}
    plies = []
    t = 2.2 if m0 == 0 else 2.6
    montage_dt = min(0.7, max(0.26, 7.0 / max(1, F - m0)))
    for i in range(m0, n):
        mv = b.parse_san(moves[i]); piece = b.piece_at(mv.from_square)
        victim = occ.get(mv.to_square)
        rook = None
        if b.is_castling(mv):
            rf, rt = (7, 5) if chess.square_file(mv.to_square) == 6 else (0, 3)
            r = chess.square_rank(mv.from_square)
            rook = dict(id=occ[r*8+rf], frm=r*8+rf, to=r*8+rt)
        focus = i >= F
        cap = b.is_capture(mv)
        b.push(mv)
        check = b.is_check(); mate = b.is_checkmate()
        key = focus and (cap or check or i in caps or i in brill or mate)
        dur = (1.5 if mate else 1.15 if key else 0.85) if focus else round(montage_dt * 0.85, 3)
        if i in brill: dur = 1.4
        p = dict(i=i, san=moves[i], frm=mv.from_square, to=mv.to_square, piece=piece.symbol(), mover=occ[mv.from_square],
                 victim=victim, start=round(t, 3), dur=dur, check=check, mate=mate, focus=focus, key=key,
                 king=(b.king(b.turn) if check else None), brill=i in brill, rook=rook)
        del occ[mv.from_square]; occ[mv.to_square] = p['mover']
        if rook: occ.pop(rook['frm']); occ[rook['to']] = rook['id']
        plies.append(p)
        if focus:
            gap = 1.0 if i in caps else (0.55 if key else 0.3)
            if i in brill: gap = 1.3
            t += dur + gap
        else:
            t += montage_dt
            if i == F - 1: t += 0.5
    assert b.is_checkmate()
    mate_t = plies[-1]['start'] + plies[-1]['dur']
    mk = b.king(b.turn); king_id = occ[mk]
    outro = mate_t + 2.6
    total = outro + 5.6
    # camera shots
    shots = []
    def orbit(tx, tz, ty, az, dist, h):
        a = math.radians(az); return dict(pos=[tx + math.sin(a)*dist, h, tz + math.cos(a)*dist], tgt=[tx, ty, tz])
    sqxz = lambda s: ((s % 8) - 3.5, 3.5 - s // 8)
    focus_plies = [p for p in plies if p['focus']]
    first_focus = focus_plies[0]['start']
    side = 1 if plies[0]['piece'].isupper() else -1
    shots.append(dict(t0=0, t1=2.3, a=dict(pos=[0.5, 15, 6], tgt=[0, 0, 0]), b=orbit(0, 0, 0, -35, 9.5, 6.5)))
    shots.append(dict(t0=2.3, t1=first_focus - 0.15, a=orbit(0, 0, 0, -35, 9.5, 6.5), b=orbit(0, 0, 0, 35, 9.2, 6.2)))
    alt = 1
    for k, p in enumerate(focus_plies):
        t0 = p['start'] - 0.15 if k else first_focus - 0.15
        t1 = focus_plies[k+1]['start'] - 0.15 if k + 1 < len(focus_plies) else mate_t + 0.6
        fx, fz = sqxz(p['frm']); tx, tz = sqxz(p['to'])
        white = p['piece'].isupper(); base = 0 if white else 180
        alt = -alt; az = base + alt * (30 + (k * 17) % 30)
        knight = p['piece'].lower() == 'n'
        d0, h0 = (4.8, 2.7) if not p['mate'] else (4.6, 3.0)
        if not p['key'] and k % 3 == 2:   # occasional wide shot
            shots.append(dict(t0=t0, t1=t1, a=orbit(0, 0, 0, base + alt * 20, 8.6, 5.6), b=orbit(0, 0, 0, base - alt * 5, 8.2, 5.2)))
            continue
        shots.append(dict(t0=t0, t1=t1, a=orbit((fx+tx)/2, (fz+tz)/2, 0.4, az, d0, h0), b=orbit(tx, tz, 0.45, az + alt * 25, d0 - 0.7, h0 - 0.35)))
    kx, kz = sqxz(mk)
    mside = 0 if plies[-1]['piece'].isupper() else 180
    shots.append(dict(t0=mate_t + 0.6, t1=total, a=orbit(kx, kz, 0.9, mside + 10, 4.4, 2.6), b=orbit(kx, kz, 1.0, mside + 40, 8.5, 6.0)))
    # captions
    capl = []
    capl.append(dict(t0=0.4, t1=max(3.6, first_focus - 4.8 if first_focus > 9 else first_focus - 0.4), en=g['hook'][0], ru=g['hook'][1], size=58, y=250, glow='w'))
    capl.append(dict(t0=first_focus - 4.5 if first_focus > 9 else 99, t1=first_focus - 0.5, en=g['players'] + '\n' + g['year'], ru=g['playersRU'] + '\n' + g['yearRU'], size=40, y=250, glow='b'))
    for p in focus_plies:
        if p['i'] in caps and not p['mate']:
            en, ru = caps[p['i']]
            capl.append(dict(t0=p['start'] + 0.05, t1=p['start'] + p['dur'] + 1.0, en=en, ru=ru, size=62, y=260, glow='w'))
        elif p['check'] and not p['mate']:
            capl.append(dict(t0=p['start'] + p['dur'], t1=p['start'] + p['dur'] + 0.8, en='Check!', ru='Шах!', size=74, y=250, glow='r'))
    capl.append(dict(t0=mate_t + 0.2, t1=outro, en='CHECKMATE.', ru='МАТ.', size=110, y=300, glow='o'))
    badges = [dict(t0=p['start'] + 0.2, t1=p['start'] + p['dur'] + 1.0, text='!!', color='#26c2a3') for p in focus_plies if p['brill']]
    badges.append(dict(t0=mate_t, t1=outro - 0.2, text='#', color='#e02f2f'))
    return dict(id=g['id'], pieces=pieces, plies=plies, shots=shots, caps=capl, badges=badges, mate_t=round(mate_t, 3),
                mate_sq=mk, mate_king=king_id, outro=round(outro, 3), total=round(total, 2),
                title=g['title'], titleRU=g['titleRU'], sub=g['players'] + ' · ' + g['year'], subRU=g['playersRU'] + ' · ' + g['yearRU'],
                outro_en=g['outro'][0], outro_ru=g['outro'][1])

if __name__ == '__main__':
    gid = sys.argv[1]; out = sys.argv[2]
    g = next(x for x in GAMES if x['id'] == gid)
    s = build(g); json.dump(s, open(out, 'w'))
    print(gid, 'total', s['total'], 'mate', s['mate_t'], 'plies', len(s['plies']))
