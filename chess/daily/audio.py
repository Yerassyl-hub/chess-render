import numpy as np, json, wave
import sys
SPEC=json.load(open(sys.argv[1])); OUT=sys.argv[2]
SR=48000; T=SPEC['total']; N=int(SR*T)
rng=np.random.default_rng(1)
t=np.arange(N)/SR
L=np.zeros(N); R=np.zeros(N)
def add(sig, start, pan=0.0, gain=1.0):
    i=int(start*SR); n=min(len(sig), N-i)
    if n<=0: return
    L[i:i+n]+=sig[:n]*gain*np.sqrt(0.5*(1-pan)); R[i:i+n]+=sig[:n]*gain*np.sqrt(0.5*(1+pan))
def env(n, a, d):
    e=np.ones(n); na=max(1,int(a*SR)); e[:na]=np.linspace(0,1,na); e*=np.exp(-np.arange(n)/SR/d) if d else 1; return e
def lp(x, a):  # one-pole lowpass, vectorised via lfilter-like loop in chunks
    from scipy.signal import lfilter
    return lfilter([1-a],[1,-a],x)
try:
    import scipy
except ImportError:
    raise SystemExit("need scipy")
from scipy.signal import lfilter, butter, sosfilt, fftconvolve
def bp(x, lo, hi, order=2):
    sos=butter(order,[lo,hi],btype='band',fs=SR,output='sos'); return sosfilt(sos,x)
def lpf(x, f, order=2):
    sos=butter(order,f,btype='low',fs=SR,output='sos'); return sosfilt(sos,x)
def hpf(x, f, order=2):
    sos=butter(order,f,btype='high',fs=SR,output='sos'); return sosfilt(sos,x)

# --- pad: D minor drone, evolving
def saw(f, tt): return 2*((tt*f)%1)-1
pad=np.zeros(N)
ff=[p['start'] for p in SPEC['plies'] if p['focus']][0]; M=SPEC['mate_t']; O=SPEC['outro']; mid=ff+(M-ff)*0.55
chords=[(0,ff,[73.42,110.0,146.83,174.61]), (ff,mid,[69.30,103.83,138.59,207.65]), (mid,M,[65.41,98.0,155.56,196.0]), (M,T,[73.42,110.0,146.83,220.0])]
for a,b,fs in chords:
    i0,i1=int(a*SR),int(b*SR); tt=t[i0:i1]
    seg=np.zeros(i1-i0)
    for f in fs:
        for det in (-0.12,0.0,0.13): seg+=saw(f*(1+det/100*3), tt+rng.random())
    seg=lpf(seg, 900 if a<27 else 1400)
    fade=np.ones(len(seg)); k=int(0.8*SR); fade[:k]=np.linspace(0,1,k); fade[-k:]=np.linspace(1,0,k)
    pad[i0:i1]+=seg*fade
pad*= (0.5+0.5*np.sin(2*np.pi*0.1*t))*0.25+0.75
pad*=0.035
# sub drone
sub=np.sin(2*np.pi*36.7*t)*0.12
PADG=0.35 if len(sys.argv)>3 else 1.0
L+=(pad+sub)*PADG; R+=(np.roll(pad,240)+sub)*PADG

# --- pulse (ticking) during opening montage, heartbeat later
def thump(f0=55, dur=0.35, g=1.0):
    n=int(dur*SR); tt=np.arange(n)/SR; f=f0*(1+2*np.exp(-tt*30)); ph=2*np.pi*np.cumsum(f)/SR
    return np.sin(ph)*np.exp(-tt*9)*g
for k in np.arange(1.5, ff-0.3, 0.5): add(thump(60,0.25,0.35), k)
for k in np.arange(mid, M-0.4, 0.8):
    add(thump(50,0.3,0.6), k); add(thump(50,0.3,0.4), k+0.22)

# --- clacks for every move arrival
plies=SPEC['plies']
KEY={p['i'] for p in plies if p['key']}
def clack(g=1.0, bright=1.0):
    n=int(0.18*SR); noise=rng.standard_normal(n)
    x=bp(noise, 900*bright, 5000*bright)*np.exp(-np.arange(n)/SR*55)
    tone=np.sin(2*np.pi*(700+rng.random()*300)*np.arange(n)/SR)*np.exp(-np.arange(n)/SR*40)*0.4
    return (x*0.6+tone)*g
def boom(g=1.0, big=False):
    n=int((3.5 if big else 1.6)*SR); tt=np.arange(n)/SR
    f=38*(1+3*np.exp(-tt*12)); s=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt*(1.4 if big else 3))
    nz=lpf(rng.standard_normal(n), 1800 if big else 2500)*np.exp(-tt*(2.0 if big else 5))*0.6
    crack=hpf(rng.standard_normal(n),2000)*np.exp(-tt*25)*0.5
    return (s+nz+crack)*g
def whoosh(dur, g=1.0):
    n=int(dur*SR); tt=np.arange(n)/SR; x=rng.standard_normal(n)
    fc=np.linspace(300,4000,n); out=np.zeros(n); seg=int(SR*0.05)
    for i in range(0,n,seg):
        lo=max(60,fc[i]*0.5); hi=min(20000,fc[i]*1.6); out[i:i+seg]=bp(x[i:i+seg],lo,hi)
    e=np.linspace(0,1,n)**2
    return out*e*g
