import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createCaption } from '../src/caption.js';
import { SCENES } from '../src/story.js';
import { PLAYABLE, pastScenes } from '../src/stages.js';
import { openingOf } from '../src/openings.js';

const lines = [
  ...SCENES.flatMap((s) => s.beats),
  ...PLAYABLE.slice(1).flatMap((stage) => openingOf(stage).beats),
  ...[1, 2, 3, 4, 5].flatMap(pastScenes).filter((s) => !PLAYABLE.some((p) => p.visit === s.visit)).flatMap((s) => openingOf(s).beats),
].filter((b) => b.speaker === 'owner');
const closed = (mouth) => mouth === 'smile' || mouth === 'grin';

test('広報ちゃんの小窓と 3D の口は、文字と音に合わせて動き、句読点・空白・行末で閉じる', () => {
  assert.equal(lines.filter((b) => b.far).length, 51); // おつかい 49 種と、選べるボーナス 2 面
  assert.equal(lines.filter((b) => !b.far).length, 3);
  for (const line of lines) {
    for (const fps of [20, 30, 60]) {
      let shown = 0;
      let sounds = 0;
      let face;
      const caption = createCaption(line, {
        show(n, mouth) { shown = n; face = mouth; },
        sound(speaker) { assert.equal(speaker, 'owner'); sounds++; },
      });
      for (let frame = 0; frame <= 3 * fps; frame++) {
        const before = sounds;
        if (frame) caption.step(1 / fps);
        assert.equal(caption.mouth, face);
        if (frame / fps < 0.25) {
          assert.equal(shown, 0);
          assert.equal(sounds, 0);
          assert.equal(face, 'smile');
        }
        if (sounds > before) assert.ok(!closed(face), line.text);
        if (shown && /[\s、。！？…っッんン]/u.test(line.text[shown - 1])) assert.ok(closed(face), line.text);
        if (shown === line.text.length) assert.equal(face, 'grin');
      }
      assert.ok(caption.done && sounds > 0, line.text);
    }
  }
});

test('全文表示とスキップは口と文字音を同時に止める。次の行と動きを減らす設定に持ち越さない', () => {
  for (const line of lines) {
    let count = 0;
    let shown;
    const events = { show(n) { shown = n; }, sound() { count++; } };
    const caption = createCaption(line, events);
    caption.step(0.25);
    assert.ok(!closed(caption.mouth));
    caption.finish();
    assert.equal(shown, line.text.length);
    caption.step(2);
    assert.equal(count, 1);
    assert.equal(caption.mouth, 'grin');
    const quiet = createCaption(line, { ...events, calm: true });
    quiet.step(0.25);
    assert.ok(closed(quiet.mouth));
    const reply = createCaption({ text: 'はーい！', speaker: 'miku' }, events);
    reply.step(0.25);
    assert.equal(reply.mouth, null);
  }
});

test('「みくちゃん、おかえり」の小さい「ゃ」と丸い「お」は違う口になる', () => {
  const mouths = [];
  const caption = createCaption({ speaker: 'owner', text: 'みくちゃん、おかえり！' }, {
    show(n, mouth) { mouths[n] = mouth; }, sound() {},
  });
  while (!caption.done) caption.step(1 / 60);
  assert.deepEqual(mouths.slice(1, 8), ['talk', 'talk', 'open', 'open', 'smile', 'smile', 'round']);
});
