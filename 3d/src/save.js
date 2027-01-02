// 端末に残す記録。1 つのオブジェクトにまとめて localStorage へ入れる。
// 中身がない・こわれている・古い・保存が禁止されている、のどれでも必ず遊べる形で返す。

import { COLORS, DIFFICULTIES, HATS, ITEMS, OBSTACLES, UPGRADE_PRICES, STORAGE, WORLDS } from './config.js';
import { refillMissions } from './missions.js';
import { SCENES, foundBy } from './story.js';
import { ROUTE, STAR_REWARD, allCleared, currentStage, parseStages, reachedBoss, stageById, starsOf } from './stages.js';

export const SAVE_VERSION = 3;
export const TOP_SIZE = 10;
const QUALITIES = ['auto', 'high', 'low'];
export const POWERS = Object.keys(ITEMS).filter((k) => ITEMS[k].kind === 'power');

const isObject = (v) => typeof v === 'object' && v !== null && !Array.isArray(v);
const whole = (v, max = 1e9) => (Number.isFinite(v) ? Math.min(max, Math.max(0, Math.floor(v))) : 0);
const flag = (v, fallback) => (typeof v === 'boolean' ? v : fallback);

/** 1 つの難しさの記録 */
function parseRecord(raw) {
  const v = isObject(raw) ? raw : {};
  const top = (Array.isArray(v.top) ? v.top : [])
    .filter((r) => isObject(r) && whole(r.score) > 0)
    .map((r) => ({ score: whole(r.score), dist: whole(r.dist), color: COLORS.some((c) => c.id === r.color) ? r.color : COLORS[0].id, at: whole(r.at, 1e14) }))
    .sort((a, b) => b.score - a.score)
    .slice(0, TOP_SIZE);
  return { best: Math.max(whole(v.best), top[0]?.score ?? 0), bestDist: whole(v.bestDist), top };
}

/** 難しさごとの記録。分かれていなかったころの記録は、ふつう のもの */
function parseRecords(v, oldBest) {
  const records = isObject(v.records) ? v.records : { normal: { ...v, best: oldBest } };
  return Object.fromEntries(DIFFICULTIES.map(({ id }) => [id, parseRecord(records[id])]));
}

/** どんな値が来ても、正しい形の記録に直す。oldBest: 難しさが分かれていなかったころの最高点 */
export function parseSave(raw, oldBest = 0) {
  const v = isObject(raw) ? raw : {};
  const settings = isObject(v.settings) ? v.settings : {};
  const upgrades = isObject(v.upgrades) ? v.upgrades : {};
  const missions = isObject(v.missions) ? v.missions : {};
  const hats = Array.isArray(v.hats) ? v.hats : [];
  const owned = HATS.filter((h) => h.price === 0 || hats.includes(h.id)).map((h) => h.id);
  const slots = (Array.isArray(missions.slots) ? missions.slots : [])
    .filter((m) => isObject(m) && typeof m.id === 'string')
    .map((m) => ({ id: m.id, progress: whole(m.progress) }));
  const story = isObject(v.story) ? v.story : {};
  const stages = parseStages(v.stages);
  // 旧版の途中記録や、星を保存した直後に閉じた記録でも、次の面より前の文字と思い出を取り戻す。
  const next = currentStage(stages);
  const found = allCleared(stages) ? SCENES.length - 1
    : foundBy(whole(story.found, SCENES.length - 1), (chapter) => reachedBoss(next, chapter, false));
  const runs = whole(v.runs);
  const tutorialDone = flag(v.tutorialDone, false);
  // まだ選んでいなければ null (はじめての スタート で 1 回だけ聞く)。前から遊んでいる人は ふつう
  const mode = DIFFICULTIES.some((d) => d.id === v.mode) ? v.mode : runs || tutorialDone ? 'normal' : null;
  return {
    version: SAVE_VERSION,
    shells: whole(v.shells),
    color: COLORS.some((c) => c.id === v.color) ? v.color : COLORS[0].id,
    hat: owned.includes(v.hat) ? v.hat : 'none',
    hats: owned,
    upgrades: Object.fromEntries(POWERS.map((k) => [k, whole(upgrades[k], UPGRADE_PRICES.length)])),
    missions: refillMissions(slots, Array.isArray(missions.done) ? missions.done.filter((id) => typeof id === 'string') : []),
    mode,
    records: parseRecords(v, oldBest),
    story: { found, seen: whole(story.seen, found + 1), at: whole(story.at, WORLDS.length - 1) }, // とりもどした文字と思い出の数、見終わった場面の数、着いたことのある世界 (WORLDS の何番目か)
    stages, // ステージで取った星
    routeId: next.id,
    bestJuggle: whole(v.bestJuggle),
    runs,
    tutorialDone,
    known: Array.isArray(v.known) ? Object.keys(OBSTACLES).filter((k) => v.known.includes(k)) : [], // 切りぬけたことのある障害物
    settings: {
      music: flag(settings.music, true),
      sfx: flag(settings.sfx, true),
      vibration: flag(settings.vibration, true),
      buttons: flag(settings.buttons, false),
      quality: QUALITIES.includes(settings.quality) ? settings.quality : 'auto',
    },
  };
}

