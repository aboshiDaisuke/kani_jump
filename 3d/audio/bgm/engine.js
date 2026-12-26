// スキル live-bgm の engine-school.js の写しを、つなぎ目のないくり返し用に直した物。録音だけで、合成音は使わない。
// 譜面側: const t=require('./engine.js')({bpm,bars,swing,dir}) → t.pno() などで並べ、最後に t.finish()
// 直した所: 長さは小節で決める / 終わりの余韻を頭へ回りこませてから音量をととのえる / 終わりのフェードなし / 小物の打楽器 perc() を追加 / 管楽器とチャイムを外した
// n は拍（0始まり、小数可）、m は MIDI 音番号（60=真ん中のド）、v・g は強さ、len は拍の長さ
const fs=require('fs'),path=require('path');
const LEAD=.5,TAIL=9; // 頭の音の立ち上がりと、終わりの余韻のための余分（秒）
module.exports=({bpm,bars,swing=.5,Q={},mix={},dir,seed:seed0=7}={})=>{
const DIR=dir,B=60/bpm,LOOP=bars*240/bpm,sec=LEAD+LOOP+TAIL,offset=-LEAD;
const SR=48000,N=Math.round(SR*sec),TAU=2*Math.PI;let seed=seed0;const rnd=()=>{seed=(seed*1664525+1013904223)>>>0;return seed/4294967296},nz=()=>rnd()+rnd()-1;
const mk=()=>[new Float32Array(N),new Float32Array(N)],bus={pno:mk(),bass:mk(),drum:mk(),brush:mk(),bell:mk(),perc:mk(),mal:mk(),plk:mk(),str:mk()},rev=mk();
const SW=swing,sw=n=>{const f=Math.floor(n+1e-6),x=n-f;return Math.abs(x-.5)<.01?f+SW:n},at=n=>(n*B-offset)*SR;
// ---- 録音の読み込み
const all=fs.readdirSync(DIR),cache={};
function load(f,sec=5){if(cache[f])return cache[f];const b=fs.readFileSync(f[0]=='/'?f:path.join(DIR,f));let p=12,ch=2;for(;;){const id=b.toString('latin1',p,p+4),n=b.readUInt32LE(p+4);if(id=='fmt ')ch=b.readUInt16LE(p+10);if(id=='data'){const len=Math.min(n>>2,(b.length-p-8)>>2,sec*SR*ch),x=new Float32Array(b.buffer.slice(b.byteOffset+p+8,b.byteOffset+p+8+len*4)),L=Math.floor(len/ch),o=[new Float32Array(L),new Float32Array(L)];let pk=0;for(let i=0;i<L;i++){o[0][i]=x[i*ch];o[1][i]=x[i*ch+(ch>1?1:0)];if(i<SR)pk=Math.max(pk,Math.abs(o[0][i]),Math.abs(o[1][i]))}let on=0;while(on<L&&Math.max(Math.abs(o[0][on]),Math.abs(o[1][on]))<pk*.05)on++;let r=0;for(let i=on;i<Math.min(L,on+9600);i++)r+=o[0][i]**2+o[1][i]**2;return cache[f]={x:o,n:L,on,pk,rms:Math.sqrt(r/19200)}}p+=8+n+(n&1)}}
// 1音鳴らす。t: 秒の位置(サンプル) / r: 速さ / g: 音量 / len: 鍵を離すまで / rel: 消える速さ
function play(b,s,t,{r=1,g=1,len=1e9,rel=.09,rv=0,lp=0,hp=0,pre=96,pan=0,start=0,fin=0}={}){const from=start||Math.max(0,s.on-pre),t0=Math.round(t-(start?0:(s.on-from)/r)),R=Math.exp(-1/(rel*SR)),gl=g*Math.min(1,1-pan),gr=g*Math.min(1,1+pan);let e=1,z0=0,z1=0;const H=[0,0,0,0],ah=hp?1-Math.exp(-TAU*hp/SR):0;const a=lp?1-Math.exp(-TAU*lp/SR):1,L=len*SR;
 for(let i=0;;i++){const p=from+i*r,k=Math.floor(p),f=p-k;if(k+2>=s.n)break;const o=t0+i;if(o>=N)break;if(i>L){e*=R;if(e<.0005)break}if(o<0)continue;const q=(x)=>{const y0=x[k?k-1:0],y1=x[k],y2=x[k+1],y3=x[k+2];return y1+.5*f*(y2-y0+f*(2*y0-5*y1+4*y2-y3+f*(3*(y1-y2)+y3-y0)))};
 let l=q(s.x[0]),h=q(s.x[1]);if(lp){z0+=(l-z0)*a;z1+=(h-z1)*a;l=z0;h=z1}if(hp){for(let q=0;q<2;q++){H[q]+=(l-H[q])*ah;l-=H[q];H[q+2]+=(h-H[q+2])*ah;h-=H[q+2]}}const v=e*Math.min(1,i/(fin?fin*SR:48))*Math.min(1,(s.n-k)/2400);l*=v*gl;h*=v*gr;b[0][o]+=l;b[1][o]+=h;if(rv){rev[0][o]+=l*rv;rev[1][o]+=h*rv}}}
// ---- ピアノ: 強さで録音を替え、弱い音は少しこもらせる
const PN=['C','Cs','D','Ds','E','F','Fs','G','Gs','A','As','B'];
function pno(n,m,len,v=.6,o={}){v=Math.max(.15,Math.min(1,v*(1+nz()*.07)));let k=m%2?m+(rnd()<.5?1:-1):m;k=Math.max(46,Math.min(88,k));const ly=v<.5?2:v<.76?3:4,s=load(`JHPiano_Sus_Close_${PN[k%12]}${Math.floor(k/12)-1}_vl${ly}_rr1.wav`),tgt=.19*10**(-(m-60)*.05/20);play(bus.pno,s,at(n)+nz()*260+(o.lag||0),{r:2**((m-k)/12),g:v**1.7*Math.min(1.7,tgt/s.rms),len:len*B,rel:o.rel||.07,rv:.2,lp:v<.8?2200+v*v*16000:0})}
// ---- ウッドベース
const BN=['c','db','d','eb','e','f','gb','g','ab','a','bb','b'],TUNE=JSON.parse(fs.readFileSync(path.join(__dirname,'basstune.json')));let rrB=0;
function ub(n,m,len=.93,v=.8){rrB=(rrB+1+(rnd()<.3?1:0))%4;const f=`sneakybass_${BN[m%12]}${Math.floor(m/12)}_pluck_rr${rrB+1}`,s=load(f+'.wav',4);play(bus.bass,s,at(n)+nz()*200-60,{r:2**(-TUNE[f]/1200),g:v*(1+nz()*.06)*.15/s.rms*.8,len:len*B,rel:.055,rv:.07,lp:3000,pre:700})}
// ---- ドラム: 近いマイクと部屋のマイクを混ぜる
const RR={};const rr=k=>RR[k]=((RR[k]||0)+1)%4;
function dr(k,n,g=1,{cnt=4,late=0,room=.8,len,rel,ref}={}){const i=rr(k)%cnt+1;const a=load(`mid_${k}_rr${i}.wav`,7),b=load(`room_${k}_rr${i}.wav`,7),t=at(n)+nz()*130+late,h=g*(1+nz()*.12);play(bus.drum,a,t,{g:h,len,rel,pre:300});play(bus.drum,b,t+110,{g:h*room,len,rel,pre:300})}
const ride=(n,v=1)=>v>.8?dr('flatride_ride_vl3',n,v*.8):dr('flatride_ride_vl2',n,v*1.25);
const pedal=(n,v=1)=>dr('hh_pedal_vl2',n,v*1.1);
const kick=(n,v=1)=>v>.8?dr('kick_snoff_vl3',n,v*.9):dr('kick_snoff_vl2',n,v*1.7);
const crash=(n,v=1)=>dr(v>.8?'crash_crash_vl2':'crash_sizzle_vl1',n,v*.8,{cnt:2});
function tap(n,v=.5){const l=Math.max(1,Math.min(12,Math.round(v*12)));const s=load(`snare_hit_vl${l}_rr${rr('tap')+1}_top.wav`,2);play(bus.brush,s,at(n)+nz()*160,{g:.055*(.35+v*1.1)/s.rms*v,rv:.3,pan:-.15})}
function stir(b0,b1,v=1){for(let n=b0,i=0;n<b1;n+=8,i++){const s=load(`stir_dl2_rr${i%4+1}.wav`,9);play(bus.brush,s,at(n),{g:.42*v,len:(Math.min(8,b1-n)*B),rel:.12,start:2400,fin:.12,rv:.15,pan:-.12})}}
const CP=[[[0,.9,.5],[1.5,.35,.42],[5.5,.3,.5]],[[1.5,.4,.5],[3.5,1.3,.48],[6.5,.35,.4]],[[1,.3,.42],[2.5,.35,.48],[5.5,1.4,.5]],[[.5,.3,.42],[3.5,.35,.52],[5,.3,.4],[7.5,.9,.5]]];let cpi=0;
function comp(b0,b1,P,g=1,o=0){for(let n=b0;n<b1;n+=8)for(const[x,l,v]of CP[cpi++%4]){const p=n+x;if(p>=b1)continue;const c=Q[ch(P,p-o+(x%1?.5:0))];c.forEach((m,j)=>pno(sw(p),m,l,v*g*(j==3?1.08:.92),{lag:j*30}))}}
const chord=(n,ms,len,v,o={})=>ms.forEach((m,j)=>pno(n,m,len,v*(j==ms.length-1?1.1:.95),{lag:j*(o.roll||25),...o}));
const line=(b0,a,g=1)=>a.forEach(([x,m,l,v=.7])=>pno(sw(b0+x),m,l*1.02,v*g));
// 和音ごと動く厚いメロディー
const block=(b0,a,P,o,g=1)=>a.forEach(([x,m,l,v=.7])=>{const c=Q[ch(P,b0+x-o+(x%1?.5:0))].map(k=>k%12),u=[];for(let k=m-3;k>m-12&&u.length<3;k--)if(c.includes(k%12))u.push(k);[m-12,...u.reverse()].forEach(k=>pno(sw(b0+x),k,l,v*g*.72));pno(sw(b0+x),m,l,v*g)});
const walk=(b0,b1,W,g=1)=>{for(let n=b0;n<b1;n++){const m=W[(n-b0)%W.length];ub(n,m,.93,g*(n%2?.86:.8));if((n*5)%13==4)ub(sw(n+.5),m,.22,g*.4)}};
function drums(b0,b1,{r=0,b=0,p=1,f=.6,s=.5}={}){if(b)stir(b0,b1,b);for(let n=b0;n<b1;n++){if(r){ride(n,r*(n%2?.95:.72));if(n%2)ride(sw(n+.5),r*.55);else if((n*3)%14==6)ride(sw(n+.5),r*.42)}if(p&&n%2)pedal(n,p*(.85+.15*rnd()));if(f)kick(n,f*(n%4?.42:.62));if(b)tap(n,(n%2?.5:.26)*Math.min(1,b));if(s&&(n*7)%16==5)tap(sw(n+.5),s*.55);if(s&&n%8==6)tap(sw(n+.5),s*.45)}}
// ---- まっすぐなリズム用: ハイハット・縁を打つスネア・スネア（近いマイクと部屋のマイクを混ぜる）
const HAT=DIR,HF=fs.readdirSync(HAT),lh={};
function two(k,n,g,o={}){const c=HF.filter(f=>f.startsWith('mid_'+k)&&f.endsWith('.wav')),w=c.filter(f=>f!=lh[k]),f=(w.length?w:c)[Math.floor(rnd()*(w.length||c.length))];lh[k]=f;const a=load(HAT+'/'+f,3),t=at(n)+nz()*90,h=.55*g*(1+nz()*.1)*(o.n?.02/a.rms:1);play(bus.drum,a,t,{g:h,pre:200,...o});play(bus.drum,load(HAT+'/'+f.replace('mid_','room_'),3),t+110,{g:h*(o.room??.7),pre:200,...o})}
const hat=(n,v=.5)=>two(`hh_closed_vl${v>.75?4:v>.5?3:v>.28?2:1}_`,n,v*1.55,{n:1,room:.6});
const ohat=(n,v=.5,len=.4)=>two('hh_open_vl2_',n,v*2,{n:1,len:len*B,rel:.04});
const rim=(n,v=.6)=>two(`snare_crossstick_vl${8+Math.floor(rnd()*4)}.`,n,v*2.4,{n:1});
const snr=(n,v=.6)=>two(`snare_center_vl${Math.max(2,Math.min(12,Math.round(v*12)))}`,n,v*3,{n:1});
const fill=(n,v=1)=>[[0,.4],[.333,.34],[.667,.5],[1,.62],[1.333,.5],[1.667,.72]].forEach(([x,g])=>tap(n+x,g*v));
// ---- 小物の打楽器（VCSL、CC0）。シェイカーだけは、立ち上がりがおそいので、いちばん大きくなる所を拍に合わせる
const PF={shD:/Shaker(High|Low)Faster_Down/,shU:/Shaker(High|Low)Faster_Up/,tbH:/Tamb1_Hit_v1|Tamb2_Hit_v1/,tbS:/Tamb1_Shake|Tamb2_Shake/,bel:/Sleighbells_Hit|sleighbell2_hit_2/,tri:/Triangle1_Hit_v1/,trM:/Triangle1_HitM_v1/,cgO:/Conga_HitN_v[12]/,cgM:/Conga_HitFM_v1/,cgL:/Tumba_HitN_v[12]/,wod:/wood_click_(pp|mp)/,tkH:/tk_TomH/,tkL:/tk_TomL/,don:/tk_BDrumNew/},PP={shD:.3,shU:.3,tbH:-.3,tbS:-.3,bel:.25,tri:-.35,trM:-.35,cgO:.18,cgM:.18,cgL:-.18,wod:.35,tkH:.22,tkL:-.22,don:0},lp_={};
function perc(k,n,v=.5,o={}){const c=all.filter(f=>PF[k].test(f)&&f.endsWith('.wav')),w=c.filter(f=>f!=lp_[k]),f=(w.length?w:c)[Math.floor(rnd()*(w.length||c.length))];if(!f)throw Error('録音がない '+k);lp_[k]=f;const s=load(f,6);if(s.late===undefined){let p=0,q=0;for(let i=s.on;i<Math.min(s.n,s.on+7200);i++){const a=Math.max(Math.abs(s.x[0][i]),Math.abs(s.x[1][i]));if(a>p){p=a;q=i-s.on}}s.late=q}play(bus.perc,s,at(n)+nz()*120-(k[0]==='s'?Math.min(s.late,2400)*.8:0),{g:v*(1+nz()*.1)*.03/s.rms,pan:PP[k],rv:.12,pre:200,lp:k[0]==='c'?2600:k[0]==='s'?2800:0,...o,...(o.len?{len:o.len*B}:{})})}
// ---- 音の高さのある、世界ごとの楽器。録音に混じる部屋の低いゆれは、土台の音の 0.4 倍より下を切って消す。（VCSL・VSCO 2 CE、CC0）。高さのずれは tuning.json（tune.py で測った値）で直す
// mar マリンバ / glk グロッケン / vpz・apz バイオリンとビオラのつまびき / tranh ダン・チャイン（箏に近い撥弦） / harp ハープ / vsu・asu・csu 弦の伸ばし
const TN=JSON.parse(fs.readFileSync(path.join(__dirname,'tuning.json'))),KIT={mar:['mal',-.22,.2,.12],glk:['mal',.25,.35,.5],vpz:['plk',-.28,.22,.1],apz:['plk',.2,.2,.1],tranh:['plk',.24,.2,.12],harp:['plk',-.24,.3,.35],vsu:['str',-.3,.4,.3],asu:['str',.22,.4,.3],csu:['str',.05,.35,.3]},SET={},lt={};
for(const f in TN){const k=f.split('_')[0],[,,v,r]=f.replace('.wav','').split('_');(SET[k]??=[]).push({f,m:TN[f][0],ct:TN[f][1],v:+v,r})}
function tone(k,n,m,len,v=.5,o={}){const[b,pan,rv,rel]=KIT[k],long=b==='str',A=SET[k],c0=r=>Math.abs(r.m-m),d=Math.min(...A.map(c0));if(d>5)throw Error(`${k} の録音がない高さ ${m}`);let c=A.filter(r=>c0(r)===d);const top=Math.max(...c.map(r=>r.v)),want=v>.72?3:v>.45?2:1;c=c.filter(r=>r.v===Math.min(top,want)).length?c.filter(r=>r.v===Math.min(top,want)):c;const w=c.filter(r=>r.f!==lt[k]),r=(w.length?w:c)[Math.floor(rnd()*(w.length||c.length))];lt[k]=r.f;const s=load(r.f,8);
 if(!s.body){let e=0;const i0=s.on+(long?14400:0),i1=Math.min(s.n,i0+(long?24000:9600));for(let i=i0;i<i1;i++)e+=s.x[0][i]**2+s.x[1][i]**2;s.body=Math.sqrt(e/2/Math.max(1,i1-i0));let p=0,q=s.on;for(let i=s.on;i<Math.min(s.n,s.on+9600);i++)p=Math.max(p,Math.abs(s.x[0][i]),Math.abs(s.x[1][i]));while(Math.max(Math.abs(s.x[0][q]),Math.abs(s.x[1][q]))<p*.5)q++;s.wait=long?0:Math.max(0,q-s.on-240)} // wait: 指の当たる音から、音がしっかり出るまでの遅れ。その分だけ早く弾く
 play(bus[b],s,at(n)+nz()*(long?500:170)+(o.lag||0)-(long?2400:s.wait/2**((m-r.m)/12)),{r:2**((m-r.m-r.ct/100)/12),g:.06*v**1.3*(1+nz()*.06)/s.body,len:len*B,rel,rv,pan,pre:300,hp:long?0:440*2**((m-69)/12)*.4,lp:long?3200:k==='tranh'?5200:k==='glk'?6500:4800,...(long?{start:s.on+1,fin:.16}:{fin:.003}),...o})}
// ---- ビブラフォン（VCSL、CC0）。弱い・強いの2種類の録音から、いちばん近い高さを選ぶ
const VD=DIR,VS=fs.readdirSync(VD).filter(f=>/^Vibes_soft.*wav$/.test(f)&&!f.includes('F2_v1')).map(f=>{const q=f.match(/_([A-G])(\d)_v(\d)/);return{f,m:{C:0,D:2,E:4,F:5,G:7,A:9,B:11}[q[1]]+12*(+q[2]+2),v:+q[3]}});
const vib=(n,m,len,v=.5,o)=>{const d=Math.min(...VS.map(x=>Math.abs(x.m-m))),c=VS.filter(x=>Math.abs(x.m-m)==d),r=c.find(x=>x.v==(v>.5?2:1))||c[0],s=load(VD+'/'+r.f,7);play(bus.bell,s,at(n)+nz()*200,{r:2**((m-r.m)/12),g:v*(1+nz()*.07)*.06/s.rms,len:len*B,rel:.3,rv:.4,pan:.2,pre:300,fin:.004,lp:5200,...(o||{})})};
const ch=(P,x)=>{const w=P.length*2;return P[Math.floor((((x%w)+w)%w)/2)]};
const finish=()=>{
// ==== まとめ（部屋の響き → 釣り合い → 音量）
class SVF{constructor(){this.a=0;this.b=0}run(x,f,q){const g=Math.tan(Math.PI*f/SR),k=1/q,a1=1/(1+g*(g+k)),v3=x-this.b,v1=a1*this.a+g*a1*v3,v2=this.b+g*v1;this.a=2*v1-this.a;this.b=2*v2-this.b;this.hp=x-k*v1-v2;return v2}}
const wet=mk();{const T=[1123,1361,1583,1847,2087,2371,2659,2903],B=T.map(t=>new Float32Array(t)),p=T.map(()=>0),l=T.map(()=>0),h=[new SVF,new SVF],pre=720;for(let i=0;i<N;i++){const io=[0,1].map(c=>{if(i<pre)return 0;h[c].run(rev[c][i-pre],240,.7);return h[c].hp}),o=T.map((t,k)=>{l[k]+=(B[k][p[k]]-l[k])*.38;return l[k]*10**(-3*t/SR/.95)}),s=o.reduce((x,y)=>x+y,0)/4;o.forEach((v,k)=>{B[k][p[k]]=io[k%2]+v-s;p[k]=(p[k]+1)%T[k]});wet[0][i]=(o[0]+o[2]-o[4]+o[6])*.5;wet[1][i]=(o[1]+o[3]-o[5]+o[7])*.5}}
const G={pno:1.12,bass:.74,drum:4.2,brush:3.6,bell:1.6,perc:2,mal:1,plk:1,str:1,...mix,...JSON.parse(process.env.MIX||'{}')},out=mk(),solo=process.env.SOLO;
for(const c of[0,1]){const hp=new SVF;for(let i=0;i<N;i++){let v=solo?0:wet[c][i]*.5;for(const k in G)if(!solo||k==solo)v+=bus[k][c][i]*G[k];hp.run(v,32,.7);out[c][i]=hp.hp}}
// 余韻を頭へ回りこませる
const M=Math.round(LOOP*SR),lead=Math.round(LEAD*SR),lp=mk().map(()=>new Float32Array(M)),level={};
for(const c of[0,1])for(let i=0;i<N;i++)lp[c][((i-lead)%M+M)%M]+=out[c][i];
for(const k in bus){let s=0;for(let i=0;i<N;i++)s+=((bus[k][0][i]+bus[k][1][i])/2*G[k])**2;level[k]=+(10*Math.log10(s/M+1e-12)).toFixed(1)}
return{x:lp,level,SR,LOOP}};
return{vib,perc,tone,hat,ohat,rim,snr,pno,ub,dr,ride,pedal,kick,crash,tap,stir,comp,chord,line,block,walk,drums,fill,sw,finish}};
