import { test } from 'node:test';
import assert from 'node:assert/strict';
import { SCENES, STORY_ACTS, nextLetterOf, startWorldOf, unseenScenes, isFinished, questOf, homeOf } from '../src/story.js';
import { LETTERS, WORLDS } from '../src/config.js';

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

test('走り始める世界に、いつも次の文字がある', () => {
  for (let found = 0; found < LETTERS.length; found += 1) assert.equal(WORLDS[startWorldOf(found)].id, nextLetterOf(found).world);
  assert.equal(startWorldOf(LETTERS.length), 0);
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
