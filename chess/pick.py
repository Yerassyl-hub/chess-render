import sys, datetime
sys.path.insert(0, 'daily')
from games import GAMES
start = datetime.date(2026, 12, 17)
i = (datetime.date.today() - start).days % len(GAMES)
if len(sys.argv) > 1 and sys.argv[1]: print(sys.argv[1])
else: print(GAMES[i]['id'])
