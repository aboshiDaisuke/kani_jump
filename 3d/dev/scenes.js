// お話の場面を、遊ばずに つづけて見る。?story=lap1 (それぞれの街の 1 面目と、文字の もどる場面) 〜 lap5 (5 面目)
import { openingOf, thanksOf } from '../src/openings.js';
import { STAGES, STAGES_PER_WORLD } from '../src/stages.js';
import { SCENES } from '../src/story.js';

/** それぞれの街の lap 面目の お話の一覧。小窓の お話には番号がないので、そのとき持っている文字の数を入れておく */
export function lapOf(lap) {
  let found = lap > 1 ? SCENES.length - 1 : 0;
  const held = (scene) => (typeof scene === 'object' ? { ...scene, beats: scene.beats.map((b) => ({ ...b, tag: found })) } : scene);
  return STAGES.filter((s) => s.index % STAGES_PER_WORLD === lap - 1).flatMap((stage) => {
    const list = [held(openingOf(stage))];
    if (lap > 1) return list;
    const thanks = thanksOf(stage);
    list.push(thanks ? held(thanks) : (found += 1));
    return list;
  });
}

/** 音を出せるように、1 回 さわってもらってから始める */
export function showLap(kani, lap) {
  const b = document.createElement('button');
  b.textContent = 'ここを おすと、おはなしが はじまるよ';
  b.className = 'btn primary';
  b.style.cssText = 'position:fixed;z-index:99;left:50%;top:50%;translate:-50% -50%;width:min(86vw,560px);font-size:22px';
  b.addEventListener('click', (e) => { e.stopPropagation(); b.remove(); kani.story(lapOf(lap)); });
  document.body.append(b);
}
