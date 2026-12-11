# Builds the T1-swap test netlists from this folder's copy of stim_supply.cir (the original sim/ is untouched).
# T1 swapped = schematic copy with T1 mirrored: pins 7-10 (primary dot) -> SW, 3-6 -> VIN, 1 (secondary dot) -> SEC_P, 12 -> SGND.
# Interwinding capacitance (128 pF [DS]) is split ALPHA between the dot ends and 1-ALPHA between the finish ends
# [ASSUME: winding layering not published]. As in the original model, only the half whose two ends both switch is
# kept; the half between two DC nodes (VIN-SGND, VIN-(-HV)) is left out.
import re,itertools,os
src=open('stim_supply.cir').read()
T1_ORIG='''LT1p   T1_a T1_b 11u
RT1p   T1_b SW   18m
LT1s   0    T1_c 1.1m
RT1s   T1_c SEC_P 1.75'''
T1_SWAP='''LT1p   SW   T1_b 11u                                       ; SWAPPED: dot (pins 7-10) on SW
RT1p   T1_b T1_a 18m                                       ; pins 3-6 to VIN through VT1
LT1s   SEC_P T1_c 1.1m                                     ; SWAPPED: dot (pin 1) on SEC_P
RT1s   T1_c 0    1.75                                      ; pin 12 to SGND'''
CW='''Cw1    SW   SEC_P 64p                                       ; winding capacitance [DS 128 pF, split ASSUME]
Cw2    SW   SEC_N 64p'''
assert src.count(T1_ORIG)==1 and src.count(CW)==1
def cap(name,a,b,pf): return ('%s %s %s %gp'%(name,a,b,pf)) if pf>0 else '* %s omitted (0 pF in this case)'%name
loads={'m3':{'MODE':'3','TEND':'140m'},'m4':{'MODE':'4','TEND':'140m'}}   # full start-ups from 0 V (no preset state)
extra='''.meas TRAN HVp_early AVG V(HVP) FROM={TEND-21m} TO={TEND-20m}
.meas TRAN HVn_early AVG V(HVN) FROM={TEND-21m} TO={TEND-20m}
.end'''
for swap,a,(ln,ov) in itertools.product([0,1],[0,0.5,0.9,1],loads.items()):
    t=src
    if swap: t=t.replace(T1_ORIG,T1_SWAP)
    c1=(a if swap else 1-a)*128; c2=(1-a)*128
    t=t.replace(CW,cap('Cw1','SW','SEC_P',c1)+'   ; T1 switching-end capacitance\n'+cap('Cw2','SW','SEC_N',c2)+'   ; T2')
    for k,v in ov.items():
        t,n=re.subn(r'^\.param %s=.*$'%k,'.param %s=%s'%(k,v),t,flags=re.M); assert n==1,k
    t=t.replace('.options cshunt=1e-15','.options cshunt=1e-15 method=gear')
    t=re.sub(r'^Bm_.*\n','',t,flags=re.M)                       # README fix for t=0 'm_pin' timestep failures
    t=re.sub(r'^\.meas .*\bV\(M_.*\n','',t,flags=re.M)
    t=re.sub(r' V\(M_\w+\)','',t)
    t=re.sub(r'^\.end\s*$',extra,t,flags=re.M)
    open('runs/%s_a%g_%s.cir'%('swap' if swap else 'base',a,ln),'w').write(t)
print(sorted(os.listdir('runs')))
