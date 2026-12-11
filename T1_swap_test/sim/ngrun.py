# Runs one netlist through KiCad's bundled libngspice (no ngspice CLI on this machine). Usage: ngrun.py file.cir file.log
import ctypes,sys,time
lib=ctypes.CDLL('/app/lib/libngspice.so.0')
P=ctypes.c_void_p
SC=ctypes.CFUNCTYPE(ctypes.c_int,ctypes.c_char_p,ctypes.c_int,P)
CE=ctypes.CFUNCTYPE(ctypes.c_int,ctypes.c_int,ctypes.c_bool,ctypes.c_bool,ctypes.c_int,P)
BG=ctypes.CFUNCTYPE(ctypes.c_int,ctypes.c_bool,ctypes.c_int,P)
log=open(sys.argv[2],'w')
def sc(s,i,p):
    log.write(s.decode(errors='replace').replace('stdout ','',1)+'\n'); log.flush(); return 0
def ss(s,i,p): return 0
def ce(st,unl,q,i,p): return 0
def bg(r,i,p): return 0
cbs=(SC(sc),SC(ss),CE(ce),BG(bg))
lib.ngSpice_Init(cbs[0],cbs[1],cbs[2],None,None,cbs[3],None)
t=time.time()
lib.ngSpice_Command(b'set ngbehavior=ltpsa')
lib.ngSpice_Command(('source '+sys.argv[1]).encode())
lib.ngSpice_Command(b'run')
log.write('ELAPSED %.0f s\n'%(time.time()-t)); log.close()
