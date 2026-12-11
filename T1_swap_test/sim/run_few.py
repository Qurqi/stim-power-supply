# Runs a handful of short preset-state cases, at most 2 at a time (12 parallel 140 ms start-ups exhausted RAM
# and crashed the desktop app). If t=0 does not converge, nudge the preset COMP start; if a run fails partway,
# move on to the next solver-option variant (none of them changes the steady state). Every attempt is logged
# to runs/<case>.attempts so a later failure doesn't hide what an earlier attempt did.
# Usage: python3 run_few.py swap_a0.9_full base_a0.9_full ...
import subprocess, os, re, sys, signal, concurrent.futures as cf
H = os.path.dirname(os.path.abspath(__file__))
NUDGE = [0, 0.002, -0.002, 0.005, -0.005, 0.01, -0.01, 0.02, -0.02, 0.05]
BASE_OPT = '.options cshunt=1e-15 method=gear'
OPTS = [BASE_OPT + ' interp',                      # what the tolerance sweep used
        BASE_OPT + ' reltol=0.002',                # got both light-load a=0.9 cases through
        BASE_OPT + ' interp reltol=0.002',
        BASE_OPT,
        '.options cshunt=1e-14 method=gear',
        BASE_OPT + ' gmin=1e-11',
        BASE_OPT + ' trtol=7 reltol=0.002']

def val(log, k):
    m = re.search(r'^\s*%s\s*=\s*([-\d.eE+]+)' % k, log, re.M | re.I)
    return float(m.group(1)) if m else None

def run(case):
    base = 'runs/' + case
    src = open(base + '.cir').read()
    assert BASE_OPT in src, case
    att = open(base + '.attempts', 'w')
    for opt in OPTS:
        for d in NUDGE:
            t = src.replace('V(COMP)={1.7*ON}', 'V(COMP)={%g*ON}' % (1.7 + d)).replace(BASE_OPT, opt)
            f = base + '_try.cir'
            open(f, 'w').write(t)
            p = subprocess.Popen(['flatpak', 'run', '--command=python3', 'org.kicad.KiCad', H + '/ngrun.py',
                                  H + '/' + f, H + '/' + base + '.log'],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            try:
                p.wait(timeout=1800)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid, signal.SIGKILL)
                att.write('%s | %+g | TIMEOUT\n' % (opt, d)); att.flush()
                break                                   # next option
            log = open(base + '.log').read()
            if val(log, 'hvp_avg') is not None and 'Timestep too small' not in log:
                att.write('%s | %+g | OK\n' % (opt, d)); att.close()
                open(base + '.opt', 'w').write('%s, COMP start %+g V\n' % (opt, d))
                return case, opt, d
            m = re.search(r'Timestep too small; time = ([-\d.eE+]+)', log)
            att.write('%s | %+g | fail at %s s\n' % (opt, d, m.group(1) if m else '?')); att.flush()
            if m and float(m.group(1)) > 1e-8:
                break                                   # mid-run failure: nudging won't help, next option
    att.close()
    return case, 'FAILED (see %s.attempts)' % base

os.chdir(H)
with cf.ThreadPoolExecutor(2) as ex:
    for r in ex.map(run, sys.argv[1:]):
        print(*r, flush=True)
