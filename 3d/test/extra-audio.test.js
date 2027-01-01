import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { runInNewContext } from 'node:vm';
import { WORLDS } from '../src/config.js';
import { CHAPTERS, stageById } from '../src/stages.js';
import { createTheater } from '../src/theater.js';
import { createWipe } from '../src/lobby.js';
import { openingOf } from '../src/openings.js';

const read = (name) => readFileSync(new URL('../src/' + name, import.meta.url));
const EXTRA = JSON.parse(read('sounds/extra.json'));
const REGIONS = JSON.parse(read('sounds/effects.json'));
const source = read('audio.js').toString();
const bosses = CHAPTERS.map((c) => stageById('boss-' + c).boss.tricks);
const airFiles = WORLDS.map(({ id }) => 'air-' + id + '.mp3');

// ffmpeg が付ける Info の総フレーム数から、エンコーダの遅れと末尾の余白を引く。
function duration(mp3, mono) {
  const i = mp3.indexOf('Info');
  assert.ok(i > 0);
  const start = i - (mono ? 13 : 36);
  assert.equal(mp3.readUInt16BE(start) & 0xfffe, mono ? 0xfff2 : 0xfffa);
  assert.equal(mp3[start + 2] >> 2 & 3, mono ? 1 : 0);
  assert.equal(mp3[start + 3] >> 6 === 3, mono);
  assert.equal(mp3.readUInt32BE(i + 12), mp3.length - start);
  const pad = mp3.readUIntBE(i + 120 + 21, 3);
  return (mp3.readUInt32BE(i + 8) * (mono ? 576 : 1152) - (pad >> 12) - (pad & 4095)) / (mono ? 24000 : 44100);
}

test('目印のあとに重ならず収まる。街は16秒と前後の余白。全音声2 MB以内', () => {
  const mp3 = read('sounds/extra.mp3');
  const length = duration(mp3, false);
  let end = 0.25;
  for (const [at, seconds] of Object.values(EXTRA).flat().sort(([a], [b]) => a - b)) {
    assert.ok(seconds > 0 && at >= end && at + seconds <= length, String(at));
    end = at + seconds;
  }
  assert.equal(airFiles.length, 9);
  let bytes = mp3.length;
  for (const file of airFiles) {
    const air = read('sounds/' + file);
    assert.equal(duration(air, true), 16.5);
    bytes += air.length;
  }
  assert.ok(bytes <= 2000000);
});

