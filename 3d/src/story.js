// お話「みくちゃんの なふだ」。ことばと、進み方の決まりだけを置く (画面や three.js にはさわらない)。
//
// 1 面に 1 つずつ、ボスから とりもどす。第 1 章は、風に飛ばされた なまえの 5 文字。第 2 章は、なまえを よんでくれた人の思い出。
// found = とりもどした数 (0〜10)。勝つと場面が 1 つ開く。とりもどした物は なくならない。

import { LETTERS, WORLDS } from './config.js';

/**
 * scenes[0] は はじまり。scenes[n] は n 面目のボスに勝ったあとの場面で、5 で なまえが そろい、最後の 10 が おわり。
 * line: 面のない走りで、文字を取った瞬間に出す ひとこと (第 1 章だけ)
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
    id: 'waves', world: 'beach', title: 'なみの おと', line: '『く』を おもいだした！',
    beats: [
      say('きれいな かいがらを、もらったよ。', 'recall', 'happy', 2),
      say('なみの おと、だれかと きいた きがする。', 'look', 'normal', 2, 'miku'),
      say('みく…。その つづきは？', 'run', 'surprised', 2, 'miku'),
    ],
  },
  {
    id: 'voices', world: 'town', title: 'よんでくれた こえ', line: '『ち』を おもいだした！',
    beats: [
      say('けいとを もらった！ みんなが てを ふってる。', 'recall', 'happy', 3),
      say('だれかが、ぼくを よんでくれたんだ。', 'look', 'normal', 3, 'miku'),
      say('みくち…。あと すこしで おもいだせそう！', 'run', 'happy', 3, 'miku'),
    ],
  },
  {
    id: 'maple', world: 'kyoto', title: 'まっかな もみじ', line: '『ゃ』を おもいだした！',
    beats: [
      say('まっかな もみじを、もらったよ。', 'recall', 'normal', 4),
      say('だれかの てに、のせて もらったっけ。', 'stand', 'happy', 4, 'miku'),
      say('みくちゃ…。あと 1もじだ！', 'run', 'happy', 4, 'miku'),
    ],
  },
  {
    id: 'fireworks', world: 'festival', title: 'ぼくの なまえ', line: '『ん』を おもいだした！',
    beats: [
      say('わたあめを もらったら、どーんと はなび！', 'recall', 'surprised', 5),
      say('なふだに、もじが ぜんぶ そろった！', 'stand', 'surprised', 5),
      say('そう！ ぼくは、みくちゃん！', 'jump', 'happy', 5, 'miku'),
      say('でも、いつも よんでくれたのは だれ？', 'look', 'surprised', 5, 'miku'),
      say('おつかいを つづけて、おもいだそう！', 'run', 'happy', 5, 'miku'),
    ],
  },
  // ここから 第 2 章。なふだは そろったまま、よんでくれた人の思い出を 1 つずつ
  {
    id: 'warmth', world: 'snow', title: 'あたたかい て',
    beats: [
      say('ゆきの かけらを もらった、さむい よる。', 'recall', 'normal', 5),
      say('だれかの てが、ぎゅっと してくれた。', 'stand', 'happy', 5, 'miku'),
      say('あの あたたかい て、だれの てだろう？', 'run', 'happy', 5, 'miku'),
    ],
  },
  {
    id: 'bread', world: 'paris', title: 'はんぶんこの におい',
    beats: [
      say('やきたての パンを、もらったよ。', 'recall', 'happy', 5),
      say('この におい！ いつも はんぶんこ したね。', 'jump', 'happy', 5, 'miku'),
      say('おおきいほうを、ぼくに くれたんだ。', 'run', 'happy', 5, 'miku'),
    ],
  },
  {
    id: 'window', world: 'newyork', title: 'まどからの こえ',
    beats: [
      say('ぴかぴかの リンゴを、もらったよ。', 'recall', 'happy', 5),
      say('だれかが、まどから ぼくを よんでたなあ。', 'look', 'normal', 5, 'miku'),
      say('みくちゃーんって、やさしい こえ！', 'run', 'happy', 5, 'miku'),
    ],
  },
  {
    id: 'smile', world: 'cyber', title: 'わらった かお',
    beats: [
      say('ひかる ほしを、もらったよ。', 'recall', 'happy', 5),
      say('ひかりの なかに、わらった かおが みえる！', 'jump', 'surprised', 5, 'miku'),
      say('もうすぐ あえる。うみへ いそごう！', 'run', 'happy', 5, 'miku'),
    ],
  },
  {
    id: 'home', world: 'beach', dusk: true, chapter: 'home', place: 'ゴールの うみ', title: 'おかえり',
    beats: [
      say('て、におい、こえ、えがお。ぜんぶ つながった！', 'stand', 'surprised', 5),
      say('たびで あった みんなが、きてくれた。', 'gather', 'happy', 5),
      say('せーの！ みくちゃーん！', 'call', 'happy', 5),
      say('おもいだした！ こうほうちゃんだ！', 'jump', 'happy', 5, 'miku'),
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

const LAST = SCENES.length - 1;
export const isFinished = (found) => found >= LAST;
/** なふだに ぬいつけてある文字の数。名前がそろったあとは、ふえない */
export const lettersOf = (found) => Math.min(found, LETTERS.length);

