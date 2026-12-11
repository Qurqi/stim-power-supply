# Tabulates the MODE 3 / MODE 4 start-up runs (runs/*_m3.log, runs/*_m4.log) for the T1-swap test.
import re, glob

KEYS = [('hvp_avg', '+HV'), ('hvn_avg', '-HV'), ('hvp_early', '+HV-20ms'), ('hvn_early', '-HV-20ms'),
        ('hvp_max', '+HV pk'), ('hvn_min', '-HV pk'), ('it1_max', 'IT1 max'), ('it2_max', 'IT2 max'),
        ('cs_max', 'CS max'), ('brdp_max', 'brd+ pk'), ('brdn_min', 'brd- pk'), ('t_100v', 'T 100V')]

def val(s, k):
    m = re.search(r'^\s*%s\s*=\s*([-\d.eE+]+)' % k, s, re.M | re.I)
    return float(m.group(1)) if m else None

rows = []
for f in sorted(glob.glob('runs/*_m[34].log')):
    s = open(f).read()
    case = f[5:-4]
    ok = 'Timestep too small' not in s and val(s, 'hvp_avg') is not None
    rows.append((case, ok, {k: val(s, k) for k, _ in KEYS}))

print('%-16s' % 'case' + ''.join('%10s' % h for _, h in KEYS))
for case, ok, v in rows:
    cells = ''.join('%10s' % ('-' if v[k] is None else ('%.4g' % v[k])) for k, _ in KEYS)
    print('%-16s' % case + cells + ('' if ok else '   (did not finish)'))

print('\nSplit = (+HV) - |-HV|, highest rail = max(+HV, |-HV|) settled; failsafe trips at 108.8 V')
for case, ok, v in rows:
    if v['hvp_avg'] is None or v['hvn_avg'] is None:
        continue
    print('%-16s split %+6.2f V   highest %6.2f V   drift(last 20 ms) %+5.2f / %+5.2f V' % (
        case, v['hvp_avg'] + v['hvn_avg'], max(v['hvp_avg'], -v['hvn_avg']),
        v['hvp_avg'] - (v['hvp_early'] or 0), v['hvn_avg'] - (v['hvn_early'] or 0)))
