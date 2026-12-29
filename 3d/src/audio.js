// 効果音と BGM。どちらも録音された本物の楽器の演奏 (作り方は audio/、素材の権利は audio/CREDITS.md)
import { WORLDS } from './config.js';
import REGIONS from './sounds/effects.json';

const FILES = import.meta.glob('./sounds/*.mp3', { eager: true, query: '?url', import: 'default' });
const urlOf = (name) => FILES[`./sounds/${name}.mp3`];

const SFX_VOLUME = 0.8;
const BGM_VOLUME = 0.6;
const OPEN = 20000; // BGM のこもり具合 (Hz)。一時停止中は低くしてこもらせる
const MUFFLED = 520;
const DECODE_RATE = 32000; // 曲はこの細かさで展開して、スマホのメモリを節約する

/** 曲の速さと小節数 (audio/bgm/ の譜面と同じ値) */
const TRACKS = {
  title: { bpm: 102, bars: 48 },
  beach: { bpm: 128, bars: 48 },
  town: { bpm: 138, bars: 48 },
  festival: { bpm: 126, bars: 48 },
  snow: { bpm: 122, bars: 48 },
};
/** 曲を持たない世界は、つぎの世界と同じ曲で走る */
const SAME_SONG = { gotanda: 'town', kyoto: 'festival', paris: 'title', newyork: 'town', cyber: 'snow' };
const songOf = (name) => SAME_SONG[name] ?? name;
const PAD = 0.5; // 曲のファイルの前後に付けた、つながりの余分

let ctx = null;
let used = false; // 1 度でもさわられたか。さわられるまで、ブラウザは音を許さない
let sfxBus = null;
let bgmBus = null;
let bgmFilter = null;
let sfxOn = true;
let bgmOn = true;
let effects = null; // { buffer, shift }

function build() {
  const AC = window.AudioContext || window.webkitAudioContext;
  if (!AC) return;
  ctx = new AC({ latencyHint: 'interactive' });
  // 音が重なっても割れないように、最後に軽く押さえる
  const limiter = ctx.createDynamicsCompressor();
  limiter.threshold.value = -6;
  limiter.ratio.value = 10;
  limiter.attack.value = 0.002;
  limiter.release.value = 0.12;
  limiter.connect(ctx.destination);

  sfxBus = ctx.createGain();
  sfxBus.gain.value = sfxOn ? SFX_VOLUME : 0;
  sfxBus.connect(limiter);

  bgmFilter = ctx.createBiquadFilter();
  bgmFilter.type = 'lowpass';
  bgmFilter.frequency.value = OPEN;
  bgmBus = ctx.createGain();
  bgmBus.gain.value = bgmOn ? BGM_VOLUME : 0;
  bgmBus.connect(bgmFilter).connect(limiter);

  loadEffects();
}

const bytes = async (name) => {
  const res = await fetch(urlOf(name));
  if (!res.ok) throw new Error(`${name}: ${res.status}`);
  return res.arrayBuffer();
};

async function loadEffects() {
  try {
    const buffer = await ctx.decodeAudioData(await bytes('effects'));
    // 頭の目印の音 (0.1 秒の所) を探して、mp3 の再生ソフトごとの頭のずれを測る
    const d = buffer.getChannelData(0);
    const end = Math.floor(buffer.sampleRate * 0.24);
    let i = 0;
    while (i < end && Math.abs(d[i]) < 0.25) i += 1;
    effects = { buffer, shift: i < end ? i / buffer.sampleRate - 0.1 : 0 };
  } catch (err) {
    console.warn('効果音を読み込めませんでした', err);
  }
}

/** 読みこみ中に呼んで、音の用意を先にすませる (約 0.1 秒かかるので、最初にさわったときに止まらないように) */
export function prepareAudio() {
  if (!ctx) build();
}

/**
 * ユーザー操作の中で呼ぶ (ブラウザの自動再生制限を解除する)。
 * iPhone は電話などのあとで止まったままになるので、操作のたびに呼んでよい
 */
export function unlockAudio() {
  prepareAudio();
  used = true;
  if (!ctx) return;
  if (ctx.state !== 'running' && !document.hidden) ctx.resume();
  bgm.kick();
}

export const isAudioRunning = () => used && ctx?.state === 'running';

document.addEventListener('visibilitychange', () => {
  if (!ctx) return;
  if (document.hidden) ctx.suspend();
  else if (used) ctx.resume();
});

export function setSfxOn(value) {
  sfxOn = value;
  if (sfxBus) sfxBus.gain.setTargetAtTime(sfxOn ? SFX_VOLUME : 0, ctx.currentTime, 0.02);
}

export function setBgmOn(value) {
  bgmOn = value;
  if (bgmBus) bgmBus.gain.setTargetAtTime(bgmOn ? BGM_VOLUME : 0, ctx.currentTime, 0.05);
}

