import { test } from 'node:test';
import assert from 'node:assert/strict';
import { openSave, parseSave, TOP_SIZE } from '../src/save.js';
import { DIFFICULTIES, HATS, STORAGE, UPGRADE_PRICES, WORLDS } from '../src/config.js';
import { MISSIONS, ACTIVE_MISSIONS, refillMissions } from '../src/missions.js';
import { newStats } from '../src/sim.js';

function memory(initial = {}) {
  const map = new Map(Object.entries(initial));
  return { getItem: (k) => map.get(k) ?? null, setItem: (k, v) => map.set(k, String(v)), map };
}

const run = (over = {}) => ({ score: 100, dist: 50, color: 'pink', mode: 'normal', missions: [], at: 1, ...over });

test('何もない端末では、すぐ遊べる初期値になる', () => {
  const save = openSave(memory());
  assert.equal(save.data.color, 'pink');
  assert.deepEqual(save.data.hats, ['none']);
  assert.equal(save.data.missions.slots.length, ACTIVE_MISSIONS);
  assert.equal(save.best, 0);
});

test('こわれた記録・古い記録・変な値でも必ず正しい形になる', () => {
  const broken = [
    'null', '', '{', '[]', '42', '"x"',
    '{"version":0,"shells":"たくさん","hats":"crown","top":[null,{"score":"9"}],"missions":[],"settings":7}',
    '{"shells":-5,"color":"blue","hat":"crown","upgrades":{"magnet":99},"missions":{"slots":[{"id":"ない"}],"done":[1]}}',
  ];
  for (const text of broken) {
    const { data } = openSave(memory({ [STORAGE.save]: text }));
    assert.equal(data.shells, 0, text);
    assert.equal(data.hat, 'none', text);
    assert.equal(data.missions.slots.length, ACTIVE_MISSIONS, text);
    assert.ok(data.upgrades.magnet <= UPGRADE_PRICES.length, text);
    for (const { id } of DIFFICULTIES) assert.deepEqual(data.records[id], { best: 0, bestDist: 0, top: [] }, text);
    assert.deepEqual(data.story, { found: 0, seen: 0, at: 0 }, text);
  }
  assert.deepEqual(parseSave(parseSave({ shells: 7, hats: ['santa'], hat: 'santa' })), parseSave({ shells: 7, hats: ['santa'], hat: 'santa' }));
});

test('保存が禁止されていても動く', () => {
  const denied = { getItem() { throw new Error('denied'); }, setItem() { throw new Error('denied'); } };
  for (const storage of [denied, undefined]) {
    const save = openSave(storage);
    save.update((d) => { d.shells = 500; });
    assert.ok(save.buyHat('ribbon'));
    assert.equal(save.recordRun(run({ score: 10 })).newBest, true);
    assert.equal(save.best, 10);
  }
});

test('保存して開きなおすと続きから', () => {
  const storage = memory();
  const save = openSave(storage);
  save.update((d) => { d.shells = 1000; d.color = 'red'; });
  assert.ok(save.buyHat('straw'));
  assert.ok(save.buyUpgrade('magnet'));
  const again = openSave(storage);
  assert.equal(again.data.shells, 1000 - 300 - UPGRADE_PRICES[0]);
  assert.equal(again.data.hat, 'straw');
  assert.equal(again.data.color, 'red');
  assert.equal(again.data.upgrades.magnet, 1);
});

test('買いもの: たりないと買えず、2 回は買えず、最大まで上がると止まる', () => {
  const save = openSave(memory());
  assert.equal(save.buyHat('crown'), false);
  save.update((d) => { d.shells = 1e6; });
  const { price } = HATS.find((h) => h.id === 'crown');
  assert.equal(save.buyHat('crown'), true);
  assert.equal(save.buyHat('crown'), false);
  assert.equal(save.data.shells, 1e6 - price);
  for (const _ of UPGRADE_PRICES) assert.equal(save.buyUpgrade('fever'), true);
  assert.equal(save.buyUpgrade('fever'), false);
});

