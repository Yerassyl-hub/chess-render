"""Turn a simulated battle (battle.py output) into a reel spec: timing, camera close-ups, texts.
usage: battle_spec.py <battle.json> <spec.json>"""
import json, math, sys
d = json.load(open(sys.argv[1])); L = d['log']; N = len(L)
TOTAL, T0, T1 = 60.0, 3.4, 51.5
EN = {'P': ('PAWN', 'PAWNS'), 'N': ('KNIGHT', 'KNIGHTS'), 'B': ('BISHOP', 'BISHOPS'), 'R': ('ROOK', 'ROOKS'), 'Q': ('QUEEN', 'QUEENS'), 'K': ('KING', 'KINGS')}
RU = {'P': ('ПЕШКА', 'ПЕШКИ', 'ПЕШЕК'), 'N': ('КОНЬ', 'КОНЯ', 'КОНЕЙ'), 'B': ('СЛОН', 'СЛОНА', 'СЛОНОВ'), 'R': ('ЛАДЬЯ', 'ЛАДЬИ', 'ЛАДЕЙ'), 'Q': ('ФЕРЗЬ', 'ФЕРЗЯ', 'ФЕРЗЕЙ'), 'K': ('КОРОЛЬ', 'КОРОЛЯ', 'КОРОЛЕЙ')}
RU_PL = {'P': 'ПЕШКИ', 'N': 'КОНИ', 'B': 'СЛОНЫ', 'R': 'ЛАДЬИ', 'Q': 'ФЕРЗИ', 'K': 'КОРОЛИ'}
def ru_n(n, t):
    f = RU[t]; m10, m100 = n % 10, n % 100
    w = f[0] if m10 == 1 and m100 != 11 else (f[1] if 2 <= m10 <= 4 and not 12 <= m100 <= 14 else f[2])
    return f'{n} {w}'
def en_n(n, t): return f'{n} {EN[t][0] if n == 1 else EN[t][1]}'
(nA, tA), (nB, tB) = d['A'], d['B']
win, how = d['result']; left = d['left']
# ---- timing: one slot per ply, or several plies per slot for very long battles
g = max(1, math.ceil(N / 380)); S = math.ceil(N / g)
w = [1 + 5 * math.exp(-j / 4) + 0.6 * math.exp(-j / 20) + 1.2 * math.exp(-(S - 1 - j) / 12) for j in range(S)]
tot = sum(w); starts = []; t = T0
for j in range(S): dur = w[j] / tot * (T1 - T0); starts.append((t, dur)); t += dur
times = []
for k in range(N):
    st, dur = starts[k // g]; o = (k % g) / g
    times.append([round(st + dur * o, 4), round(dur / g, 4)])
# ---- close-ups: a piece that moves a lot, stays local and survives the window
cap_k = {e['cap']: k for k, e in enumerate(L) if 'cap' in e}
moves_of = {}
for k, e in enumerate(L): moves_of.setdefault(e['id'], []).append(k)
home = {p[0]: (p[3], p[4]) for p in d['P0']}
def pos_at(pid, t):
    p = home[pid]
    for k in moves_of.get(pid, []):
        if times[k][0] <= t: p = tuple(L[k]['to'])
        else: break
    return p
close = []
for centre in (0.3, 0.55, 0.78):
    best = None
    for a10 in range(int((T0 + (T1 - T0) * (centre - 0.1)) * 2), int((T0 + (T1 - T0) * (centre + 0.1)) * 2)):
        a = a10 / 2; b = a + 3.0
        for pid, ks in moves_of.items():
            n = sum(1 for k in ks if a - 0.5 <= times[k][0] <= b)
            if n < 2: continue
            if pid in cap_k and times[cap_k[pid]][0] < b - 0.6: continue
            pts = [pos_at(pid, a - 0.5 + i * 0.2) for i in range(21)]
            mx = sum(p[0] for p in pts) / 21; my = sum(p[1] for p in pts) / 21
            spread = max(max(abs(p[0] - mx), abs(p[1] - my)) for p in pts)
            caps = sum(1 for k in ks if a <= times[k][0] <= b and 'cap' in L[k])
            sc = caps * 2 + n * 0.5 - spread * 0.8
            if best is None or sc > best[0]: best = (sc, a, b, pid)
    if best: close.append([best[1], best[2], best[3]])
# ---- texts
side_t = {'A': tA, 'B': tB}
title_en = [en_n(nA, tA), en_n(nB, tB)]; title_ru = [ru_n(nA, tA), ru_n(nB, tB)]
if win is None:
    win_en, win_ru, sub_en, sub_ru = "IT'S A DRAW", 'НИЧЬЯ', 'Nobody could finish the job', 'Никто не смог добить соперника'
elif how == 'breakthrough':
    win_en, win_ru = 'PAWNS BREAK THROUGH', 'ПЕШКИ ПРОРВАЛИСЬ'
    sub_en, sub_ru = f'{left[win]} pawns still standing', f'На доске ещё {ru_n(left[win], "P").lower()}'
else:
    t = side_t[win]; n0 = nA if win == 'A' else nB; lft = left[win]
    RU1 = {'P': 'ПЕШКА ПОБЕДИЛА', 'N': 'КОНЬ ПОБЕДИЛ', 'B': 'СЛОН ПОБЕДИЛ', 'R': 'ЛАДЬЯ ПОБЕДИЛА', 'Q': 'ФЕРЗЬ ПОБЕДИЛ', 'K': 'КОРОЛЬ ПОБЕДИЛ'}
    win_en, win_ru = (f'{EN[t][1]} WIN', f'{RU_PL[t]} ПОБЕДИЛИ') if n0 > 1 else (f'THE {EN[t][0]} WINS', RU1[t])
    if lft == n0: sub_en, sub_ru = ('Not a single loss' if n0 > 1 else 'Without a scratch'), 'Без единой потери'
    elif lft > n0 / 2: sub_en, sub_ru = f'{lft} of {n0} survive', f'Выжили {lft} из {n0}'
    elif lft == 1: sub_en, sub_ru = f'Only 1 {EN[t][0].lower()} survives', f'Выжил только 1 {RU[t][0].lower()}'
    else: sub_en, sub_ru = f'Only {lft} {EN[t][1].lower()} survive', f'Выжили только {ru_n(lft, t).lower()}'
spec = dict(d, kind='battle', times=times, T_END=T1, TOTAL=TOTAL, total=TOTAL, drop_t=10.0, close=close,
            title_en=title_en, title_ru=title_ru, win_en=win_en, win_ru=win_ru, sub_en=sub_en, sub_ru=sub_ru,
            label_en=[f'{EN[tA][1 if nA > 1 else 0]} LEFT', f'{EN[tB][1 if nB > 1 else 0]} LEFT'],
            label_ru=[f'ОСТАЛОСЬ {RU[tA][2]}' if nA > 1 else RU[tA][0], f'ОСТАЛОСЬ {RU[tB][2]}' if nB > 1 else RU[tB][0]],
            title=f'{title_en[0]} vs {title_en[1]}', titleRU=f'{title_ru[0]} против {title_ru[1]}')
json.dump(spec, open(sys.argv[2], 'w'))
print(spec['title'], '|', spec['titleRU'], '|', win_en, sub_en, '|', win_ru, sub_ru, '| slots', S, 'g', g, 'close', close)
