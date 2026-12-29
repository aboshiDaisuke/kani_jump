// ミッションの一覧。stat はゲーム側が数えている記録の名前 (sim.js の newStats)。
// once: true は 1 回のプレイの中で達成するもの、false は何回かのプレイの合計。
// やさしい順に並べてあり、できたものから次へ入れかわる。

export const MISSIONS = [
  { id: 'jump20', text: 'ジャンプを 20回 する', stat: 'jumps', goal: 20, once: false, reward: 50 },
  { id: 'shell50', text: '1回で 貝がらを 50まい あつめる', stat: 'shells', goal: 50, once: true, reward: 50 },
  { id: 'stomp5', text: 'ちびキャラを 5回 ふむ', stat: 'stomps', goal: 5, once: false, reward: 60 },
  { id: 'dist400', text: '1回で 400m はしる', stat: 'dist', goal: 400, once: true, reward: 70 },
  { id: 'slide15', text: 'スライディングを 15回 する', stat: 'slides', goal: 15, once: false, reward: 60 },
  { id: 'near3', text: '1回で ギリギリを 3回 きめる', stat: 'nearMiss', goal: 3, once: true, reward: 80 },
  { id: 'town', text: 'にぎやかタウンに つく', stat: 'town', goal: 1, once: true, reward: 80 },
  { id: 'magnet3', text: 'じしゃくを 3回 とる', stat: 'magnet', goal: 3, once: false, reward: 80 },
  { id: 'line5', text: '貝がらの みちを 5回 ぜんぶ とる', stat: 'lines', goal: 5, once: false, reward: 90 },
  { id: 'combo3', text: 'コンボで スコア 3倍に する', stat: 'bestMultiplier', goal: 3, once: true, reward: 100 },
  { id: 'smash8', text: 'にじスターで 8こ はじきとばす', stat: 'smashes', goal: 8, once: false, reward: 100 },
  { id: 'chain3', text: 'つづけて 3回 ふむ', stat: 'bestChain', goal: 3, once: true, reward: 120 },
  { id: 'kyoto', text: 'もみじの きょうとに つく', stat: 'kyoto', goal: 1, once: true, reward: 110 },
  { id: 'letters3', text: '1回で 文字を 3つ あつめる', stat: 'letters', goal: 3, once: true, reward: 100 },
  { id: 'dist900', text: '1回で 900m はしる', stat: 'dist', goal: 900, once: true, reward: 150 },
  { id: 'shell300', text: '貝がらを ぜんぶで 300まい あつめる', stat: 'shells', goal: 300, once: false, reward: 120 },
  { id: 'bubble3', text: 'あわバリアを 3回 とる', stat: 'bubble', goal: 3, once: false, reward: 100 },
  { id: 'score5000', text: '1回で 5000てん とる', stat: 'score', goal: 5000, once: true, reward: 150 },
  { id: 'festival', text: 'よるの おまつりに つく', stat: 'festival', goal: 1, once: true, reward: 160 },
  { id: 'stomp10', text: '1回で ちびキャラを 10回 ふむ', stat: 'stomps', goal: 10, once: true, reward: 180 },
  { id: 'near20', text: 'ギリギリを 20回 きめる', stat: 'nearMiss', goal: 20, once: false, reward: 160 },
  { id: 'word1', text: '「みくちゃん」を かんせいさせる', stat: 'words', goal: 1, once: true, reward: 250 },
  { id: 'double4', text: 'スコア2倍を 4回 とる', stat: 'double', goal: 4, once: false, reward: 140 },
  { id: 'shell200', text: '1回で 貝がらを 200まい あつめる', stat: 'shells', goal: 200, once: true, reward: 200 },
  { id: 'snow', text: 'ゆきの くにに つく', stat: 'snow', goal: 1, once: true, reward: 240 },
  { id: 'combo5', text: 'コンボで スコア 5倍に する', stat: 'bestMultiplier', goal: 5, once: true, reward: 250 },
  { id: 'smash30', text: 'にじスターで 30こ はじきとばす', stat: 'smashes', goal: 30, once: false, reward: 220 },
  { id: 'chain5', text: 'つづけて 5回 ふむ', stat: 'bestChain', goal: 5, once: true, reward: 300 },
  { id: 'dist2000', text: '1回で 2000m はしる', stat: 'dist', goal: 2000, once: true, reward: 350 },
  { id: 'score20000', text: '1回で 20000てん とる', stat: 'score', goal: 20000, once: true, reward: 400 },
  { id: 'lap', text: '1回で 5つの 世界を とおりぬける', stat: 'worlds', goal: 5, once: true, reward: 400 },
];

const BY_ID = new Map(MISSIONS.map((m) => [m.id, m]));
export const missionById = (id) => BY_ID.get(id);

export const ACTIVE_MISSIONS = 3;

/**
 * 終わったミッションを外し、空いたところへ次をやさしい順に入れる。
 * 同じ数え方のものは同時に出さない。全部終わったら、最初からもう 1 周する。
 * slots: [{ id, progress }]、done: 終わった id の配列。新しい { slots, done } を返す
 */
export function refillMissions(slots, done) {
  const kept = slots.filter((s) => BY_ID.has(s.id) && !done.includes(s.id)).slice(0, ACTIVE_MISSIONS);
  let finished = done.filter((id) => BY_ID.has(id));
  while (kept.length < ACTIVE_MISSIONS) {
    const open = MISSIONS.filter((m) => !finished.includes(m.id) && !kept.some((k) => k.id === m.id));
    const next = open.find((m) => !kept.some((k) => BY_ID.get(k.id).stat === m.stat)) ?? open[0];
    if (next) kept.push({ id: next.id, progress: 0 });
    else finished = [];
  }
  return { slots: kept, done: finished };
}