/** おつかいが どこまで進んだか。タイトルに出す。seen: 見た場面の数 */
export function questOf(found, seen) {
  if (!seen) return 'こうほうちゃんが よんでるよ';
  if (isFinished(found)) return 'おつかい かんりょう！';
  const more = found - LETTERS.length;
  return `おつかいの とちゅう・${more < 0 ? `もじ ${found}/${LETTERS.length}` : `おもいで ${more}/${LAST - LETTERS.length}`}`;
}
/** 走り終わったときに出す、のこり。もう終わっていれば空 */
export const homeOf = (found) => (isFinished(found) ? '' : `あと ${LAST - found}つで おうちに かえれるよ`);

/** 次に とりもどす物と、それを持っているボスの章 (stages.js)。kind: もじ (第 1 章) か おもいで (第 2 章)。last: その章の最後か。全部そろっていれば null */
export function nextPieceOf(found) {
  if (isFinished(found)) return null;
  const scene = SCENES[found + 1];
  return { kind: found < LETTERS.length ? 'もじ' : 'おもいで', last: [LETTERS.length, LAST].includes(found + 1), chapter: scene.chapter ?? scene.world, place: placeOf(scene) };
}

/** ボスに勝った章から、とりもどした数を出す。順番にそろうので、とばしたボスの分より先へは進まない。前に見つけた分は へらない */
export function foundBy(found, beaten) {
  let n = found;
  while (!isFinished(n) && beaten(nextPieceOf(n).chapter)) n += 1;
  return n;
}

// ---- 面のない走り (開発用)。文字は道に落ちていて、世界の順 (WORLDS) に見つける ----

const LETTER_WORLDS = ['gotanda', 'town', 'festival', 'snow', 'beach'];
/** 次の文字と、それが落ちている世界。全部そろっていれば null */
export const nextLetterOf = (found) => (found < LETTERS.length ? { index: found, letter: LETTERS[found], world: LETTER_WORLDS[found] } : null);

const indexOf = (world) => WORLDS.findIndex((w) => w.id === world);
/**
 * 走り始める世界の番号 (WORLDS の何番目か)。at: いちど着いた世界。
 * 前の文字を見つけた つぎの世界から、次の文字がある世界まで、着いた所から続きを走る。だから、遠くまで走れなくても、全部の世界を順にまわれる
 */
export function startWorldOf(found, at = 0) {
  const next = nextLetterOf(found);
  if (!next) return 0;
  const first = found ? indexOf(LETTER_WORLDS[found - 1]) + 1 : 0;
  return Math.min(Math.max(at, first), indexOf(next.world));
}

/** 走り終わったあとに見せる場面。seen: 最後まで見た (または飛ばした) 場面の数 */
export const unseenScenes = (found, seen) => SCENES.slice(seen, found + 1);