// ---------------------------------------------------------------------------
// 効果音
// ---------------------------------------------------------------------------

const lastTake = {};

/** name の音を鳴らす。index を渡すとその番号 (高さちがい)、渡さなければ録り直しの中から前と違うもの */
function play(name, { index, vol = 1, rate = 1 } = {}) {
  if (!effects || !sfxOn || ctx.state !== 'running') return null;
  const takes = REGIONS[name];
  let i = index;
  if (i === undefined) {
    i = Math.floor(Math.random() * takes.length);
    if (i === lastTake[name]) i = (i + 1) % takes.length;
    lastTake[name] = i;
  }
  const [at, dur] = takes[Math.max(0, Math.min(takes.length - 1, Math.floor(i)))];
  const src = ctx.createBufferSource();
  src.buffer = effects.buffer;
  src.playbackRate.value = rate;
  const gain = ctx.createGain();
  gain.gain.value = vol;
  src.connect(gain).connect(sfxBus);
  src.start(0, Math.max(0, at + effects.shift), dur);
  return gain;
}

let gliding = null; // ふわふわ・風の音。とちゅうで着地したら、そこで消す

const simple = (name, options) => () => play(name, options);

export const sfx = {
  // うごき
  jump: simple('jump'),
  doubleJump: simple('doubleJump'),
  glide: (on = true) => {
    gliding?.gain.setTargetAtTime(0, ctx.currentTime, 0.05);
    gliding = on ? play('glide') : null;
  },
  fastFall: simple('fastFall'),
  land: simple('land'),
  step: simple('step'),
  slide: simple('slide'),
  bump: simple('bump'),
  // 点が入る音。続けるほど高くなる
  shell: (streak = 1) => play('shell', { index: (streak - 1) % REGIONS.shell.length }),
  line: simple('line'),
  bounce: (chain = 1) => play('bounce', { index: Math.min(chain - 1, 7) }),
  nearMiss: (chain = 1) => play('nearMiss', { index: Math.min(chain - 1, 3) }),
  combo: (m = 2) => play('combo', { index: m - 2 }),
  letter: (i = 0) => play('letter', { index: i }),
  lettersDone: simple('lettersDone'),
  missionDone: simple('missionDone'),
  good: simple('good'),
  // アイテムと障害物
  powerUp: (kind) => play(kind === 'fever' ? 'fever' : 'powerUp'),
  powerEnding: simple('powerEnding'),
  powerEnd: simple('powerEnding', { vol: 0.7, rate: 0.84 }),
  bubblePop: simple('bubblePop'),
  smash: simple('smash'),
  flock: simple('flock'),
  crash: simple('crash'),
  // 進み具合
  count: simple('count'),
  start: simple('start'),
  go: simple('go'),
  speedUp: simple('speedUp'),
  worldChange: simple('worldChange'),
  gameOver: () => setTimeout(() => play('gameOver'), 450), // ぶつかった音のあとに
  record: simple('record'),
  revive: simple('revive'),
  // 画面
  uiTap: simple('uiTap'),
  uiBack: simple('uiBack'),
  denied: simple('denied'),
  buy: simple('buy'),
  equip: simple('equip'),
  shutter: simple('shutter'),
  // スタート前の遊び場
  poke: (n = 1) => play('poke', { index: (n - 1) % REGIONS.poke.length }),
  giggle: simple('giggle'),
  surprised: simple('surprised'),
  dizzy: simple('dizzy'),
  pop: simple('pop'),
  ball: (speed = 4, juggle = 0) => {
    if (juggle) play('kick', { index: Math.min(juggle - 1, 7) });
    else play('ball', { vol: Math.min(1, 0.15 + speed * 0.12) });
  },
};

// ---------------------------------------------------------------------------
// BGM (継ぎ目のない録音のくり返し。盛り上がりの層は別の録音を重ねる)
// ---------------------------------------------------------------------------

const decoded = new Map(); // 曲名 → Promise<{ main, hot }>。いまの曲と次の曲の 2 曲だけ覚えておく (1 曲で 45〜60MB ある)

async function decode(name) {
  const Offline = window.OfflineAudioContext || window.webkitOfflineAudioContext;
  return new Offline(2, 1, DECODE_RATE).decodeAudioData(await bytes(name));
}

function track(name) {
  let entry = decoded.get(name);
  if (!entry) {
    entry = Promise.all([decode(name), decode(`${name}-hot`)]).then(([main, hot]) => ({ main, hot }));
    entry.catch(() => decoded.delete(name)); // 通信が切れていたら次の機会にやり直す
  }
  decoded.delete(name);
  decoded.set(name, entry);
  for (const old of decoded.keys()) {
    if (decoded.size <= 2) break;
    if (old !== name && old !== bgm.track) decoded.delete(old);
  }
  return entry;
}

