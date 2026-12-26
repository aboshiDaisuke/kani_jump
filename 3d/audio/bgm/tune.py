# 録音の高さを測って tuning.json に書く。 python3 tune.py <f32フォルダ>
# 楽器ごとに、名前のオクターブのずれ (いちばん低い強い山から) を決め、そのあと 1 本ずつのずれ (セント) を測る。
# 木や金属の棒は倍音がきれいに並ばないので土台の音だけ、弦は倍音 1〜4 の真ん中の値を使う (live-bgm の tune.js と同じ考え)
import json, os, re, struct, sys
import numpy as np
SR = 48000
STEP = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
BARS = {'mar', 'glk'}
SKIP = {'apz_B2_1_1.wav', 'apz_B2_2_1.wav', 'apz_C2_2_2.wav', 'apz_E2_2_2.wav'}  # 録音の途中に、二度ぶつかったような折れがある物
def load(f):
    b = open(f, 'rb').read(); i = b.find(b'data'); ch = struct.unpack('<H', b[b.find(b'fmt ') + 10:][:2])[0]
    n = min(struct.unpack('<I', b[i + 4:i + 8])[0], len(b) - i - 8) // (4 * ch)
    return np.frombuffer(b[i + 8:], '<f4', count=n * ch).reshape(-1, ch).mean(1)
def spec(x, at, ln):
    s = x[at:at + ln]
    if len(s) < 6000: return None
    m = np.abs(np.fft.rfft(s * np.hanning(len(s)), 1 << 19)); return m
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
out = {}
D = sys.argv[1]
groups = {}
for f in sorted(os.listdir(D)):
    q = re.match(r'(mar|tranh|harp|glk|vpz|apz|vsu|asu|csu)_([A-G])(s?)(\d)_(\d)_(\d)\.wav$', f)
    if q and f not in SKIP: groups.setdefault(q[1], []).append((f, STEP[q[2]] + bool(q[3]) + 12 * (int(q[4]) + 1)))
for g, files in groups.items():
    data = []
    for f, m in files:
        x = load(f'{D}/{f}'); s0 = int(np.argmax(np.abs(x) > np.abs(x[:SR]).max() * .05))
        data.append((f, m, x, s0))
    votes = []
    for f, m, x, s0 in data:
        S = spec(x, s0 + int(.05 * SR), 24000)
        if S is None: continue
        e = []
        for o in (-12, 0, 12, 24):  # どのオクターブなら、土台の音がいちばん強いか
            c = hz(m + o) * (1 << 19) / SR; a, b = int(c * .96), int(c * 1.04) + 1
            e.append(S[a:b].max())
        top = max(e); votes.append((-12, 0, 12, 24)[next(i for i, v in enumerate(e) if v > top * .25)])
    o = max(set(votes), key=votes.count)
    print(g, 'オクターブのずれ', o, {v: votes.count(v) for v in set(votes)}, end=' ')
    cents = []
    for f, m, x, s0 in data:
        v = []
        for st in (.06, .2, .4):
            S = spec(x, s0 + int(st * SR), 24000)
            if S is None: continue
            q = []
            for h in (1,) if g in BARS else (1, 2, 3, 4):
                c = hz(m + o) * h * (1 << 19) / SR; a, b = int(c * 2 ** (-70 / 1200)), int(c * 2 ** (70 / 1200)) + 1
                k = a + int(S[a:b].argmax()); q.append((1200 * np.log2(k / c), S[k], k in (a, b - 1)))
            top = max(e for _, e, _ in q); v += [c for c, e, edge in q if e > top * .05 and not edge]
        c = round(float(np.median(v))) if v else None
        if c is None: print('測れない', f); continue
        spread = np.percentile(v, 75) - np.percentile(v, 25)
        out[f] = [m + o, c]; cents.append(c)
        if spread > 20: print('ばらつく', f, [round(z) for z in v], end=' ')
    print(len(files), '本 ずれ', min(cents), '〜', max(cents), 'セント')
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tuning.json'), 'w'), separators=(',', ':'))
