// お話「みくちゃんの なふだ」。ことばと、進み方の決まりだけを置く (画面や three.js にはさわらない)。
//
// 風に飛ばされた 5 つの文字を、世界を順にめぐって見つける。found = 見つけた数 (0〜5)。
// 文字は、その世界のボスが持っている。勝つと 1 つ もどり、思い出の場面が 1 つ開く。見つけた文字は なくならない。

import { LETTERS, WORLDS } from './config.js';

/**
 * scenes[0] は はじまり。scenes[n] は n 文字目を見つけたあとの場面で、最後の 5 が おわり。
 * line: 走っている途中、文字を取った瞬間に出す ひとこと
 * beats: { text, act, mood, tag }
 *   text … 画面に出す 1 行。speaker が 'miku' なら みくちゃん、'owner' なら 飼い主の 広報ちゃんの せりふ
 *   act  … その行のあいだに見せること (STORY_ACTS のどれか)
 *   tag  … なふだに見せる文字の数
 */
export const STORY_ACTS = {
  stand: 'みくちゃんが こちらを向いて立つ',
  scatter: '強い風が吹き、5 つの文字が空へ飛んでいく',
  look: 'あたりを見まわす',
  listen: 'その街に立って、空を見上げる。回想の小窓で、広報ちゃんが おつかいを たのむ',
  run: '元気に走り出す',
  recall: '景色を見上げる みくちゃんを、ゆっくり回りこんで見せる',
  jump: 'うれしくて跳びはねる',
  gather: '旅で会った 仲間が、みくちゃんのまわりに集まる',
  call: '仲間がいっせいに跳ねて、名前を呼ぶ',
  ask: '広報ちゃんが しゃがんで、みくちゃんに おつかいを たのむ',
  sendoff: '広報ちゃんが手をふって、みくちゃんを見送る',
  welcome: '広報ちゃんが かけよって、両手をひろげて しゃがむ',
  hug: '広報ちゃんが、みくちゃんを だきしめる',
};

const say = (text, act, mood, tag, speaker = null) => ({ text, act, mood, tag, speaker });

export const SCENES = [
  {
    id: 'start', world: 'gotanda', title: 'はじまり',
    beats: [
      say('みくちゃんは、こうほうちゃんと なかよし。', 'stand', 'happy', 5),
      say('だいじな なふだに、5つの もじ。', 'stand', 'happy', 5),
      say('みくちゃん、おつかい おねがいね。', 'ask', 'normal', 5, 'owner'),
      say('せかいの おみやげを、あつめてきて。', 'ask', 'happy', 5, 'owner'),
      say('いってきまーす！', 'sendoff', 'happy', 5, 'miku'),
      say('ところが、つよい かぜが ぴゅーっ！', 'scatter', 'surprised', 0),
      say('ぼくの なまえ、なんだっけ？', 'look', 'surprised', 0, 'miku'),
      say('おつかいを しながら、おもいだそう！', 'run', 'happy', 0, 'miku'),
    ],
  },
  {
    id: 'sakura', world: 'gotanda', title: 'さくらの まち', line: '『み』を おもいだした！',
    beats: [
      say('ひらひら。さくらが まって いる。', 'recall', 'normal', 1),
      say('はじめて おさんぽした ひ、うれしかったなあ。', 'jump', 'happy', 1, 'miku'),
      say('おつかいを したら、もっと おもいだせるかも！', 'run', 'happy', 1, 'miku'),
    ],
  },
  {
    id: 'voices', world: 'town', title: 'よんでくれた こえ', line: '『く』を おもいだした！',
    beats: [
      say('けいとを もらった！ みんなが てを ふってる。', 'recall', 'happy', 2),
      say('だれかが、ぼくを よんでくれたんだ。', 'look', 'normal', 2, 'miku'),
      say('みく…。その つづきは？', 'run', 'surprised', 2, 'miku'),
    ],
  },
  {
    id: 'fireworks', world: 'festival', title: 'みんなの はなび', line: '『ち』を おもいだした！',
    beats: [
      say('わたあめを もらったら、どーんと はなび！', 'recall', 'surprised', 3),
      say('みんなで みあげて、みんなで わらったね。', 'jump', 'happy', 3, 'miku'),
      say('みくち…。あと すこしで おもいだせそう！', 'run', 'happy', 3, 'miku'),
    ],
  },
  {
    id: 'warmth', world: 'snow', title: 'あたたかい て', line: '『ゃ』を おもいだした！',
    beats: [
      say('ゆきの かけらを もらった、さむい よる。', 'recall', 'normal', 4),
      say('だれかの てが、ぎゅっと してくれた。', 'stand', 'happy', 4, 'miku'),
      say('あと 1もじ。おつかいも、もうすこし！', 'run', 'happy', 4, 'miku'),
    ],
  },
  {
    id: 'name', world: 'beach', dusk: true, chapter: 'home', place: 'さいごの うみ', title: 'ぼくの なまえ', line: '『ん』を おもいだした！',
    beats: [
      say('なふだに、もじが ぜんぶ そろった！', 'stand', 'surprised', 5),
      say('たびで あった みんなが、きてくれた。', 'gather', 'happy', 5),
      say('せーの！ みくちゃーん！', 'call', 'happy', 5),
      say('そう！ ぼくは、みくちゃん！', 'jump', 'happy', 5, 'miku'),
      say('おかえり、みくちゃん！', 'welcome', 'surprised', 5, 'owner'),
      say('ただいま！ おつかい、ぜんぶ できたよ。', 'hug', 'happy', 5, 'miku'),
      say('あのひの ては、この てだったんだ。', 'hug', 'happy', 5, 'miku'),
      say('なまえを よばれるって、うれしいね。', 'hug', 'happy', 5),
    ],
  },
];

