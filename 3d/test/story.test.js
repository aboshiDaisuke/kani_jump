import { test } from 'node:test';
import assert from 'node:assert/strict';
import { SCENES, STORY_ACTS, nextLetterOf, startWorldOf, unseenScenes, isFinished, foundBy, questOf, homeOf } from '../src/story.js';
import { LETTERS, WORLDS } from '../src/config.js';
import { reachedBoss, ROUTE } from '../src/stages.js';

test('旧記録で先の街の星があっても、思い出は各章のボスに勝ってから。結末は 10-5 のあと', () => {
  const through = (stage, cleared) => foundBy(0, (chapter) => reachedBoss(stage, chapter, cleared));
  let letters = 0;
  for (const stage of ROUTE) {
    assert.equal(through(stage, false), letters, stage.id);
    if (['1-1', '3-1', '5-1', '6-1', '10-5'].includes(stage.label)) letters++;
    assert.equal(through(stage, true), letters, stage.id);
  }
  assert.equal(letters, 5);
});

test('はじまりと、5 文字ぶんの場面がある', () => {
  assert.equal(SCENES.length, LETTERS.length + 1);
  SCENES.slice(1).forEach((s, i) => assert.ok(s.line.includes(`『${LETTERS[i]}』`)));
});

test('文字は み・く・ち・ゃ・ん の順に、五反田 → タウン → おまつり → 雪 → ビーチ で見つかる', () => {
  const trip = LETTERS.map((_, found) => nextLetterOf(found));
  assert.deepEqual(trip.map((n) => n.letter), LETTERS);
  assert.deepEqual(trip.map((n) => n.world), ['gotanda', 'town', 'festival', 'snow', 'beach']);
  assert.equal(nextLetterOf(LETTERS.length), null);
});

test('前の文字の つぎの世界から始まり、着いた所から続きを走って、全部の世界を順にまわる', () => {
  const from = (found, at) => WORLDS[startWorldOf(found, at)].id;
  assert.deepEqual([0, 1, 2, 3, 4].map((found) => from(found)), ['gotanda', 'town', 'kyoto', 'snow', 'paris']);
  const visited = new Set();
  let at = 0;
  for (let found = 0; found < LETTERS.length;) { // 1 回で 1 つの世界しか走れなくても
    const start = startWorldOf(found, at);
    visited.add(WORLDS[start].id);
    if (WORLDS[start].id === nextLetterOf(found).world) found += 1;
    else at = start + 1;
  }
  assert.deepEqual([...visited], WORLDS.map((w) => w.id));
  for (let found = 0; found < LETTERS.length; found += 1) assert.equal(from(found, WORLDS.length - 1), nextLetterOf(found).world, '行きすぎない');
  assert.equal(startWorldOf(LETTERS.length, 4), 0);
});

test('見ていない場面だけを、順番に返す', () => {
  assert.deepEqual(unseenScenes(0, 0).map((s) => s.id), ['start']);
  assert.deepEqual(unseenScenes(3, 1).map((s) => s.id), ['sakura', 'voices', 'fireworks']);
  assert.deepEqual(unseenScenes(5, 6), []);
  assert.equal(isFinished(4), false);
  assert.equal(isFinished(5), true);
});

test('どの行も短く、見せることが決まっている', () => {
  for (const { text, act, tag } of SCENES.flatMap((s) => s.beats)) {
    assert.ok([...text].length <= 24, text);
    assert.ok(act in STORY_ACTS, act);
    assert.ok(tag >= 0 && tag <= LETTERS.length);
  }
});

test('お話の ことばに、漢字がない', () => {
  for (const s of SCENES) for (const text of [s.title, s.line ?? '', ...s.beats.map((b) => b.text)]) assert.doesNotMatch(text, /\p{Script=Han}/u, text);
});

test('おつかいの進みぐあいと、のこりが分かる', () => {
  assert.match(questOf(0, 0), /よんでる/);
  assert.match(questOf(2, 3), /もじ 2\/5/);
  assert.match(questOf(5, 6), /かんりょう/);
  assert.match(homeOf(4), /あと 1つ/);
  assert.equal(homeOf(5), '');
});

test('文字は世界のボスが持っている。順番どおりにそろい、とばしたボスの分は あとで勝てば まとめて もどる', () => {
  const by = (found, ...chapters) => foundBy(found, (c) => chapters.includes(c));
  assert.equal(by(0), 0);
  assert.equal(by(0, 'gotanda'), 1);
  assert.equal(by(0, 'gotanda', 'beach'), 1, '海の 1 回目のボスは持っていない');
  assert.equal(by(1, 'gotanda', 'festival'), 1, '町をとばした');
  assert.equal(by(1, 'gotanda', 'festival', 'town'), 3);
  assert.equal(by(4, 'beach'), 4);
  assert.equal(by(4, 'home'), 5);
  assert.equal(by(3), 3, '前に見つけた分は へらない');
});