/** storage: localStorage と同じ形のもの。使えなければ、その場かぎりの記録になる */
export function openSave(storage) {
  const read = (key) => {
    try {
      return storage.getItem(key);
    } catch {
      return null;
    }
  };
  const write = (key, value) => {
    try {
      storage.setItem(key, value);
      return true;
    } catch {
      return false; // プライベートモードや容量いっぱい
    }
  };
  let best = whole(Number(read(STORAGE.best)));
  let saved = read(STORAGE.save);
  const decode = (text) => {
    try {
      const raw = JSON.parse(text);
      return isObject(raw) ? raw : null;
    } catch {
      return null;
    }
  };

  let data = parseSave(decode(saved), best);
  // 別のタブが保存していたら、そちらに今回の変更だけを加える。
  // 保存できなかったときも、端末の古い記録を読み直して今の進みを戻さない。
  function sync() {
    const text = read(STORAGE.save);
    if (!text || text === saved) return false;
    const raw = decode(text);
    if (!raw) return false;
    const score = read(STORAGE.best);
    if (score !== null) best = whole(Number(score));
    data = parseSave(raw, best);
    saved = text;
    return true;
  }
  function store() {
    const text = JSON.stringify(data);
    if (write(STORAGE.save, text)) saved = text;
  }
  function updateBest(score) {
    const points = whole(score);
    if (points <= best) return;
    best = points;
    write(STORAGE.best, String(best));
  }
  /** 途中で何度保存しても同じ達成を重ねないよう、走り始めの記録をもとにする */
  const afterRun = (missions, doneAtStart = data.missions.done) => refillMissions(
    missions.filter((m) => !m.done).map(({ id, progress }) => ({ id, progress })),
    [...doneAtStart, ...missions.filter((m) => m.done).map((m) => m.id)],
  );

  return {
    sync,
    get data() { return data; },
    get currentStage() { return stageById(data.routeId); },
    /** ステージと以前の遊び方を通した最高点 (トップページと共通) */
    get best() { return best; },
    /** いま選んでいる難しさ */
    get mode() { return data.mode ?? 'normal'; },
    /** いま選んでいる難しさの記録 */
    get record() { return data.records[this.mode]; },

    update(change) {
      sync();
      change(data);
      data = parseSave(data);
      store();
    },

    buyHat(id) {
      sync();
      const hat = HATS.find((h) => h.id === id);
      if (!hat || data.hats.includes(id) || data.shells < hat.price) return false;
      data.shells -= hat.price;
      data.hats.push(id);
      data.hat = id;
      store();
      return true;
    },

    buyUpgrade(kind) {
      sync();
      const price = UPGRADE_PRICES[data.upgrades[kind]];
      if (price === undefined || data.shells < price) return false;
      data.shells -= price;
      data.upgrades[kind] += 1;
      store();
      return true;
    },

    spend(price) {
      sync();
      if (data.shells < price) return false;
      data.shells -= price;
      store();
      return true;
    },

    /** 途中でやめるときも、ごほうびと達成の記録は一緒に残す */
    bankShells({ shells, missions, doneAtStart }) {
      sync();
      data.shells += shells;
      if (missions.some((m) => m.done)) data.missions = afterRun(missions, doneAtStart);
      store();
    },

    /**
     * プレイの終わりに 1 回だけ呼ぶ。その難しさの中での { newBest, newBestDist, rank } を返す
     * missions: [{ id, progress, done }]
     */
    recordRun({ score, dist, color, mode, missions, doneAtStart, at }) {
      sync();
      const old = data.records[mode];
      const newBest = score > old.best;
      const newBestDist = dist > old.bestDist;
      updateBest(score);
      const entry = { score, dist, color, at };
      const top = score > 0 ? [...old.top, entry].sort((a, b) => b.score - a.score).slice(0, TOP_SIZE) : old.top;
      Object.assign(data, {
        records: { ...data.records, [mode]: { best: Math.max(old.best, score), bestDist: Math.max(old.bestDist, dist), top } },
        runs: data.runs + 1,
        missions: afterRun(missions, doneAtStart),
      });
      store();
      return { newBest, newBestDist, rank: top.indexOf(entry) + 1 };
    },

    /** ステージの終わりに 1 回だけ呼ぶ。stars: この回で取った星。{ fresh: はじめて取った星の数, reward } を返す */
    recordStage({ id, stars, score, missions, doneAtStart }) {
      sync();
      const stage = stageById(id);
      updateBest(score);
      const before = starsOf(data.stages, stage);
      if (stars) data.stages = { ...data.stages, [id]: (data.stages[id] ?? 0) | stars };
      if (stars & 1) data.routeId = currentStage(data.stages).id;
      const fresh = starsOf(data.stages, stage) - before;
      const reward = fresh * STAR_REWARD;
      Object.assign(data, { shells: data.shells + reward, runs: data.runs + 1, missions: afterRun(missions, doneAtStart) });
      store();
      return { fresh, reward };
    },

    /** ステージと お話だけを、はじまりに もどす。貝がら・ぼうし・パワーアップは そのまま */
    restart() {
      sync();
      Object.assign(data, { stages: {}, routeId: ROUTE[0].id, story: { found: 0, seen: 0, at: 0 } });
      store();
    },

    reset() {
      sync();
      const { settings } = data;
      data = parseSave({ settings });
      best = 0;
      write(STORAGE.best, '0');
      store();
    },
  };
}
