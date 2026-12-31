// お話の場面を、遊ばずに つづけて見る。?story=lap1 (1 周目。はじまりから おわりまで) 〜 lap5
import { openingOf, thanksOf } from '../src/openings.js';
import { ROUTE } from '../src/stages.js';
import { SCENES } from '../src/story.js';

/** その周で流れる順の一覧。小窓の お話には番号がないので、そのとき持っている文字の数を入れておく */
export function lapOf(lap) {
  let found = lap > 1 ? SCENES.length - 1 : 0;
  const held = (scene) => (typeof scene === 'object' ? { ...scene, beats: scene.beats.map((b) => ({ ...b, tag: found })) } : scene);
  return ROUTE.slice((lap - 1) * 10, lap * 10).flatMap((stage) => {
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