def shimmer(dur, g=1.0):
    n=int(dur*SR); tt=np.arange(n)/SR; s=np.zeros(n)
    for f in (1174.7,1396.9,1760.0,2349.3): s+=np.sin(2*np.pi*f*tt+rng.random()*6)*(0.5+0.5*np.sin(2*np.pi*(3+rng.random()*3)*tt))
    return s*np.exp(-tt*1.2)*g*0.12
for p in plies:
    end=p['start']+p['dur']; key=p['i'] in KEY; pan=((p['to']%8)-3.5)/5
    add(clack(0.5 if not key else 0.9), end, pan)
    if key: add(whoosh(p['dur'],0.25), p['start'], pan)
    if p['victim'] is not None:
        add(boom(0.35 if not key else 0.8), end, pan)
        if key: add(shimmer(2.0,1.0), end, -pan)
    if p['brill']: add(shimmer(3.0,1.4), p['start']+0.2)
# risers
MATE=M
add(whoosh(2.0,0.35), max(0,mid-2.0)); add(whoosh(2.8,0.5), max(0,MATE-2.7))
add(boom(0.7,True), MATE); add(boom(0.4,True), MATE+0.25, 0.4); add(boom(0.4,True), MATE+0.25, -0.4)
# fire crackle after mate
n=int(3*SR); cr=np.zeros(n)
for k in range(400):
    i=int(rng.random()*n*0.9); m=int(0.01*SR); cr[i:i+m]+=rng.standard_normal(m)*np.exp(-np.arange(m)/SR*400)*rng.random()
cr*=np.exp(-np.arange(n)/SR*0.8); add(hpf(cr,1500)*0.5, MATE+0.1)
# outro: soft resolving chord (D major) bell
n=int(5.5*SR); tt=np.arange(n)/SR; bell=np.zeros(n)
for f in (293.66,369.99,440.0,587.33):
    bell+=np.sin(2*np.pi*f*tt)*np.exp(-tt*0.7)+0.3*np.sin(2*np.pi*f*2.01*tt)*np.exp(-tt*1.5)
add(bell*0.05, O)
add(np.sin(2*np.pi*73.42*tt)*np.exp(-tt*0.5)*0.12, O)

# reverb (stereo convolution with noise IR)

ir_n=int(2.2*SR); irt=np.arange(ir_n)/SR
irL=rng.standard_normal(ir_n)*np.exp(-irt*2.6); irR=rng.standard_normal(ir_n)*np.exp(-irt*2.6)
irL=lpf(irL,6000); irR=lpf(irR,6000); irL/=np.sqrt((irL**2).sum()); irR/=np.sqrt((irR**2).sum())
wL=fftconvolve(L,irL)[:N]; wR=fftconvolve(R,irR)[:N]
L=L+wL*0.35; R=R+wR*0.35
# music bed
if len(sys.argv) > 3:
    import subprocess
    mp=sys.argv[3]; drop=float(sys.argv[4]) if len(sys.argv)>4 else 30.0
    raw=subprocess.run(['ffmpeg','-v','error','-i',mp,'-ac','2','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout
    mu=np.frombuffer(raw,'<f4').reshape(-1,2).astype(np.float64)
    off=max(0.0, drop-ff); i0=int(off*SR); mu=mu[i0:i0+N]
    if len(mu)<N: mu=np.vstack([mu,np.zeros((N-len(mu),2))])
    # dynamic level: 50 % in calm parts, swells to 100 % on key moves, sacrifices and the mate
    tgt=np.full(N,0.5)
    def swell(a,b,lv):
        i,j=max(0,int(a*SR)),min(N,int(b*SR)); tgt[i:j]=np.maximum(tgt[i:j],lv)
    for p in SPEC['plies']:
        if p.get('brill'): swell(p['start']-0.6, p['start']+2.2, 1.0)
        elif p.get('key'): swell(p['start']-0.4, p['start']+1.4, 0.85)
    swell(M-0.8, T, 1.0)                                   # the mate and the outro stay big
    w=int(0.35*SR); ker=np.ones(w)/w                          # smooth ramps (~0.35 s)
    g=np.convolve(np.pad(tgt,(w//2,w-w//2-1),mode='edge'),ker,mode='valid')
    k=int(0.3*SR); g[:k]*=np.linspace(0,1,k)
    # duck around the mate boom, fade at the end
    tm=int(M*SR); d=int(1.2*SR); g[tm:tm+d]*=np.linspace(0.35,1,d)
    ke=int(3.0*SR); g[-ke:]*=np.linspace(1,0,ke)
    sfx_peak=max(np.abs(L).max(),np.abs(R).max()); mpk=np.abs(mu).max()+1e-9
    L=L+mu[:,0]*g*sfx_peak/mpk*0.6; R=R+mu[:,1]*g*sfx_peak/mpk*0.6
# fade in/out, normalise, soft clip
fade=np.ones(N); fade[:int(0.5*SR)]=np.linspace(0,1,int(0.5*SR)); fade[-int(0.8*SR):]=np.linspace(1,0,int(0.8*SR))
st=np.stack([L*fade,R*fade],1); st/=np.abs(st).max(); st=np.tanh(st*2.5)/np.tanh(2.5)*0.9
with wave.open(OUT,'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st*32767).astype('<i2').tobytes())
print('ok')