export const bgm = {
  track: null, // 鳴らしたい曲の名前
  deck: null, // いま鳴っている曲 { name, sources, gain, hotGain, pos, at, rate }
  intensity: 0,
  feverOn: false,
  ticket: 0,
  ending: null, // 小節の終わりまで鳴って、つぎの曲に替わる deck

  get fever() { return this.feverOn; },
  set fever(on) {
    this.feverOn = on;
    this.shape();
  },

  /** 曲を最初から鳴らす (音が解禁される前なら、解禁されたときに始まる) */
  play(world) {
    const name = songOf(world);
    if (this.track === name) return;
    this.track = name;
    this.intensity = 0;
    this.feverOn = false;
    this.muffle(false);
    this.begin(false);
  },
  /** 次の小節の頭から別の曲へ (世界が変わったとき) */
  change(world) {
    const name = songOf(world);
    if (this.track === name) return;
    const fresh = !this.track;
    this.track = name;
    this.begin(!fresh);
  },
  stop() {
    this.track = null;
    this.feverOn = false;
    this.ticket += 1;
    this.fade(this.deck, 0.25);
    this.fade(this.ending, 0.25);
    this.deck = this.ending = null;
  },
  /** 0〜1。スピードに合わせて少しだけ速くし、打楽器を足していく */
  setIntensity(x) {
    const next = Math.min(Math.max(x, 0), 1);
    if (Math.abs(next - this.intensity) < 0.01) return;
    this.intensity = next;
    this.shape();
  },
  /** 一時停止やお店では、となりの部屋から聞こえるようにこもらせる */
  muffle(on) {
    if (bgmFilter) bgmFilter.frequency.setTargetAtTime(on ? MUFFLED : OPEN, ctx.currentTime, 0.12);
  },
  /** 音が解禁されたときに、待っていた曲を始める */
  kick() {
    if (ctx && this.track && this.deck?.name !== this.track && this.waiting !== this.track) this.begin(false);
  },

  async begin(onBar) {
    if (!ctx || !used) return;
    const name = this.track;
    this.waiting = name;
    const ticket = (this.ticket += 1);
    let buffers;
    try {
      buffers = await track(name);
    } catch (err) {
      console.warn('曲を読み込めませんでした', err);
      if (this.waiting === name) this.waiting = null;
      return;
    }
    if (ticket !== this.ticket) return;
    this.waiting = null;
    const { bpm, bars } = TRACKS[name];
    const loop = (bars * 240) / bpm;
    let at = ctx.currentTime + 0.05;
    if (onBar && this.deck) {
      const old = this.deck;
      const bar = 240 / TRACKS[old.name].bpm;
      const pos = old.pos + (at - old.at) * old.rate;
      at += (bar - (pos % bar)) / old.rate;
    }
    this.fade(this.ending, 0.3);
    this.fade(this.deck, onBar ? 0.5 : 0.3, at);
    this.ending = onBar ? this.deck : null;
    const gain = ctx.createGain();
    gain.gain.value = 1;
    gain.connect(bgmBus);
    const hotGain = ctx.createGain();
    hotGain.gain.value = 0;
    hotGain.connect(gain);
    const sources = [[buffers.main, gain], [buffers.hot, hotGain]].map(([buffer, out]) => {
      const src = ctx.createBufferSource();
      src.buffer = buffer;
      src.loop = true;
      src.loopStart = PAD;
      src.loopEnd = PAD + loop;
      src.connect(out);
      src.start(at, PAD);
      return src;
    });
    this.deck = { name, sources, gain, hotGain, pos: 0, at, rate: 1 };
    this.shape();
    // つぎの世界の曲を先に用意しておく
    const i = WORLDS.findIndex((w) => w.id === name);
    if (i >= 0) track(songOf(WORLDS[(i + 1) % WORLDS.length].id)).catch(() => {});
  },

  shape() {
    const d = this.deck;
    if (!d) return;
    const now = Math.max(ctx.currentTime, d.at);
    d.pos += (now - d.at) * d.rate;
    d.at = now;
    d.rate = 1 + this.intensity * 0.055 + (this.feverOn ? 0.02 : 0);
    for (const src of d.sources) src.playbackRate.setValueAtTime(d.rate, now);
    const hot = this.feverOn ? 1 : this.intensity > 0.35 ? (this.intensity - 0.35) * 0.7 : 0;
    d.hotGain.gain.setTargetAtTime(hot, now, 0.25);
  },

  fade(deck, sec, at = ctx?.currentTime) {
    if (!deck) return;
    const { gain } = deck.gain;
    gain.cancelScheduledValues(ctx.currentTime); // 先の小節で消す予約が入っていても、いまの音量から消す
    gain.setValueAtTime(gain.value, at);
    gain.linearRampToValueAtTime(0, at + sec);
    for (const src of deck.sources) src.stop(at + sec + 0.05);
  },
};
