// せりふ、文字の音、広報ちゃんの口を、行の先頭から同じ時間で進める。
const FROM = 0.25;
const STEP = 0.07;
const pause = /[\s、。！？…「」]/u;

/** 口を大きく開く「あ」、丸める「お・う」、ほかは小さく開く。 */
function vowel(c) {
  const kana = /[ァ-ヶ]/u.test(c) ? String.fromCharCode(c.charCodeAt(0) - 0x60) : c;
  if (/[あかがさざただなはばぱまやらわぁゃ]/u.test(kana)) return 'open';
  if (/[おこごそぞとどのほぼぽもよろをうくぐすずつづぬふぶぷむゆるょゅ]/u.test(kana)) return 'round';
  return 'talk';
}

export function createCaption({ text, speaker }, { show, sound, calm = false }) {
  const chars = [...text];
  const owner = speaker === 'owner';
  let time = 0;
  let shown = 0;
  let heard = 0;
  let mouth = owner ? 'smile' : null;
  show(0, mouth);

  function reveal(n) {
    shown = n;
    if (owner && shown === chars.length) mouth = 'grin';
    show(shown, mouth);
  }

  return {
    get done() { return shown === chars.length; },
    get mouth() { return mouth; },
    finish() {
      if (!this.done) reveal(chars.length);
    },
    step(dt) {
      if (this.done) return;
      time += dt;
      const n = Math.min(chars.length, Math.floor((time - FROM) / STEP + 1e-8) + 1);
      if (n <= shown) return;
      for (let i = shown; i < n; i++) {
        const c = chars[i];
        if (pause.test(c) || (owner && /[っッんン]/u.test(c))) {
          if (owner) { mouth = 'smile'; heard = 0; }
          continue;
        }
        const beat = heard++;
        if (beat % 2 === 0) sound(speaker);
        if (!owner || calm) continue;
        // 文字音の頭で母音に合わせ、2 拍ごとに一度閉じる。「ちゃ」などはひと続き、長音は前の口を保つ。
        if (c === 'ー') continue;
        if (beat % 2 === 0) {
          const next = chars[i + 1];
          mouth = vowel(/[ゃゅょャュョ]/u.test(next) ? next : c);
        } else if (beat % 4 === 3 && chars[i + 1] !== 'ー' && !/[ゃゅょャュョ]/u.test(c)) mouth = 'smile';
      }
      reveal(n);
    },
  };
}
