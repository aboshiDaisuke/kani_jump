// 録音を並べて演奏する部分。録音だけで、合成音は使わない (スキル live-bgm の engine.js から、鳴らし方と響きを写して、ポップの編成に直した物)。
// const t=require('./engine.js')({bpm,bars,mix,dir,seed}) → t.pno() などで並べ、最後に t.finish()
// 長さは小節で決める / 終わりの余韻を頭へ回りこませる / はねない
// n は拍（0始まり、小数可）、m は MIDI 音番号（60=真ん中のド）、v は強さ、len は拍の長さ
const fs=require('fs'),path=require('path');
const LEAD=.5,TAIL=9; // 頭の音の立ち上がりと、終わりの余韻のための余分（秒）
module.exports=({bpm,bars,mix={},dir,seed:seed0=7}={})=>{
const DIR=dir,B=60/bpm,LOOP=bars*240/bpm,sec=LEAD+LOOP+TAIL,offset=-LEAD;
const SR=48000,N=Math.round(SR*sec),TAU=2*Math.PI;let seed=seed0;const rnd=()=>{seed=(seed*1664525+1013904223)>>>0;return seed/4294967296},nz=()=>rnd()+rnd()-1;
const mk=()=>[new Float32Array(N),new Float32Array(N)],bus={pno:mk(),bass:mk(),kick:mk(),snr:mk(),hat:mk(),tom:mk(),perc:mk(),mal:mk(),plk:mk()},rev=mk();
const at=n=>(n*B-offset)*SR;
// ---- 録音の読み込み
const all=fs.readdirSync(DIR).filter(f=>f.endsWith('.wav')),cache={};
function load(f,sec=5){if(cache[f])return cache[f];const b=fs.readFileSync(f[0]=='/'?f:path.join(DIR,f));let p=12,ch=2;for(;;){const id=b.toString('latin1',p,p+4),n=b.readUInt32LE(p+4);if(id=='fmt ')ch=b.readUInt16LE(p+10);if(id=='data'){const len=Math.min(n>>2,(b.length-p-8)>>2,sec*SR*ch),x=new Float32Array(b.buffer.slice(b.byteOffset+p+8,b.byteOffset+p+8+len*4)),L=Math.floor(len/ch),o=[new Float32Array(L),new Float32Array(L)];let pk=0;for(let i=0;i<L;i++){o[0][i]=x[i*ch];o[1][i]=x[i*ch+(ch>1?1:0)];if(i<SR)pk=Math.max(pk,Math.abs(o[0][i]),Math.abs(o[1][i]))}let on=0;while(on<L&&Math.max(Math.abs(o[0][on]),Math.abs(o[1][on]))<pk*.05)on++;let r=0;for(let i=on;i<Math.min(L,on+9600);i++)r+=o[0][i]**2+o[1][i]**2;return cache[f]={x:o,n:L,on,pk,rms:Math.sqrt(r/19200)}}p+=8+n+(n&1)}}
// 1音鳴らす。t: 秒の位置(サンプル) / r: 速さ / g: 音量 / len: 鍵を離すまで / rel: 消える速さ
function play(b,s,t,{r=1,g=1,len=1e9,rel=.09,rv=0,lp=0,hp=0,pre=96,pan=0,start=0,fin=0}={}){const from=start||Math.max(0,s.on-pre),t0=Math.round(t-(start?0:(s.on-from)/r)),R=Math.exp(-1/(rel*SR)),gl=g*Math.min(1,1-pan),gr=g*Math.min(1,1+pan);let e=1,z0=0,z1=0;const H=[0,0,0,0],ah=hp?1-Math.exp(-TAU*hp/SR):0;const a=lp?1-Math.exp(-TAU*lp/SR):1,L=len*SR;
 for(let i=0;;i++){const p=from+i*r,k=Math.floor(p),f=p-k;if(k+2>=s.n)break;const o=t0+i;if(o>=N)break;if(i>L){e*=R;if(e<.0005)break}if(o<0)continue;const q=(x)=>{const y0=x[k?k-1:0],y1=x[k],y2=x[k+1],y3=x[k+2];return y1+.5*f*(y2-y0+f*(2*y0-5*y1+4*y2-y3+f*(3*(y1-y2)+y3-y0)))};
 let l=q(s.x[0]),h=q(s.x[1]);if(lp){z0+=(l-z0)*a;z1+=(h-z1)*a;l=z0;h=z1}if(hp){for(let q=0;q<2;q++){H[q]+=(l-H[q])*ah;l-=H[q];H[q+2]+=(h-H[q+2])*ah;h-=H[q+2]}}const v=e*Math.min(1,i/(fin?fin*SR:48))*Math.min(1,(s.n-k)/2400);l*=v*gl;h*=v*gr;b[0][o]+=l;b[1][o]+=h;if(rv){rev[0][o]+=l*rv;rev[1][o]+=h*rv}}}
// ---- ピアノ: 強さで録音を替える。ポップなので、前の版より明るい音のまま鳴らす
const PN=['C','Cs','D','Ds','E','F','Fs','G','Gs','A','As','B'];
function pno(n,m,len,v=.6,o={}){v=Math.max(.15,Math.min(1,v*(1+nz()*.05)));let k=m%2?m+(rnd()<.5?1:-1):m;k=Math.max(46,Math.min(88,k));const ly=v<.36?2:v<.66?3:4,s=load(`JHPiano_Sus_Close_${PN[k%12]}${Math.floor(k/12)-1}_vl${ly}_rr1.wav`),tgt=.19*10**(-(m-60)*.04/20);play(bus.pno,s,at(n)+nz()*150+(o.lag||0),{r:2**((m-k)/12),g:v**1.5*Math.min(1.7,tgt/s.rms),len:len*B,rel:o.rel||.05,rv:.12,lp:v<.6?7000+v*v*20000:0,pan:o.pan||0})}
// ---- 音の高さのある楽器。高さのずれは tuning.json（tune.py で測った値）で直す。録音に混じる部屋の低いゆれは、土台の音の 0.4 倍より下を切って消す
// ebs エレキベース（指弾き） / vpz バイオリンのつまびき / mar マリンバ / glk グロッケン / tranh ダン・チャイン（箏に近い撥弦） / harp ハープ
const TN=JSON.parse(fs.readFileSync(path.join(__dirname,'tuning.json'))),KIT={ebs:{b:'bass',pan:0,rv:.02,rel:.04,lp:3200},vpz:{b:'plk',pan:-.3,rv:.18,rel:.1,lp:6500},tranh:{b:'plk',pan:.28,rv:.16,rel:.12,lp:7000},harp:{b:'plk',pan:-.26,rv:.25,rel:.3,lp:7000},mar:{b:'mal',pan:.26,rv:.15,rel:.12,lp:7000},glk:{b:'mal',pan:.28,rv:.25,rel:.4,lp:8000}},SET={},lt={};
for(const f in TN){const[k,,v,r]=f.replace('.wav','').split('_');(SET[k]??=[]).push({f,m:TN[f][0],ct:TN[f][1],v:+v,r})}
function tone(k,n,m,len,v=.5){const q=KIT[k],A=SET[k],d=Math.min(...A.map(r=>Math.abs(r.m-m)));if(d>5)throw Error(`${k} の録音がない高さ ${m}`);
 let c=A.filter(r=>Math.abs(r.m-m)===d);const want=v>.72?3:v>.42?2:1,near=Math.min(...c.map(r=>Math.abs(r.v-want)));c=c.filter(r=>Math.abs(r.v-want)===near);
 const w=c.filter(r=>r.f!==lt[k]),r=(w.length?w:c)[Math.floor(rnd()*(w.length||c.length))];lt[k]=r.f;const s=load(r.f,5);
 if(!s.body){let e=0,p=0,i=s.on;const i1=Math.min(s.n,s.on+9600);for(let j=s.on;j<i1;j++){e+=s.x[0][j]**2+s.x[1][j]**2;p=Math.max(p,Math.abs(s.x[0][j]),Math.abs(s.x[1][j]))}s.body=Math.sqrt(e/2/Math.max(1,i1-s.on));while(Math.max(Math.abs(s.x[0][i]),Math.abs(s.x[1][i]))<p*.5)i++;s.wait=Math.max(0,i-s.on-240)} // wait: 指の当たる音から、音がしっかり出るまで。その分だけ早く弾く
 play(bus[q.b],s,at(n)+nz()*(k==='ebs'?60:120)-s.wait/2**((m-r.m)/12),{r:2**((m-r.m-r.ct/100)/12),g:.06*v**1.3*(1+nz()*.05)/s.body,len:len*B,rel:q.rel,rv:q.rv,pan:q.pan,pre:300,hp:440*2**((m-69)/12)*.4,lp:q.lp,fin:.003})}
// ---- ドラム: スティックで叩いた録音。近いマイク(mid)と上のマイク(oh)を混ぜる。強さは録音の段階で選び、同じ録音は続けない
const DK={kick:[/^mid_kick_snon_vl(\d+)_/,3,4,'kick',.05],snr:[/^mid_snare_center_vl(\d+)\./,10,30,'snr',.05],hat:[/^mid_hh_closed_vl(\d+)_/,2,4,'hat',.02],ohat:[/^mid_hh_open_vl(\d+)_/,2,4,'hat',.02],crash:[/^mid_crash_crash_vl(\d+)_/,2,3,'hat',.02],tomH:[/^mid_htom_center_vl(\d+)\./,7,11,'tom',.05],tomL:[/^mid_ltom_center_vl(\d+)\./,7,11,'tom',.05]},DF={},ld={};
for(const k in DK)DF[k]=all.map(f=>({f,q:f.match(DK[k][0])})).filter(x=>x.q).map(x=>({f:x.f,v:+x.q[1]}));
function hit(k,n,v=.7,{len,oh=.7}={}){const[,lo,hi,b,tgt]=DK[k],want=lo+(hi-lo)*Math.min(1,v),span=hi-lo>3?2:.51,A=DF[k].filter(x=>Math.abs(x.v-want)<=span&&x.f!==ld[k]),r=A[Math.floor(rnd()*A.length)];ld[k]=r.f;const a=load(r.f,5),h=load(r.f.replace('mid_','oh_'),5),t=at(n)+nz()*70,g=v*(1+nz()*.06)*tgt/a.rms,o={pre:200,...(len?{len:len*B,rel:.03}:{}),rv:k==='snr'?.12:k==='kick'?0:.04,lp:b==='hat'?7500:k==='kick'?0:b==='tom'?5000:14000,fin:b==='hat'?.004:0};play(bus[b],a,t,{g,...o});play(bus[b],h,t+60,{g:g*(b==='hat'?.2:b==='tom'?.3:oh),...o})
 if(k==='snr'&&v>.55){const c=RIM.filter(f=>f!==ld.rim),q=ld.rim=c[Math.floor(rnd()*c.length)],w=load(q,5);play(bus.snr,w,t,{g:v*.045/w.rms,...o})}} // 2・4 拍は、ふちごと叩いた録音を重ねて、ぱんと抜ける音にする
const RIM=all.filter(f=>/^oh_snare_rimshot_vl[4568]\./.test(f));
// ---- 小物の打楽器。シェイカーは、いちばん大きくなる所を拍に合わせる
const PF={shD:/LShaker_Shake1D/,shU:/LShaker_Shake1U_rr[1367]/,tb:/pc_Tamb1_Hit/,bel:/Sleighbells_Hit|sleighbell2_hit_2/,bgH:/pc_BongoH_Hit1_v2/,bgL:/pc_BongoL_Hit1_v2/,don:/tk_BDrumNew/,tkH:/tk_TomH/,tkL:/tk_TomL/,tri:/Triangle1_Hit_v1/},PP={shD:.3,shU:.3,tb:-.3,bel:.3,bgH:.25,bgL:.1,don:0,tkH:.25,tkL:-.25,tri:-.35},lp_={};
function perc(k,n,v=.5,o={}){const c=all.filter(f=>PF[k].test(f)),w=c.filter(f=>f!=lp_[k]),f=(w.length?w:c)[Math.floor(rnd()*(w.length||c.length))];if(!f)throw Error('録音がない '+k);lp_[k]=f;const s=load(f,5);if(s.late===undefined){let p=0,q=0;for(let i=s.on;i<Math.min(s.n,s.on+7200);i++){const a=Math.max(Math.abs(s.x[0][i]),Math.abs(s.x[1][i]));if(a>p){p=a;q=i-s.on}}s.late=q}play(bus.perc,s,at(n)+nz()*90-(k[0]==='s'?Math.min(s.late,2400)*.8:0),{g:v*(1+nz()*.08)*.03/s.rms,pan:PP[k],rv:.08,pre:200,lp:k[0]==='s'?5000:k==='tb'||k==='bel'?7000:0,fin:k[0]==='s'||k==='tb'?.004:0,...o,...(o.len?{len:o.len*B}:{})})}
const finish=()=>{
// ==== まとめ（部屋の響き → 釣り合い → 音量）
class SVF{constructor(){this.a=0;this.b=0}run(x,f,q){const g=Math.tan(Math.PI*f/SR),k=1/q,a1=1/(1+g*(g+k)),v3=x-this.b,v1=a1*this.a+g*a1*v3,v2=this.b+g*v1;this.a=2*v1-this.a;this.b=2*v2-this.b;this.hp=x-k*v1-v2;return v2}}
const wet=mk();{const T=[1123,1361,1583,1847,2087,2371,2659,2903],B=T.map(t=>new Float32Array(t)),p=T.map(()=>0),l=T.map(()=>0),h=[new SVF,new SVF],pre=720;for(let i=0;i<N;i++){const io=[0,1].map(c=>{if(i<pre)return 0;h[c].run(rev[c][i-pre],240,.7);return h[c].hp}),o=T.map((t,k)=>{l[k]+=(B[k][p[k]]-l[k])*.38;return l[k]*10**(-3*t/SR/.95)}),s=o.reduce((x,y)=>x+y,0)/4;o.forEach((v,k)=>{B[k][p[k]]=io[k%2]+v-s;p[k]=(p[k]+1)%T[k]});wet[0][i]=(o[0]+o[2]-o[4]+o[6])*.5;wet[1][i]=(o[1]+o[3]-o[5]+o[7])*.5}}
// 楽器ごとに高い所を持ち上げて、明るくする [何Hzから上を, 何倍に]
const EQ={pno:[2200,2.3],snr:[2500,2.8],hat:[4000,1.6],plk:[2200,1.8],mal:[2200,1.7],kick:[2500,1.6],perc:[4000,1.2]};
for(const k in EQ){const a=1-Math.exp(-TAU*EQ[k][0]/SR),g=EQ[k][1]-1;for(const c of[0,1]){const x=bus[k][c];let z=0;for(let i=0;i<N;i++){z+=(x[i]-z)*a;x[i]+=(x[i]-z)*g}}}
const G={pno:.92,bass:1.45,kick:2.6,snr:2.35,hat:3.6,tom:2.8,perc:1.6,mal:1.55,plk:1.8,...mix,...JSON.parse(process.env.MIX||'{}')},out=mk(),solo=process.env.SOLO;
for(const c of[0,1]){const hp=new SVF;for(let i=0;i<N;i++){let v=solo?0:wet[c][i]*.5;for(const k in G)if(!solo||k==solo)v+=bus[k][c][i]*G[k];hp.run(v,32,.7);out[c][i]=hp.hp}}
// 余韻を頭へ回りこませる
const M=Math.round(LOOP*SR),lead=Math.round(LEAD*SR),lp=mk().map(()=>new Float32Array(M)),level={};
for(const c of[0,1])for(let i=0;i<N;i++)lp[c][((i-lead)%M+M)%M]+=out[c][i];
for(const k in bus){let s=0;for(let i=0;i<N;i++)s+=((bus[k][0][i]+bus[k][1][i])/2*G[k])**2;level[k]=+(10*Math.log10(s/M+1e-12)).toFixed(1)}
return{x:lp,level,SR,LOOP}};
return{pno,tone,hit,perc,finish}};
