# 録音1本ずつの高さ(基音+倍音の自己相関ふう)と、立ち上がり・大きさ・左右を測って meta.json へ
import os,re,json,numpy as np
from concurrent.futures import ProcessPoolExecutor
SR=48000; D=os.environ.get('F32','f32')
ST={'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
from wavread import load
K=('gta','vln','vla','vcl','vsp','uke','vpz','glk','mar','ebs','JHPiano','kal','harp')
def one(f):
    m=re.match(r'([a-z]+)_([A-G])(s?)(\d)_(\d)_(\d+)\.wav',f) or re.match(r'(JHPiano)_Sus_Close_([A-G])(s?)(\d)_vl(\d)_rr(\d)',f)
    if not m or m[1] not in K: return None
    x=load(f'{D}/{f}'); y=x.mean(1); a=np.abs(x).max(1); pk=a[:SR].max(); on=int(np.argmax(a>pk*.05))
    nom=ST[m[2]]+bool(m[3])+12*(int(m[4])+1)
    s=y[on+int(.08*SR):on+int(.08*SR)+24000]
    if len(s)<8000: s=y[on:on+24000]
    S=np.abs(np.fft.rfft(s*np.hanning(len(s)),1<<19)); f0=lambda k:440*2**((k-69)/12)*(1<<19)/SR
    # 高さ: 1オクターブ単位の候補を、倍音(1..4)の和と、半分の高さの山の無さで選ぶ
    best=[]
    for o in(-12,0,12,24):
        c=f0(nom+o); q=[]
        for h in(1,2,3,4):
            A,B=int(c*h*2**(-60/1200)),int(c*h*2**(60/1200))+1
            if B>=len(S):q.append((0,0));continue
            k=A+int(S[A:B].argmax()); q.append((1200*np.log2(k/(c*h)),S[A:B].max()))
        best.append((o,q))
    e=lambda i:float(np.sqrt((x[on+int(i*SR):on+int((i+.1)*SR)]**2).mean())) if on+int((i+.1)*SR)<len(x) else 0
    n0=x[max(0,on-4800):max(1,on-480)]
    return f,dict(k=m[1],nom=nom,v=int(m[5]),r=int(m[6]),o=[(o,[round(c,1) for c,_ in q],[float(z) for _,z in q]) for o,q in best],on=on/SR,pk=float(pk),dur=(len(x)-on)/SR,rms=[round(20*np.log10(e(t)+1e-9),1) for t in(0,.1,.3,.6,1,2)],corr=float(np.corrcoef(x[on:on+SR//2,0],x[on:on+SR//2,-1])[0,1]) if x.shape[1]>1 else 1,ch=x.shape[1])
if __name__=='__main__':
    with ProcessPoolExecutor() as P: R=dict(r for r in P.map(one,sorted(os.listdir(D)),chunksize=16) if r)
    # 楽器ごとのオクターブ
    out={}
    for k in K:
        G={f:r for f,r in R.items() if r['k']==k}; vote={}
        for r in G.values():
            top=max(q[2][0] for q in r['o'])
            o=next(q[0] for q in r['o'] if q[2][0]>top*.15); vote[o]=vote.get(o,0)+1
        o=max(vote,key=vote.get); cs=[]
        for f,r in G.items():
            q=next(z for z in r['o'] if z[0]==o); w=q[2]; hs=(0,) if k in('glk','mar','kal') else range(4)
            t=max(w[h] for h in hs); v=[q[1][h] for h in hs if w[h]>t*.1]; c=float(np.median(v)); r['m']=r['nom']+o; r['ct']=round(c,1); cs.append(c); del r['o']; out[f]=r
        ms=sorted({r['m'] for r in G.values()})
        print(k,len(G),'本 oct',o,vote,'音',ms,'cent %.0f〜%.0f'%(min(cs),max(cs)),'|>30:',[(f,r['ct']) for f,r in G.items() if abs(r['ct'])>30][:6])
        for v in sorted({r['v'] for r in G.values()}):
            z=[r for r in G.values() if r['v']==v]; print('   v',v,'rms',np.median([r['rms'] for r in z],0).round(1),'dur %.1f'%np.median([r['dur'] for r in z]),'corr %.2f'%np.median([r['corr'] for r in z]),'ch',z[0]['ch'])
    json.dump(out,open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'meta.json'),'w'))
