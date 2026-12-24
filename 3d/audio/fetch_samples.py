"""曲と効果音に使う録音 (CC0) だけを GitHub から取ってくる。  python3 fetch_samples.py <保存先>"""
import json, os, re, subprocess, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = sys.argv[1]
T = {r: json.load(urllib.request.urlopen(f'https://api.github.com/repos/sgossner/{r}/git/trees/master?recursive=1'))['tree'] for r in ('VCSL', 'VSCO-2-CE')}
I='Idiophones/Struck Idiophones/'; M='Membranophones/Struck Membranophones/'; A='Aerophones/Edge-blown Aerophones/'
W=[('VCSL',p) for p in [
 'Chordophones/Composite Chordophones/Strumstick/Finger/','Chordophones/Zithers/Dan Tranh/Normal/','Chordophones/Zithers/Dan Tranh/Vibrato/','Chordophones/Zithers/Dan Tranh/Gliss/',
 'Idiophones/Plucked Idiophones/Kalimba, Tanzania/',I+'Marimba/',I+'Glockenspiel/',I+'Hand Chimes/',I+'Xylophone/Medium Mallets/',I+'Sleigh Bells/',I+'Shaker, Small/',I+'Shaker, Large/',
 I+'Claves/',I+'Claps/',I+'Cajon/',I+'Woodblock/',I+'Hi-Hat Cymbal/',I+'Agogo Bells/',I+'Hand Bells, Nepalese/',I+'Guiro/',I+'Flexatone/',I+'Bell Tree/Stroke/',I+'Mark Trees/Legacy/',I+'Finger Cymbals/',I+'Slapstick/',I+'Cowbells/',I+'Tambourine 1/',
 I+'Triangles/Legacy/2/',I+'Suspended Cymbal 1/susCymb1_hit',I+'Suspended Cymbal 1/susCymb1_cresc',I+'Suspended Cymbal 1/susCymb1_scrape',I+'Ratchet/',I+'Vibraslap/',M+'Bongos/',M+'Conga/',M+'Frame Drum/',M+'Snare Drum, Modern 1/',M+'Bass Drum 1/',M+'Tom 1/Stick/',M+'Tom 2/Stick/',
 M+'Timpani 1/Hit/',A+'Ball Whistle/',A+'Baroque Soprano Recorder/',A+'Baroque Alto Recorder/SusVib/',A+'Baroque Alto Recorder/Staccato/',A+'Ocarina, Small/Staccato/',A+'Ocarina, Typical/Sustains/SusVib/']]
W+=[('VSCO-2-CE',p) for p in ['Strings/Solo Contrabass/Pizz/','Strings/Violin Section/Pizz/','Strings/Violin Section/susVib/','Strings/Viola Section/pizz/','Strings/Viola Section/susvib/','Strings/Cello Section/susvib/','Strings/Cello Section/pizzT/','Strings/Harp/',
 'Woodwinds/Flute/susvib/','Woodwinds/Flute/stac/','Woodwinds/Clarinet/susLong/','Woodwinds/Clarinet/stac/','Woodwinds/Piccolo/','Brass/Trumpet/susvib/','Brass/Trumpet/stac/','Brass/OldTrombone/Fall/','Brass/Tenor Trombone/stac/','VSCO 1 Percussion/drums/other/ethnic/giant/','Miscellania Raw/Misc 1/bubbles']]
jobs=[]
for repo,p in W:
    n=0
    for t in T[repo]:
        if t['path'].startswith(p) and t['path'].lower().endswith('.wav') and '/Releases/' not in t['path']:
            jobs.append((repo,t['path'],t['size'])); n+=1
    if not n: print('NONE',p)
for t in T['VCSL']:
    m=re.search(r'Upright Piano, Knight/Sustains/Player_vl(\d)_rr1_([A-G]#?)(-?\d)\.wav$',t['path'])
    if m and 0<=int(m[3])<=5: jobs.append(('VCSL',t['path'],t['size']))
print(len(jobs),sum(j[2] for j in jobs)/1e6,'MB')
def get(j):
    r,p,s=j; o=os.path.join(ROOT,r,p); os.makedirs(os.path.dirname(o),exist_ok=True)
    if os.path.exists(o) and os.path.getsize(o)==s: return True
    u=f'https://raw.githubusercontent.com/sgossner/{r}/master/'+urllib.parse.quote(p)
    subprocess.run(['curl','-sSfL','--retry','4','-m','180','-o',o,u])
    return os.path.exists(o) and os.path.getsize(o)==s
with ThreadPoolExecutor(12) as ex: ok=list(ex.map(get,jobs))
print('ok',sum(ok),'ng',[j[1] for j,k in zip(jobs,ok) if not k][:10])