test('呼び出す効果音がそろい、10体に2種類ずつある', () => {
  assert.equal(new Set(bosses).size, 10);
  for (const key of bosses) assert.equal(EXTRA[key].length, 2);
  for (const [, name] of source.matchAll(/(?:play|simple)\('([\w]+)'/g)) {
    assert.ok(REGIONS[name] || EXTRA[name], name);
  }
  for (const key of ['owner', 'miku', 'memoryOpen', 'memoryClose', 'powerUp', 'fever']) {
    assert.ok(EXTRA[key] || REGIONS[key], key);
  }
  assert.equal(EXTRA.star.length, 3);
  assert.deepEqual([EXTRA.owner.length, EXTRA.miku.length], [5, 5]);
});

const settled = () => new Promise((resolve) => setImmediate(resolve));

async function setup() {
  const sounds = [];
  const fetched = [];
  const param = () => ({ value: 0, setTargetAtTime(value) { this.value = value; } });
  const node = { connect: (out) => out };
  class AudioContext {
    currentTime = 1;
    state = 'running';
    createDynamicsCompressor = () => ({ ...node, threshold: {}, ratio: {}, attack: {}, release: {} });
    createBiquadFilter = () => ({ ...node, frequency: param() });
    createGain = () => ({ ...node, gain: param() });
    decodeAudioData = async (name) => ({
      name, sampleRate: 1000,
      getChannelData: () => Object.assign(new Float32Array(250), { [name === 'extra' ? 107 : 100]: 0.7 }),
    });
    createBufferSource() {
      return {
        ...node, playbackRate: param(),
        start(at, offset, duration) { Object.assign(this, { at, offset, duration }); sounds.push(this); },
        stop(at) { this.stopAt = at; },
      };
    }
  }
  const files = readdirSync(new URL('../src/sounds/', import.meta.url));
  // Node では Vite の URL 展開とブラウザだけ代役にして本体を通す。
  const env = {
    WORLDS, EXTRA, REGIONS, window: { AudioContext }, document: { addEventListener() {} },
    urls: Object.fromEntries(files.map((f) => ['./sounds/' + f, f.replace('.mp3', '')])),
    fetch: async (name) => { fetched.push(name); return { ok: true, arrayBuffer: () => name }; },
  };
  const js = source.replace(/^import .*$/gm, '').replace(/^export /gm, '').replace(/import\.meta\.glob\(.*\);/, 'urls;');
  const api = runInNewContext(js + '\nunlockAudio(); ({ ctx, sfx, setSfxOn })', env);
  await settled();
  return { ...api, sounds, fetched };
}

test('攻撃は0.8秒以上あけて交互、目印の補正は別々。残り体力で音が上がる', async () => {
  const { sfx, sounds, ctx } = await setup();
  sfx.jump();
  assert.ok(REGIONS.jump.some(([at]) => at === sounds[0].offset));
  for (const key of bosses) {
    const n = sounds.length;
    sfx.bossAttack(key);
    ctx.currentTime += 0.79;
    sfx.bossAttack(key);
    ctx.currentTime += 0.011;
    sfx.bossAttack(key);
    assert.deepEqual(sounds.slice(n).map((s) => s.offset), EXTRA[key].map(([at]) => at + 0.007));
  }
  sfx.bossHit(7, 8);
  sfx.bossHit(1, 8);
  assert.ok(sounds.at(-1).playbackRate.value > sounds.at(-2).playbackRate.value);
});

test('小窓を閉じたら前の声が止まり、とばしたら予約した声も残らない', async () => {
  const { sfx, sounds, ctx } = await setup();
  const view = { cut() {}, enter() {}, miku: { setMood() {} } };
  const wipe = createWipe(() => {});
  const theater = createTheater({ view, wipe, react() {}, onLine: (beat) => sfx.storyLine(beat), onSeen: () => sfx.storyLine() });
  theater.play([openingOf(stageById('g1-2'))], { color: 'pink', calm: false, onOpen() {}, onDone() {} });
  for (let i = 0; i < 56; i++) { wipe.step(1 / 60); theater.step(1 / 60); }
  const owner = sounds.slice();
  assert.equal(owner[0].offset, EXTRA.memoryOpen[0][0] + 0.007);
  assert.equal(owner.length, 2, '声は 1 行に 1 回だけ');
  assert.ok(owner.at(-1).at + owner.at(-1).duration <= ctx.currentTime + 1.5);
  theater.next();
  assert.ok(owner.every((s) => s.stopAt <= ctx.currentTime + 0.013));
  const miku = sounds.slice(owner.length);
  assert.equal(miku[0].offset, EXTRA.memoryClose[0][0] + 0.007);
  assert.equal(miku.length, 2);
  theater.skip();
  assert.ok(miku.slice(1).every((s) => s.stopAt <= ctx.currentTime + 0.013));
  const before = sounds.length;
  sfx.storyLine({ speaker: null, text: '地の文' });
  assert.equal(sounds.length, before);
  sfx.storyLine({ speaker: 'owner', text: 'ね！' });
  assert.equal(sounds.length, before + 1);
  // ふつうの行は かわりばんこ、「？」と「！」は別の節。もらった音とは かさねない
  const heard = (text, ...rest) => { const n = sounds.length; sfx.storyLine({ speaker: 'miku', text }, ...rest); return sounds.slice(n).map((s) => EXTRA.miku.findIndex(([at]) => at + 0.007 === s.offset)); };
  const [a, b] = [heard('うみだよ。'), heard('あおいね。')].flat();
  assert.deepEqual([a, b].sort(), [0, 1]);
  assert.deepEqual(heard('どこかな？'), [2]);
  const joy = heard('やった！');
  sfx.storyLine({ speaker: 'owner', text: 'よかったね。' });
  heard('なあに？');
  assert.deepEqual([joy, heard('わーい！')].flat().sort(), [3, 4], 'あいだに別の行が入っても、同じ節が続かない');
  assert.deepEqual(heard('ありがとう！', true), [-1]);
});

test('もらった音は文字のあと。星は獲得した位置で順に高く、画面を離れたら取り消す', async () => {
  const { sfx, sounds, ctx } = await setup();
  sfx.storyLine({ speaker: null }, true, true);
  assert.ok(sounds[0].at > ctx.currentTime);
  sfx.storyLine();
  assert.ok(sounds[0].stopAt);
  sfx.clear(5, 0);
  assert.deepEqual(sounds.slice(1).map((s) => Math.round((s.at - ctx.currentTime) * 1000)), [200, 640]);
  assert.deepEqual(sounds.slice(1).map((s) => s.offset), EXTRA.star.slice(0, 2).map(([at]) => at + 0.007));
  sfx.leaveClear();
  assert.ok(sounds.every((s) => s.stopAt));
});

test('環境音は必要な街だけ。読み込み中の移動・ポーズ・効果音オフでも残らない', async () => {
  const { sfx, sounds, setSfxOn, fetched } = await setup();
  assert.deepEqual(fetched, ['effects', 'extra']);
  sfx.air('town');
  sfx.air('snow');
  sfx.air('snow');
  await settled();
  assert.deepEqual(fetched.slice(2), ['air-town', 'air-snow']);
  assert.equal(sounds.length, 1);
  assert.equal(sounds[0].buffer.name, 'air-snow');
  assert.ok(sounds[0].loop);
  assert.deepEqual([sounds[0].offset, sounds[0].loopStart, sounds[0].loopEnd], [0.25, 0.25, 16.25]);
  sfx.air(null);
  assert.ok(sounds[0].stopAt);
  sfx.air('snow');
  await settled();
  assert.equal(fetched.length, 4);
  setSfxOn(false);
  assert.ok(sounds[1].stopAt);
  sfx.air('beach');
  sfx.bossAttack('tako');
  sfx.storyLine({ speaker: 'miku', text: 'いってきます！' });
  await settled();
  assert.equal(sounds.length, 2);
  assert.equal(fetched.length, 4);
});