/** 世界の、短い呼び名 (つぎの文字のありかを伝えるとき) */
export const PLACES = { gotanda: 'ごたんだ', beach: 'うみ', town: 'まち', kyoto: 'きょうと', paris: 'パリ', newyork: 'ニューヨーク', cyber: 'サイバー', festival: 'おまつり', snow: 'ゆきの くに' };

/** その場面の文字がある所の呼び名 */
export const placeOf = (scene) => scene.place ?? PLACES[scene.world];

/** おわりに集まる仲間 (それぞれの世界の critter) */
export const FRIENDS = WORLDS.map((w) => w.id);

export const isFinished = (found) => found >= LETTERS.length;

/** おつかいが どこまで進んだか。タイトルに出す。seen: 見た場面の数 */
export function questOf(found, seen) {
  if (!seen) return 'こうほうちゃんが よんでるよ';
  return isFinished(found) ? 'おつかい かんりょう！' : `おつかいの とちゅう・もじ ${found}/${LETTERS.length}`;
}
/** 走り終わったときに出す、のこり。もう終わっていれば空 */
export const homeOf = (found) => (isFinished(found) ? '' : `あと ${LETTERS.length - found}つで おうちに かえれるよ`);

/** 次に見つける文字と、それがある世界。chapter: その文字を持っているボスの章 (stages.js)。全部そろっていれば null */
export function nextLetterOf(found) {
  if (isFinished(found)) return null;
  const scene = SCENES[found + 1];
  return { index: found, letter: LETTERS[found], world: scene.world, chapter: scene.chapter ?? scene.world, place: placeOf(scene) };
}

/** ボスに勝った章から、見つけた文字の数を出す。順番にそろうので、とばしたボスの文字より先へは進まない。前に見つけた分は へらない */
export function foundBy(found, beaten) {
  let n = found;
  while (!isFinished(n) && beaten(nextLetterOf(n).chapter)) n += 1;
  return n;
}

const indexOf = (world) => WORLDS.findIndex((w) => w.id === world);
/**
 * 走り始める世界の番号 (WORLDS の何番目か)。at: いちど着いた世界。
 * 前の文字を見つけた つぎの世界から、次の文字がある世界まで、着いた所から続きを走る。だから、遠くまで走れなくても、全部の世界を順にまわれる
 */
export function startWorldOf(found, at = 0) {
  const next = nextLetterOf(found);
  if (!next) return 0;
  const first = found ? indexOf(SCENES[found].world) + 1 : 0;
  return Math.min(Math.max(at, first), indexOf(next.world));
}

/** 走り終わったあとに見せる場面。seen: 最後まで見た (または飛ばした) 場面の数 */
export const unseenScenes = (found, seen) => SCENES.slice(seen, found + 1);