test('難しさが分かれる前の記録は ふつう のものになり、難しさは ふつう が選ばれている', () => {
  const old = { version: 1, shells: 40, runs: 6, tutorialDone: true, bestDist: 512, top: [{ score: 900, dist: 512, color: 'red', at: 5 }, { score: 300, dist: 200, color: 'pink', at: 4 }] };
  const storage = memory({ [STORAGE.save]: JSON.stringify(old), [STORAGE.best]: '1500' });
  const save = openSave(storage);
  assert.equal(save.data.mode, 'normal');
  assert.equal(save.data.shells, 40);
  assert.equal(save.record.best, 1500); // 前の版の点は、最高点としてだけ残る
  assert.equal(save.record.bestDist, 512);
  assert.deepEqual(save.record.top.map((r) => r.score), [900, 300]);
  assert.deepEqual(save.data.records.hard, { best: 0, bestDist: 0, top: [] });
  save.update((d) => { d.mode = 'hard'; });
  assert.equal(openSave(storage).data.records.normal.best, 1500);
  assert.equal(openSave(storage).mode, 'hard');
});

test('ステージの得点は入口の最高点に反映し、前の記録と難しさ別の順位は守る', () => {
  const storage = memory({ [STORAGE.best]: '321' });
  const save = openSave(storage);
  const records = structuredClone(save.data.records);
  const result = { id: 'g1-1', stars: 1, missions: [] };
  save.recordStage({ ...result, score: 200 });
  assert.equal(save.best, 321);
  save.recordStage({ ...result, score: 2161.9 });
  assert.equal(storage.map.get(STORAGE.best), '2161');
  save.recordStage({ ...result, score: 500 });
  save.restart();
  assert.equal(openSave(storage).best, 2161);
  assert.deepEqual(openSave(storage).data.records, records);
  save.reset();
  assert.equal(openSave(storage).best, 0);
});

test('記録は難しさごと。トップページの最高点は、ぜんぶの中でいちばん高い点', () => {
  const storage = memory({ [STORAGE.best]: '321' });
  const save = openSave(storage);
  assert.equal(save.data.mode, null, 'はじめての人には、まだ聞いていない');
  assert.equal(save.recordRun(run({ score: 200 })).newBest, false);
  assert.equal(storage.map.get(STORAGE.best), '321');
  assert.equal(save.recordRun(run({ score: 200, dist: 90, mode: 'hard' })).newBest, true); // むずかしい では はじめての記録
  assert.equal(storage.map.get(STORAGE.best), '321');
  assert.equal(save.recordRun(run({ score: 900, mode: 'easy' })).newBest, true);
  assert.equal(storage.map.get(STORAGE.best), '900');
  assert.equal(save.best, 900);
  const { records } = openSave(storage).data;
  assert.deepEqual(DIFFICULTIES.map(({ id }) => [id, records[id].best, records[id].bestDist, records[id].top.length]), [['easy', 900, 50, 1], ['normal', 321, 50, 1], ['hard', 200, 90, 1]]);
});

test('お話の進みは、数がおかしくても 0〜5 文字・見つけた所までの場面に収まる', () => {
  const read = (story) => parseSave({ story }).story;
  assert.deepEqual(read(undefined), { found: 0, seen: 0, at: 0 });
  assert.deepEqual(read({ found: 3, seen: 2, at: 6 }), { found: 3, seen: 2, at: 6 });
  assert.deepEqual(read({ found: 99, seen: 99 }), { found: 5, seen: 6, at: 0 });
  assert.deepEqual(read({ found: 1, seen: 6 }), { found: 1, seen: 2, at: 0 });
  assert.deepEqual(read({ found: 'み', seen: -1, at: 99 }), { found: 0, seen: 0, at: WORLDS.length - 1 });
  const save = openSave(memory());
  save.update((d) => { d.story.found = 5; d.mode = 'easy'; });
  save.reset();
  assert.deepEqual(save.data.story, { found: 0, seen: 0, at: 0 });
  assert.equal(save.data.mode, null);
});

