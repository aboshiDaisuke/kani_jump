import { test } from 'node:test';
import assert from 'node:assert/strict';
import { openingOf, thanksOf } from '../src/openings.js';
import { shotsOf } from '../src/scenes.js';
import { createTake } from '../src/movie.js';
import { CHAPTERS, PLAYABLE } from '../src/stages.js';
import { SCENES, STORY_ACTS } from '../src/story.js';

const openings = PLAYABLE.filter((s) => s.id !== 'g1-1').map((stage) => [stage, openingOf(stage)]);
const all = [...openings, ...PLAYABLE.map((stage) => [stage, thanksOf(stage)]).filter(([, scene]) => scene)];

test('どの面も お話から始まる。五反田の 1 面は はじまり、ほかは こうほうちゃんが小窓で おつかいを たのみ、みくちゃんが こたえる', () => {
  assert.equal(openingOf(PLAYABLE[0]), 0);
  for (const [stage, { world, dusk, beats }] of openings) {
    assert.deepEqual([world, dusk], [stage.world, Boolean(stage.dusk)], stage.id);
    assert.deepEqual(beats.map((b) => [b.speaker, Boolean(b.far)]), [['owner', true], ['miku', false]], stage.id);
  }
  const asked = openings.filter(([s]) => !s.bonus).map(([, s]) => s.beats[0].text);
  assert.equal(new Set(asked).size, asked.length, '同じ おつかいは ない');
});

test('それぞれの街の 1 面目に勝つと、思い出す お話がある', () => {
  for (const chapter of CHAPTERS) {
    const stage = PLAYABLE.find((s) => !s.bonus && s.chapter === chapter);
    assert.ok(stage.visit.endsWith(chapter === 'home' ? '-5' : '-1'), stage.id);
    assert.ok(thanksOf(stage) || SCENES.some((s, i) => i && (s.chapter ?? s.world) === chapter), stage.id);
  }
});

test('ことばは短く、漢字がなく、ぶつからずに その世界のまま流れる', () => {
  for (const [stage, scene] of all) {
    for (const { text, act } of scene.beats) {
      assert.ok([...text].length <= 24, text);
      assert.doesNotMatch(text, /\p{Script=Han}/u, text);
      assert.ok(act in STORY_ACTS, act);
    }
    for (const shot of shotsOf(scene, null, SCENES.length - 1)) {
      const take = createTake(shot, 'pink');
      while (take.time < take.seconds) assert.ok(!take.step(1 / 60).some((e) => e.type === 'crash'), shot.id);
      assert.equal(take.run.state.world, stage.world, shot.id);
      assert.ok(take.seconds > 3 && take.seconds < 5, shot.id);
    }
  }
});
