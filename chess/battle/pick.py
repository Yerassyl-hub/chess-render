"""Pick today's battle and build its reel spec.
usage: pick.py "<battle file name or empty>" <out spec.json>
Battles play in order from 2026-12-17, one per day, then the list repeats."""
import sys, os, datetime, subprocess
here = os.path.dirname(os.path.abspath(__file__)); lib = os.path.join(here, '..', 'battles')
files = sorted(f for f in os.listdir(lib) if f.endswith('.json'))
want = sys.argv[1].strip() if len(sys.argv) > 1 else ''
if want: f = next(x for x in files if want in x)
else: f = files[(datetime.date.today() - datetime.date(2026, 12, 17)).days % len(files)]
print('battle', f, file=sys.stderr)
subprocess.run([sys.executable, os.path.join(here, 'battle_spec.py'), os.path.join(lib, f), sys.argv[2]], check=True)