test('トップ 10 は点の高い順で 10 件まで。順位が返る', () => {
  const save = openSave(memory());
  for (let i = 1; i <= 12; i++) save.recordRun(run({ score: i * 100 }));
  assert.equal(save.data.records.normal.top.length, TOP_SIZE);
  assert.equal(save.data.records.normal.top[0].score, 1200);
  assert.equal(save.recordRun(run({ score: 1150 })).rank, 2);
  assert.equal(save.recordRun(run({ score: 5 })).rank, 0);
});

test('ミッション: 24 種類以上あり、数え方が実在し、終わると次が入る', () => {
  assert.ok(MISSIONS.length >= 24);
  for (const m of MISSIONS) assert.ok(m.stat in newStats(), m.id);
  const save = openSave(memory());
  const [first, second] = save.data.missions.slots;
  save.recordRun(run({ missions: [{ id: first.id, progress: 0, done: true }, { id: second.id, progress: 7, done: false }] }));
  const { slots, done } = save.data.missions;
  assert.deepEqual(done, [first.id]);
  assert.equal(slots.length, ACTIVE_MISSIONS);
  assert.equal(slots.find((s) => s.id === second.id).progress, 7);
  assert.ok(!slots.some((s) => s.id === first.id));
});

test('途中でやめても、ごほうびをもらったミッションは達成済み。再開して終えても二重にならない', () => {
  const storage = memory();
  const save = openSave(storage);
  const doneAtStart = save.data.missions.done;
  const missions = save.data.missions.slots.map((m) => m.id === 'jump20' ? { ...m, done: true, progress: 20 } : m);
  save.bankShells({ shells: 57, missions, doneAtStart });
  const again = openSave(storage).data;
  assert.equal(again.shells, 57);
  assert.deepEqual(again.missions.done, ['jump20']);
  assert.ok(!again.missions.slots.some((m) => m.id === 'jump20'));
  assert.equal(again.runs, 0);
  assert.deepEqual(again.stages, {});
  save.bankShells({ shells: 1, missions, doneAtStart });
  save.recordStage({ id: 'g1-1', stars: 0, missions, doneAtStart });
  assert.equal(save.data.shells, 58);
  assert.deepEqual(save.data.missions, again.missions);
});

test('ミッションを全部おわらせても、次の 1 周が始まる', () => {
  let state = refillMissions([], []);
  for (let i = 0; i < 100; i++) {
    state = refillMissions(state.slots.slice(1), [...state.done, state.slots[0].id]);
    assert.equal(state.slots.length, ACTIVE_MISSIONS);
    assert.equal(new Set(state.slots.map((s) => s.id)).size, ACTIVE_MISSIONS);
  }
});

test('データを消すと記録は消え、設定は残る', () => {
  const save = openSave(memory());
  save.update((d) => { d.shells = 9; d.settings.music = false; });
  save.recordRun(run({ score: 50 }));
  save.reset();
  assert.equal(save.data.shells, 0);
  assert.equal(save.best, 0);
  assert.equal(save.data.settings.music, false);
});

test('さいしょから: ステージと お話だけが はじめに もどり、貝がらと ぼうしは のこる', () => {
  const storage = memory();
  const save = openSave(storage);
  const [hat] = HATS.filter((h) => h.price > 0);
  save.update((d) => { Object.assign(d, { shells: 120, hats: [...d.hats, hat.id], hat: hat.id, stages: { 'g1-1': 7, 'g1-2': 7 }, story: { found: 1, seen: 2, at: 1 }, tutorialDone: true }); });
  save.restart();
  for (const { data } of [save, openSave(storage)]) {
    assert.deepEqual([data.stages, data.story], [{}, { found: 0, seen: 0, at: 0 }]);
    assert.deepEqual([data.shells, data.hat, data.tutorialDone], [120, hat.id, true]);
  }
});

test('切りぬけたことのある障害物を覚え、データを消すと忘れる', () => {
  const values = {};
  const storage = { getItem: (k) => values[k] ?? null, setItem: (k, v) => { values[k] = String(v); } };
  openSave(storage).update((d) => { d.known.push('flock', 'low', 'flock', 'ufo'); });
  const again = openSave(storage);
  assert.deepEqual(again.data.known, ['low', 'flock']);
  again.reset();
  assert.deepEqual(openSave(storage).data.known, []);
});
