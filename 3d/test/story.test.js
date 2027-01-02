import { test } from 'node:test';
import assert from 'node:assert/strict';
import { SCENES, STORY_ACTS, nextLetterOf, nextPieceOf, lettersOf, startWorldOf, unseenScenes, isFinished, foundBy, questOf, homeOf } from '../src/story.js';
import { LETTERS, WORLDS } from '../src/config.js';
import { reachedBoss, ROUTE } from '../src/stages.js';

test('1 面に勝つごとに 1 つずつ もどる。1-1〜1-5 で なまえの 5 文字、2-1〜2-5 で 思い出が 5 つ。結末は 2-5 のあと', () => {
  const through = (stage, cleared) => foundBy(0, (chapter) => reachedBoss(stage, chapter, cleared));
  ROUTE.forEach((stage, i) => {
    assert.equal(through(stage, false), i, stage.label);
    assert.equal(through(stage, true), i + 1, stage.label);
    assert.equal(SCENES[i + 1].world, stage.world, `${stage.label} に勝ったあとの場面は、その街`);
    assert.equal(nextPieceOf(i).chapter, stage.chapter);
    assert.equal(nextPieceOf(i).kind, i < 5 ? 'もじ' : 'おもいで');
    assert.equal(nextPieceOf(i).last, i % 5 === 4);
    assert.equal(lettersOf(i + 1), Math.min(5, i + 1));
  });
  assert.equal(nextPieceOf(ROUTE.length), null);
});

test('はじまりと、面の数だけの場面がある。なふだは 1-5 でそろい、第 2 章では ほどけない', () => {
  assert.equal(SCENES.length, ROUTE.length + 1);
  LETTERS.forEach((letter, i) => assert.ok(SCENES[i + 1].line.includes(`『${letter}』`)));
  SCENES.slice(1).forEach((s, i) => { for (const b of s.beats) assert.equal(b.tag, lettersOf(i + 1), s.id); });
  assert.ok(SCENES[5].beats.some((b) => b.text.includes('ぼくは、みくちゃん')));
});

test('面のない走り: 文字は み・く・ち・ゃ・ん の順に、五反田 → タウン → おまつり → 雪 → ビーチ で見つかる', () => {
  const trip = LETTERS.map((_, found) => nextLetterOf(found));
  assert.deepEqual(trip.map((n) => n.letter), LETTERS);
  assert.deepEqual(trip.map((n) => n.world), ['gotanda', 'town', 'festival', 'snow', 'beach']);
  assert.equal(nextLetterOf(LETTERS.length), null);
});

test('面のない走り: 前の文字の つぎの世界から始まり、着いた所から続きを走って、全部の世界を順にまわる', () => {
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
  assert.deepEqual(unseenScenes(3, 1).map((s) => s.id), ['sakura', 'waves', 'voices']);
  assert.deepEqual(unseenScenes(10, 11), []);
  assert.equal(isFinished(9), false);
  assert.equal(isFinished(10), true);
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
  assert.match(questOf(5, 6), /おもいで 0\/5/);
  assert.match(questOf(8, 9), /おもいで 3\/5/);
  assert.match(questOf(10, 11), /かんりょう/);
  assert.match(homeOf(9), /あと 1つ/);
  assert.equal(homeOf(10), '');
});

test('文字は世界のボスが持っている。順番どおりにそろい、とばしたボスの分は あとで勝てば まとめて もどる', () => {
  const by = (found, ...chapters) => foundBy(found, (c) => chapters.includes(c));
  assert.equal(by(0), 0);
  assert.equal(by(0, 'gotanda'), 1);
  assert.equal(by(0, 'gotanda', 'beach'), 2);
  assert.equal(by(1, 'gotanda', 'town'), 1, '海をとばした');
  assert.equal(by(1, 'gotanda', 'town', 'beach'), 3);
  assert.equal(by(9, 'beach'), 9, 'さいごの海のボスは別');
  assert.equal(by(9, 'home'), 10);
  assert.equal(by(3), 3, '前に見つけた分は へらない');
});
