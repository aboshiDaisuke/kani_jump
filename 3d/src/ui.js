// 画面 (DOM)。言われたものを表示し、押されたことを伝えるだけ。ルールも保存もここではしない。

import { COLORS, DIFFICULTIES, HATS, ITEMS, LETTERS, UPGRADE_PRICES, COMBO, CHARM, WORLDS } from './config.js';
import { POWERS } from './save.js';
import { missionById } from './missions.js';
import { icon, fillIcons } from './icons.js';
import { makePoms } from './pom.js';
import { createRandom, seaLeft, trickOf } from './sim.js';
import { PLACES, homeOf, isFinished, lettersOf } from './story.js';
import { GROUPS, hasStar, isOpen, stageById, stagesOf, starsOf, totalStars, PLAYABLE } from './stages.js';

const $ = (id) => document.getElementById(id);
const all = (selector, root = document) => [...root.querySelectorAll(selector)];
const el = (tag, props = {}, ...children) => {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
};
const iconEl = (name) => el('i', { className: 'icon', innerHTML: icon(name) });
const price = (n) => el('span', { className: 'price' }, iconEl('shell'), number(n));
/** ポンポンの印 (いま選んでいる物) */
const pomMark = () => el('span', { className: 'pom-mark', innerHTML: icon('check') });
/** けた数を CSS に伝えて、せまい画面でもはみ出さない大きさにする */
const fitNumber = (node, text) => {
  node.textContent = text;
  node.style.setProperty('--n', text.length);
};
/** 毛糸 1 本の目もり */
const yarn = (rate) => {
  const u = el('u');
  u.style.transform = `scaleX(${Math.min(1, rate)})`;
  return el('div', { className: 'yarn' }, u);
};

/** なふだに、count 文字ぬいつける。fresh = いま ぬいつけた文字の番号 */
const fillNametag = (node, count, fresh = -1) => {
  node.setAttribute('role', 'img');
  node.setAttribute('aria-label', `なふだ ${count}もじ`);
  node.replaceChildren(...LETTERS.map((c, i) => el('span', { textContent: i < count ? c : '', className: i === fresh ? 'on fresh' : i < count ? 'on' : '' })));
};

export const number = (n) => Math.floor(n).toLocaleString('ja-JP');

const paintPom = (node, id) => {
  node.style.setProperty('--pom', `var(--pom-${id})`);
  return node;
};
const RING_COLORS = { magnet: '#e8483c', bubble: '#4fa9dd', double: '#8a5be0', fever: '#ffb300' };
const TOGGLES = { music: 'おんがく', sfx: 'こうかおん', vibration: 'ぶるぶる', buttons: 'がめんの ボタン' };
/** 走っているあいだに出す、めあての短い名前 */
const TARGET_NAMES = { gathered: '貝がら', smashes: 'はじく', stomps: 'ふむ', bestChain: 'れんぞく', nearMiss: 'ギリギリ', lines: 'みち', bestMultiplier: 'コンボ' };
const QUALITIES = { auto: 'おまかせ', high: 'きれい', low: 'かるい' };

/** 星 3 つ。on(n) = 取っているか */
const stars = (on) => [0, 1, 2].map((n) => el('span', { className: on(n) ? 'star on' : 'star' }, iconEl('star')));
/** 星の めあて 3 行。progress(目標) を渡すと、いまの数も出す */
const goalRows = (stage, on, progress = null) => stage.stars.map((g, n) => el('li', { className: on(n) ? 'goal on' : 'goal' },
  el('span', { className: on(n) ? 'star on' : 'star' }, iconEl('star')), el('span', { textContent: g.text }),
  ...(progress && g.stat ? [el('span', { className: 'num', textContent: `${number(Math.min(g.goal, progress(g)))}/${number(g.goal)}` })] : [])));

const HAND = '<svg viewBox="0 0 80 64" aria-hidden="true"><g class="finger"><path d="M34 30V13a5.500 5.500 0 0 1 11 0v14l11 2.500c4 1 6 4 5.400 8L59.500 50a8 8 0 0 1-8 7H41a8 8 0 0 1-6.200-3L24.500 41c-2-2.600-1.700-5.500.6-7s4.900-.8 6.900 1.300z" fill="#fff7ec" stroke="currentColor" stroke-width="4" stroke-linejoin="round"/></g></svg>';

const screens = all('.screen').reduce((map, node) => ({ ...map, [node.id.replace('screen-', '')]: node }), {});

export function createUi(on) {
  fillIcons();
  makePoms(createRandom(3));
  let current = 'loading';

  // ---- 押したとき ----
  const click = (id, fn) => $(id).addEventListener('click', fn);
  click('btn-start', on.start);
  click('btn-pause', on.pause);
  click('btn-resume', on.resume);
  click('btn-restart', on.restart);
  click('btn-quit', on.quit);
  for (const b of all('[data-start]')) b.addEventListener('click', on.start);
  click('btn-shop', on.shopMain);
  click('btn-continue', on.continueRun);
  click('btn-giveup', on.giveUp);
  click('btn-retry', on.start);
  click('btn-title', on.quit);
  click('btn-over-shop', () => on.go('shop'));
  click('btn-share', on.share);
  click('btn-photo', on.photo);
  click('btn-tutorial', on.tutorial);
  click('btn-reset', on.reset);
  click('btn-skip', on.skipTutorial);
  click('btn-end-title', on.quit);
  click('btn-end-run', on.endRun);
  $('screen-story').addEventListener('click', on.storyNext);
  click('btn-stage', on.startStage);
  click('btn-clear-main', on.clearMain);
  click('btn-clear-again', on.startStage);
  click('btn-clear-stages', () => on.go('stages'));
  click('btn-clear-title', on.quit);
  click('btn-rest', on.nextLeg);
  click('btn-rest-end', on.endLegs);
  for (const [i, w] of GROUPS.entries()) {
    const b = el('button', { type: 'button', className: 'tab', id: `tab-stage-${w}`, textContent: `だい${i + 1}しょう` });
    b.setAttribute('role', 'tab');
    b.addEventListener('click', () => on.stageChapter(w));
    $('stage-tabs').append(b);
  }
  click('btn-story-skip', (e) => {
    e.stopPropagation();
    on.storySkip();
  });
  for (const b of all('[data-go]')) b.addEventListener('click', () => on.go(b.dataset.go));
  for (const b of all('[data-back]')) b.addEventListener('click', on.back);

  // 色えらび (タイトルと きせかえ で同じ物)
  for (const box of all('.colors')) {
    for (const c of COLORS) {
      const b = paintPom(el('button', { type: 'button', className: 'color' }, el('span', { className: 'mark', innerHTML: icon('check') })), c.id);
      b.setAttribute('role', 'radio');
      b.setAttribute('aria-label', `${c.name} ${c.abilityText}`);
      b.dataset.color = c.id;
      b.addEventListener('click', () => on.color(c.id));
      box.append(b);
    }
    // ポンポンの上を横になぞっても、となりの色に替わる
    let from = null;
    box.addEventListener('pointerdown', (e) => { from = e.clientX; });
    box.addEventListener('pointerup', (e) => {
      const dx = from === null ? 0 : e.clientX - from;
      from = null;
      if (Math.abs(dx) < 34) return;
      const i = COLORS.findIndex((c) => box.querySelector(`[data-color='${c.id}']`).getAttribute('aria-checked') === 'true');
      on.color(COLORS[(i + (dx > 0 ? 1 : COLORS.length - 1)) % COLORS.length].id);
    });
  }

  // むずかしさ (タイトルと けっか で同じ物)
  for (const box of all('.modes')) {
    for (const d of DIFFICULTIES) {
      const b = el('button', { type: 'button', textContent: d.name });
      b.setAttribute('role', 'radio');
      b.dataset.mode = d.id;
      b.addEventListener('click', () => on.mode(d.id));
      box.append(b);
    }
  }
  for (const d of DIFFICULTIES) {
    const b = el('button', { type: 'button', className: 'tab', id: `tab-${d.id}`, textContent: d.name });
    b.setAttribute('role', 'tab');
    b.setAttribute('aria-controls', 'records');
    b.addEventListener('click', () => on.recordTab(d.id));
    $('record-tabs').append(b);
  }

  // スイッチ
  for (const box of all('[data-toggles]')) {
    for (const key of box.dataset.toggles.split(' ')) {
      const b = el('button', { type: 'button', className: 'toggle' }, TOGGLES[key], el('u', {}, iconEl('check')));
      b.setAttribute('role', 'switch');
      b.dataset.toggle = key;
      b.addEventListener('click', () => on.setting(key, b.getAttribute('aria-checked') !== 'true'));
      box.append(b);
    }
  }
  for (const [id, label] of Object.entries(QUALITIES)) {
    const b = el('button', { type: 'button', textContent: label });
    b.setAttribute('role', 'radio');
    b.dataset.quality = id;
    b.addEventListener('click', () => on.setting('quality', id));
    $('quality').append(b);
  }
  const selectTab = (name) => {
    for (const t of ['hats', 'powers']) {
      $(`tab-${t}`).setAttribute('aria-selected', String(t === name));
      $(`pane-${t}`).hidden = t !== name;
    }
  };
  for (const t of ['hats', 'powers']) click(`tab-${t}`, () => { selectTab(t); on.tab(t); });
  selectTab('hats');

  // ---- HUD ----
  const letterBoxes = LETTERS.map((c) => el('span', { textContent: c }));
  $('letters').append(...letterBoxes);
  const rings = Object.fromEntries(POWERS.map((kind) => {
    const node = el('div', { className: 'ring', hidden: true, innerHTML: '<svg viewBox="0 0 54 54"><circle cx="27" cy="27" r="22"/><circle class="left" cx="27" cy="27" r="22" pathLength="1" stroke-dasharray="1"/></svg>' }, iconEl(kind));
    node.style.setProperty('--c', RING_COLORS[kind]);
    $('rings').append(node);
    return [kind, { node, circle: node.querySelector('.left') }];
  }));
  const shown = {}; // 前に書いた値。変わったときだけ DOM にさわる
  const put = (key, value, write) => {
    if (shown[key] === value) return;
    shown[key] = value;
    write(value);
  };

  // 得点などの札の高さを CSS に伝え、世界の名前やれんしゅうの札をその下に置く
  new ResizeObserver(() => $('frame').style.setProperty('--hud', `${$('hud').offsetHeight}px`)).observe($('hud'));
  /** 上に出ている札の、いちばん下 (px) */
  const plates = () => {
    const bottom = (node) => (node.offsetHeight ? node.offsetTop + node.offsetHeight : 0);
    return $('frame').offsetTop + Math.max(bottom($('hud')), bottom($('banner')));
  };

  // ---- 浮かぶ文字 ----
  const pops = Array.from({ length: 10 }, () => $('pops').appendChild(el('div', { className: 'pop' })));
  let popCursor = 0;
  let lastPop = { at: 0, x: 0, y: 0, lines: 1 };

  let leaveTimer = 0;
  let toastTimer = 0;
  let stack = []; // 重ねて開いた確認の画面

  const api = {
    get current() { return stack.at(-1) ?? current; },

    progress(v) {
      $('load-bar').style.transform = `scaleX(${v})`;
      $('load').setAttribute('aria-valuenow', Math.round(v * 100));
    },
    error(text) {
      const e = $('error');
      e.textContent = text;
      e.hidden = false;
      $('load-text').hidden = true;
    },

    /** 画面を切りかえる。name: screens の名前 または 'run' */
    show(name, { focus, slide = false } = {}) {
      api.cancelDialog?.();
      const old = screens[current];
      current = name;
      stack = [];
      clearTimeout(leaveTimer);
      for (const [key, node] of Object.entries(screens)) {
        node.classList.remove('leaving');
        node.hidden = key !== name;
      }
      if (slide && old) { // 走りだすとき、部品がすべって消えるまで残しておく
        old.hidden = false;
        old.classList.add('leaving');
        leaveTimer = setTimeout(() => {
          old.classList.remove('leaving');
          old.hidden = current !== old.id.replace('screen-', '');
        }, 340);
      }
      $('app').dataset.screen = name;
      $('hud').hidden = !['run', 'pause', 'offer'].includes(name);
      $('btn-pause').hidden = name !== 'run';
      if (name !== 'run') {
        $('coach').hidden = $('btn-skip').hidden = $('controls').hidden = true;
        $('countdown').hidden = true;
      }
      if (name === 'rest' || name === 'clear') for (const n of $('banner').querySelectorAll('.word')) n.remove(); // 走っていたときの札を、パネルのうしろに残さない
      if (focus) $(focus).focus({ preventScroll: true });
      else document.activeElement?.blur?.();
    },

    /** かくれていない所に みくちゃんを置くための余白 (px) */
    insets() {
      const node = screens[current];
      const panel = node?.querySelector('.panel, .dock, .caption');
      const w = window.innerWidth;
      const h = window.innerHeight;
      const { offsetLeft: x0, offsetTop: y0 } = $('frame'); // 切り欠きの分
      if (!panel || node.classList.contains('dim')) return { left: 0, top: 0, right: 0, bottom: 0 };
      // 登場の動きの途中でも最後の位置が分かるよう、動きを含まない場所で測る
      const box = { left: x0 + panel.offsetLeft, top: y0 + panel.offsetTop, width: panel.offsetWidth };
      const beside = panel.offsetLeft > $('frame').clientWidth - panel.offsetLeft - panel.offsetWidth + 100; // 右に寄せてある
      const hint = node.querySelector('.hint');
      const top = node.querySelector('[data-top]');
      const topEdge = top ? y0 + top.offsetTop + top.offsetHeight : 0;
      // ヒントの文字が足もとにあれば、その上に立たせる (横向きのスマホのタイトルだけは、左上のすみにある)
      const middle = (beside ? box.left : w) / 2 - x0;
      const under = hint?.offsetWidth > 0 && hint.offsetLeft < middle && hint.offsetLeft + hint.offsetWidth > middle && y0 + hint.offsetTop > topEdge;
      const floor = under ? y0 + hint.offsetTop : box.top;
      return beside
        ? { left: 0, top: topEdge, right: w - box.left, bottom: under ? h - floor : 0 }
        : { left: 0, top: topEdge, right: 0, bottom: h - floor };
    },

    look({ color }) {
      for (const b of all('[data-color]')) {
        const isOn = b.dataset.color === color;
        b.setAttribute('aria-checked', String(isOn));
      }
      const c = COLORS.find((x) => x.id === color);
      for (const p of all('[data-ability]')) p.textContent = c.abilityText;
    },
    wallet(shells) {
      for (const n of all('[data-shells], [data-wallet]')) n.textContent = number(shells);
    },
    /** いま選んでいる難しさ */
    mode(id) {
      for (const b of all('[data-mode]')) b.setAttribute('aria-checked', String(b.dataset.mode === id));
    },
    /** タイトルに出す、あつめた星 */
    stars(records) {
      $('stars-title').textContent = `${totalStars(records)}/${PLAYABLE.length * 3}`;
    },
    /** 新しく見てほしい物があるときだけ、小さな しるしをつける */
    news({ shop, missions }) {
      for (const b of all('[data-go="shop"], #btn-over-shop')) b.classList.toggle('new', shop);
      for (const b of all('[data-go="missions"]')) b.classList.toggle('new', missions);
    },
    /** スタートのボタンを、曲の拍に合わせてふくらませる。seconds = 曲の中の秒数 */
    beat(seconds) {
      const [pulse] = $('btn-start').getAnimations().filter((a) => a.animationName === 'beat');
      if (!pulse) return;
      const cycle = pulse.effect.getTiming().duration;
      const off = (((seconds * 1000 - pulse.currentTime) % cycle) + cycle) % cycle;
      if (Math.min(off, cycle - off) > 40) pulse.currentTime += off;
    },
    hint(text) {
      $('hint').textContent = text;
    },
    shopHint(text) {
      $('shop-hint').textContent = text;
    },
    settings(values) {
      for (const b of all('[data-toggle]')) b.setAttribute('aria-checked', String(values[b.dataset.toggle]));
      for (const b of all('[data-quality]')) b.setAttribute('aria-checked', String(b.dataset.quality === values.quality));
    },

    // ---- お店 ----
    /** picked: ためしている物の id。まだ買っていない物は、もう一度大きなボタンを押すまで買わない */
    hats(data, thumbs, picked) {
      $('pane-hats').replaceChildren(...HATS.map((h) => {
        const owned = data.hats.includes(h.id);
        const worn = data.hat === h.id;
        const short = h.price - data.shells;
        const state = worn ? el('span', { className: 'state', textContent: 'つけてる' })
          : owned ? el('span', { className: 'state', textContent: 'もってる' })
            : short <= 0 ? price(h.price) : el('span', { className: 'state' }, iconEl('lock'), `あと ${number(short)}`);
        const b = el('button', { type: 'button', className: `hat${worn && !picked ? ' on' : ''}${picked === h.id ? ' picked' : ''}` }, thumbs[h.id] ?? '', el('span', { className: 'name', textContent: h.name.replace('ぼうし', '\u200bぼうし') }), state);
        if (worn) b.append(pomMark());
        b.dataset.hat = h.id;
        b.setAttribute('aria-pressed', String(worn));
        b.addEventListener('click', () => on.hat(h.id));
        return b;
      }));
    },
    powers(data, picked) {
      $('pane-powers').replaceChildren(...POWERS.map((kind) => {
        const lv = data.upgrades[kind];
        const cost = UPGRADE_PRICES[lv];
        const item = ITEMS[kind];
        const pips = el('span', { className: 'pips' }, ...item.durations.map((_, i) => el('u', { className: i <= lv ? 'on' : '' })));
        const state = cost === undefined ? el('span', { className: 'state' }, iconEl('check'), 'さいだい')
          : cost <= data.shells ? price(cost) : el('span', { className: 'state' }, iconEl('lock'), `あと ${number(cost - data.shells)}`);
        const b = el('button', { type: 'button', className: `power${picked === kind ? ' picked' : ''}` }, iconEl(kind),
          el('b', {}, item.name, pips), el('span', { className: 'text', textContent: `${item.durations[lv]}びょう ${item.text}` }), el('span', { className: 'cost' }, state));
        b.dataset.power = kind;
        b.addEventListener('click', () => on.power(kind));
        return b;
      }));
    },
    /** お店の大きなボタン。買う物を選んでいれば「かう」、なければ「できた！」 */
    shopMain(label, cost = null) {
      $('btn-shop').replaceChildren(label, ...(cost === null ? [] : [price(cost)]));
    },

    /** list: [{ id, progress, done }] */
    missions(list, finishedCount) {
      for (const box of all('[data-missions]')) {
        box.replaceChildren(...list.map(({ id, progress, done }) => {
          const m = missionById(id);
          return el('li', { className: `mission${done ? ' done' : ''}` },
            el('span', { textContent: m.text }), price(m.reward), yarn(progress / m.goal),
            done ? el('span', { className: 'num' }, iconEl('check'), 'できた！') : el('span', { className: 'num', textContent: `${number(progress)}/${number(m.goal)}` }));
        }));
      }
      $('mission-count').replaceChildren('できた ミッション ', el('b', { textContent: number(finishedCount) }));
    },

    /** mode: 見ている難しさ、latest: いま走った回の時刻 (色をつける) */
    records(mode, { top, bestDist }, latest) {
      for (const d of DIFFICULTIES) $(`tab-${d.id}`).setAttribute('aria-selected', String(d.id === mode));
      $('records').setAttribute('aria-labelledby', `tab-${mode}`);
      $('records').scrollTop = 0;
      $('record-best').replaceChildren('いちばん とおく ', el('b', { textContent: `${number(bestDist)}m` }));
      $('records').replaceChildren(...(top.length ? top.map((r, i) => {
        const day = new Date(r.at);
        return el('li', { className: r.at === latest ? 'me' : '' },
          el('span', { className: 'rank', textContent: i + 1 }), paintPom(el('span', { className: 'pom' }), r.color),
          el('span', { className: 'points', textContent: number(r.score) }),
          el('span', { className: 'sub', textContent: `${number(r.dist)}m　${day.getMonth() + 1}/${day.getDate()}` }));
      }) : [el('li', { className: 'empty', textContent: 'まだ きろくが ないよ。はしってみよう！' })]));
    },

    // ---- ステージ ----
    /** ステージえらび。id: いま選んでいる面 */
    stages(records, id) {
      const stage = stageById(id);
      const open = isOpen(records, stage);
      for (const w of GROUPS) $(`tab-stage-${w}`).setAttribute('aria-selected', String(w === stage.group));
      const bar = $('stage-tabs');
      const tab = $(`tab-stage-${stage.group}`);
      bar.scrollLeft = tab.offsetLeft - bar.offsetLeft - (bar.clientWidth - tab.offsetWidth) / 2; // 選んだ場所を、見える所へ
      $('star-total').textContent = `${totalStars(records)}/${PLAYABLE.length * 3}`;
      $('stage-row').replaceChildren(...stagesOf(stage.group).map((s) => {
        const can = isOpen(records, s);
        const b = el('button', { type: 'button', className: `stage${s.bonus ? ' bonus' : ''}` }, can ? el('b', { textContent: s.label }) : iconEl('lock'), el('span', { className: 'stars' }, ...stars((n) => hasStar(records, s, n))));
        b.setAttribute('role', 'radio');
        b.setAttribute('aria-checked', String(s === stage));
        b.setAttribute('aria-label', `ステージ ${s.label} ${can ? `ほし ${starsOf(records, s)}こ` : 'まだ あいていない'}`);
        b.dataset.stage = s.id;
        b.addEventListener('click', () => on.stage(s.id));
        return b;
      }));
      $('stage-name').textContent = stage.name;
      $('stage-goals').replaceChildren(...(open ? goalRows(stage, (n) => hasStar(records, stage, n)) : [el('li', { className: 'goal shut', textContent: 'ひとつ まえの ステージを クリアすると あそべるよ' })]));
      if (open && stage.boss) $('stage-goals').prepend(el('li', { className: 'goal tip' }, iconEl(stage.boss.icon), el('span', { textContent: stage.boss.tip })));
      if (open && stage.bonus) $('stage-goals').prepend(el('li', { className: 'goal tip' }, iconEl(stage.bonus === 'fever' ? 'fever' : 'shell'), el('span', { textContent: stage.bonus === 'fever' ? 'ずっと おおきいまま。ぜんぶ はじきとばそう！' : 'じゃまな 物は なし。貝がら とりほうだい！' })));
      $('btn-stage').disabled = !open;
    },
    /** ひとやすみの画面に、めあてを出す (ミッションのかわり) */
    stageGoals(stage, records, stats) {
      for (const box of all('[data-missions]')) box.replaceChildren(...goalRows(stage, (n) => hasStar(records, stage, n) || (n > 0 && stats[stage.stars[n].stat] >= stage.stars[n].goal), (g) => stats[g.stat]));
    },
    /** 走りおわり。got: この回で取った星、left: ボスに あと何回 (まだ会っていなければ 0)、meters: 道の のこり何 m、main: 大きなボタンの文字 */
    resultLabel(text) { $('btn-clear-main').textContent = text; },
    clear({ stage, records, stats, got, left, meters, shells, main }) {
      const ok = got > 0;
      $('clear-stage').textContent = `${stage.label} ${stage.name}`;
      $('clear-title').textContent = ok ? (stage.boss ? 'ボスに かった！' : 'クリア！') : left ? `おしい！ あと ${left}かい` : meters > 0 ? `おしい！ あと ${number(meters)}m` : 'おしい！';
      $('clear-title').classList.toggle('miss', !ok);
      $('clear-stars').hidden = !ok;
      $('clear-stars').setAttribute('aria-label', `ほし ${starsOf(records, stage)}こ`);
      $('clear-stars').replaceChildren(...stars((n) => hasStar(records, stage, n)));
      $('clear-goals').replaceChildren(...goalRows(stage, (n) => hasStar(records, stage, n), (g) => stats[g.stat]));
      $('clear-shells').textContent = number(shells);
      this.resultLabel(main);
      $('btn-clear-again').hidden = !ok; // しっぱいのときは、大きなボタンが もう一回
      screens.clear.querySelector('.scroll').scrollTop = 0;
    },

    /**
     * 世界を 1 つ走りきった。here: いまの世界の番号、missed: 文字を見つけられず、もう一度おなじ世界へ
     * story: お話のとちゅうか、found: 見つけた文字の数
     */
    rest({ here, missed, story, found, shells }) {
      const left = WORLDS.length - 1 - here;
      $('rest-place').textContent = WORLDS[here].name;
      $('rest-trail').replaceChildren(...WORLDS.map((w, i) => {
        const dot = el('li', { className: i < here ? 'done' : i === here ? 'done here' : '' }, el('span', { textContent: PLACES[w.id].split('の ')[0] }));
        dot.dataset.world = w.id;
        return dot;
      }));
      $('rest-trail').setAttribute('aria-label', `${WORLDS.length}の せかいの ${here + 1}ばんめ`);
      const next = WORLDS[(here + 1) % WORLDS.length].name;
      $('rest-next').textContent = missed ? 'もじが まだ みつからない。もういちど さがそう！' : !left ? 'せかいを ひとまわり！' : story ? `うみまで あと ${left}つ。つぎは ${next}` : `つぎは ${next}`;
      $('rest-tag').hidden = !story;
      if (story) fillNametag($('rest-tag'), found);
      $('rest-shells').textContent = number(shells);
      $('btn-rest').textContent = missed ? 'もういちど さがす！' : 'つぎへ すすむ！';
      screens.rest.querySelector('.scroll').scrollTop = 0;
    },

    // ---- お話 ----
    /** とりもどした数 */
    found(count) {
      for (const node of all('[data-nametag]')) fillNametag(node, lettersOf(count));
      $('over-quest').hidden = isFinished(count);
      $('over-quest').querySelector('b').textContent = homeOf(count);
    },
    /** 場面の 1 行。tag = なふだの文字の数、fresh = いま ぬいつけた文字 */
    line({ text, speaker, tag, far = false }, fresh = -1) {
      $('memory').hidden = !far; // 回想の小窓
      $('caption-text').replaceChildren(...[...text].map((c) => (c === ' ' ? c : el('span', { textContent: c })))); // 札の大きさは、はじめから全部の文字で決める。空白を包むと、折り返した行が ずれる
      $('caption').classList.toggle('mine', speaker === 'miku');
      $('caption').classList.toggle('owner', speaker === 'owner');
      $('speaker').textContent = speaker === 'owner' ? 'こうほうちゃん' : 'みくちゃん';
      if (fresh >= 0 || !$('story-tag').firstChild || $('story-tag').querySelectorAll('.on').length !== tag) {
        $('story-tag').classList.toggle('torn', tag === 0);
        fillNametag($('story-tag'), tag, fresh);
      }
    },
    /** せりふを n 文字目まで出す */
    typed(n, mouth) {
      const memory = $('memory');
      if (!memory.hidden) memory.dataset.mouth = mouth;
      $('caption-text').childNodes.forEach((c, i) => c.classList?.toggle('on', i < n));
    },
    /** 走っている途中で、お話の文字を見つけた */
    foundLetter(index, text) {
      const node = el('div', { className: 'nametag' });
      fillNametag(node, index + 1, index);
      api.banner(el('div', { className: 'found' }, node, el('b', { textContent: text })));
    },

    // ---- 走っているとき ----
    /** stage: ステージのときだけ渡す。文字のかわりに、星の めあてを出す */
    startHud(buttons, stage = null, legs = false) {
      for (const k of Object.keys(shown)) delete shown[k];
      $('score-label').textContent = stage ? `${stage.label} てんすう` : 'てんすう';
      $('letters').hidden = Boolean(stage);
      $('targets').hidden = !stage;
      $('meters-head').textContent = legs ? 'ゴールまで ' : '';
      $('boss').hidden = true;
      $('way').hidden = true;
      if (stage?.boss) $('boss-name').textContent = stage.boss.name;
      $('targets').replaceChildren(...(stage ? stage.stars.slice(1).map((g) => el('span', { className: 'target' }, iconEl('star'), el('span', { textContent: TARGET_NAMES[g.stat] }), el('b'))) : []));
      $('pops').querySelectorAll('.pop').forEach((p) => p.getAnimations().forEach((a) => a.cancel()));
      $('banner').replaceChildren();
      $('controls').hidden = !buttons;
      $('app').toggleAttribute('data-buttons', buttons);
    },
    hud(s) {
      put('score', Math.floor(s.score), (v) => fitNumber($('score'), number(v)));
      const end = Math.min(s.goal, s.arrive ?? Infinity);
      if (s.stage) put('meters-head', s.arrive < Infinity ? 'ボスまで ' : s.goal < Infinity ? 'あと ' : '', (v) => { $('meters-head').textContent = v; });
      put('meters', Math.max(0, end < Infinity ? Math.ceil(end - s.dist) : Math.floor(s.dist)), (v) => { $('meters').textContent = number(v); });
      s.stage?.stars.slice(1).forEach((g, i) => put(`target${i}`, Math.min(g.goal, s.stats[g.stat]), (v) => {
        const node = $('targets').children[i];
        node.classList.toggle('done', v >= g.goal);
        node.lastChild.textContent = `${v}/${g.goal}`;
      }));
      put('charms', s.charms ?? -1, (v) => {
        $('charms').hidden = v < 0;
        $('charms').setAttribute('aria-label', `おまもり ${Math.max(0, v)}こ`);
        $('charms').replaceChildren(...(v < 0 ? [] : Array.from({ length: CHARM.max }, (_, i) => el('span', { className: i < v ? 'on' : '' }, iconEl('charm')))));
      });
      put('sea', s.telling && s.goal < Infinity ? Math.ceil(seaLeft(s) / 10) * 10 : -1, (v) => {
        $('sea').hidden = v < 0;
        $('sea-left').textContent = v ? `${number(v)}m` : 'ついた！';
      });
      if (s.stage?.boss) {
        put('boss', s.boss ? s.boss.hp : s.arrive < Infinity ? -1 : 0, (v) => {
          $('boss').hidden = v < 0; // 出てくるまでは かくしておく
          $('boss-hp').replaceChildren(...Array.from({ length: s.stage.boss.hp }, (_, i) => el('span', { className: i < v ? 'on' : '' }, iconEl(s.stage.boss.icon))));
          $('boss').classList.toggle('done', !v);
        });
        const b = s.boss; // 戦い方。戦っている間は、ずっと出しておく
        put('way', !b || b.leaving || s.phase !== 'run' ? '' : b.last ? 'ボスを ジャンプで ふんづけろ！' : b.wait > 0 ? '' : s.stage.boss.calls[trickOf(b)] ?? s.stage.boss.calls[0], (v) => {
          $('way').hidden = !v;
          if (!v) return;
          $('way-icon').replaceChildren(iconEl(b.last ? 'up' : s.stage.boss.icon));
          $('way-text').textContent = v;
        });
      }
      put('shells', s.stats.shells, (v) => { $('hud-shells').textContent = number(v); });
      put('letters', s.letters, (v) => letterBoxes.forEach((b, i) => {
        b.className = i < v ? 'got' : i === v ? 'next' : '';
      }));
      for (const kind of POWERS) {
        const p = s.powers[kind];
        const { node, circle } = rings[kind];
        put(`${kind}on`, Boolean(p), (v) => { node.hidden = !v; });
        if (!p) continue;
        put(kind, Math.round((p.left / p.total) * 200), (v) => { circle.style.strokeDashoffset = 1 - v / 200; });
        put(`${kind}end`, p.left < 1.5, (v) => node.classList.toggle('ending', v));
      }
      const { multiplier, left } = s.combo;
      put('combo', multiplier, (v) => {
        $('combo').hidden = v < 2;
        $('combo-x').textContent = v;
        $('combo').classList.remove('bump');
        void $('combo').offsetWidth;
        $('combo').classList.add('bump');
      });
      if (multiplier > 1) put('comboLeft', Math.round((left / COMBO.window) * 40), (v) => { $('combo-bar').style.transform = `scaleX(${Math.min(1, v / 40)})`; });
    },
    /** 物の上につける札。text が null なら消す */
    tag(text, at) {
      const node = $('tag');
      if (Boolean(text) === node.hidden) node.hidden = !text;
      if (!text) return;
      if (node.textContent !== text) node.textContent = text;
      const half = node.offsetWidth / 2;
      const x = Math.min(window.innerWidth - half - 8, Math.max(half + 8, at.x));
      const y = Math.max(plates() + node.offsetHeight + 20, at.y);
      node.style.visibility = y > window.innerHeight * 0.66 ? 'hidden' : ''; // 札がいっぱいで、物の上に置けない
      node.style.transform = `translate(${x - half}px, ${y - node.offsetHeight - 12}px)`;
    },
    pop(text, { x, y }, kind = '') {
      // 続けて出たときは、重ならないように上へずらす
      const now = performance.now();
      const age = now - lastPop.at;
      const lastY = lastPop.y - Math.min(1, age / 530) * 34; // 前の文字の、いまの高さ
      const tall = lastPop.lines * 30 + 8;
      if (age < 640 && Math.abs(y - lastY) < tall && Math.abs(x - lastPop.x) < 190) y = lastY - tall;
      lastPop = { at: now, x, y, lines: text.split('\n').length };
      const p = pops[popCursor];
      popCursor = (popCursor + 1) % pops.length;
      p.textContent = text;
      p.className = `pop ${kind}`;
      const half = p.offsetWidth / 2;
      const room = Math.min(half * 1.15 + 12, window.innerWidth / 2); // いちばん大きくなったとき (下の 1.15 倍) も、ふちが画面の端につかないように
      const px = Math.min(window.innerWidth - room, Math.max(room, x)) - half;
      p.getAnimations().forEach((a) => a.cancel());
      p.animate([
        { transform: `translate(${px}px, ${y}px) scale(0.5)`, opacity: 0 },
        { transform: `translate(${px}px, ${y - 22}px) scale(1.15)`, opacity: 1, offset: 0.2 },
        { transform: `translate(${px}px, ${y - 34}px) scale(1)`, opacity: 1, offset: 0.65 },
        { transform: `translate(${px}px, ${y - 64}px) scale(0.95)`, opacity: 0 },
      ], { duration: 820, easing: 'ease-out' });
    },
    /** 場面を切りかえる布。k = -1 (画面の外) 〜 0 (全部かくす) 〜 1 (反対がわの外)、null で片づける */
    wipe(k, side, world) {
      const node = $('wipe');
      node.hidden = k === null;
      if (k === null) return;
      if (world) node.dataset.world = world;
      node.style.transform = `translateX(${k * side * 100}%) skewX(${side * -10}deg)`;
    },
    worldName({ id, name }) {
      const plate = el('p', { className: 'world-name', textContent: name });
      plate.dataset.world = id;
      api.banner(plate);
    },
    /** low: ボスの顔にかからないよう、みくちゃんのすぐ上に出す */
    word(text, kind = '', low = false) {
      api.banner(el('p', { className: `word ${kind === 'gold' ? 'sun' : 'red'}${low ? ' low' : ''}`, textContent: text }));
    },
    missionDone(id, reward) {
      api.banner(el('div', { className: 'card' }, iconEl('check'), el('span', { textContent: missionById(id).text }), price(reward)));
    },
    banner(node) {
      const box = $('banner');
      box.append(node);
      node.addEventListener('animationend', () => node.remove());
      // 4 枚めからは古い札をはずす。お話の文字を見つけた札は、読み終わる前にはずさない
      while (box.children.length > 3) ([...box.children].find((n) => !n.classList.contains('found')) ?? box.firstChild).remove();
    },
    count(text, go = false) {
      $('countdown').hidden = !text;
      $('countdown').replaceChildren(...(text ? [el('span', { textContent: text, className: go ? 'go' : '' })] : []));
    },

    // ---- れんしゅう ----
    skippable(v) {
      $('btn-skip').hidden = !v;
    },
    /** text が空なら消す。waiting: 止まって操作を待っている */
    coach(move, text = '', waiting = false) {
      $('coach').hidden = !text;
      if (!text) return;
      $('coach').classList.toggle('wait', waiting);
      $('coach-hand').hidden = !move;
      $('coach-hand').dataset.move = move === 'stomp' ? 'jump' : move ?? '';
      if (!$('coach-hand').firstChild) $('coach-hand').innerHTML = HAND;
      $('coach-text').textContent = text;
    },

    // ---- つづき・けっか ----
    offer(cost, wallet) {
      $('offer-price').textContent = cost;
      api.wallet(wallet);
    },
    offerTime(left01, seconds) {
      put('offerSeconds', Math.ceil(seconds), (v) => { $('offer-seconds').textContent = v; });
      $('offer-time').style.transform = `scaleX(${left01})`;
    },
    result({ mode, score, best, dist, shells, stomps, badge, rank }) {
      for (const node of all('[data-over-mode]')) node.textContent = DIFFICULTIES.find((d) => d.id === mode).name;
      $('best-over').textContent = number(best);
      fitNumber($('final-score'), number(score));
      $('stat-dist').textContent = `${number(dist)}m`;
      $('stat-shells').textContent = number(shells);
      $('stat-stomps').textContent = number(stomps);
      $('over-badge').hidden = !badge;
      $('over-badge').textContent = badge ?? '';
      $('over-rank').textContent = rank ? `（いま ${rank}ばんめ）` : '';
      screens.over.querySelector('.scroll').scrollTop = 0;
    },

    // ---- 確認・お知らせ ----
    /** buttons: [{ label, text: 小さな説明, kind, value }]、focus: 選んでおく物の番号。押された value を返す (やめたら null) */
    ask({ title, text = '', image = null, buttons, focus = buttons.length - 1 }) {
      if (api.cancelDialog) return Promise.resolve(null);
      const returnFocus = document.activeElement;
      const behind = screens[current];
      if (behind) behind.inert = true; // Tab で確認画面の裏にあるボタンを押せないようにする
      $('dialog-title').textContent = title;
      $('dialog-text').textContent = text;
      $('dialog-text').hidden = !text;
      $('dialog-photo').hidden = !image;
      if (image) $('dialog-photo').src = image;
      screens.dialog.hidden = false;
      stack.push('dialog');
      return new Promise((resolve) => {
        const close = (value) => {
          screens.dialog.hidden = true;
          stack.pop();
          api.cancelDialog = null;
          if (behind) behind.inert = false;
          returnFocus?.focus?.({ preventScroll: true });
          resolve(value);
        };
        api.cancelDialog = () => close(null);
        $('dialog-buttons').classList.toggle('choices', buttons.some((b) => b.text));
        $('dialog-buttons').replaceChildren(...buttons.map(({ label, text: about, kind = '', value }) => {
          const b = el('button', { type: 'button', className: `btn ${kind || 'small'}` }, label, ...(about ? [el('small', { textContent: about })] : []));
          b.addEventListener('click', () => close(value));
          return b;
        }));
        $('dialog-buttons').children[focus].focus({ preventScroll: true });
      });
    },
    cancelDialog: null,
    toast(text) {
      const t = $('toast');
      t.hidden = true;
      // 画面の部品のあいだに並べて入れる。上に重ねないので、何もかくさない
      const home = screens[api.current] ?? $('frame');
      home.insertBefore(t, home.querySelector(':scope > .hint, :scope > .panel'));
      t.textContent = text;
      void t.offsetWidth;
      t.hidden = false;
      clearTimeout(toastTimer);
      toastTimer = setTimeout(() => { t.hidden = true; }, 2200);
    },
    flash() {
      $('flash').hidden = true;
      void $('flash').offsetWidth;
      $('flash').hidden = false;
      setTimeout(() => { $('flash').hidden = true; }, 380);
    },
    blurTouch() {
      document.activeElement?.blur?.();
    },

    /** コントローラーで遊んでいる間は、選んでいるボタンに いつも印をつける */
    padMode(on) {
      $('app').classList.toggle('pad', on);
    },
    /** いちばん大事なボタンを選ぶ */
    focusMain() {
      const list = all('button:not(:disabled)', screens[api.current]).filter((b) => b.offsetParent);
      (list.find((b) => b.classList.contains('primary')) ?? list[0])?.focus({ preventScroll: true });
    },
    /** 選んでいるボタンを押す。何も選んでいなければ、まず選ぶ */
    pressFocus() {
      const now = document.activeElement;
      if (now?.matches('button') && screens[api.current]?.contains(now) && now.offsetParent) now.click();
      else api.focusMain();
    },

    /** 矢印キーで、その向きにある近くのボタンへ移る */
    moveFocus(key) {
      const root = screens[api.current];
      const list = all('button:not(:disabled)', root).filter((b) => b.offsetParent);
      if (!list.length) return;
      const now = document.activeElement;
      if (!list.includes(now)) {
        api.focusMain();
        return;
      }
      const center = (b) => {
        const r = b.getBoundingClientRect();
        return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
      };
      const from = center(now);
      const [ux, uy] = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[key];
      let best = null;
      let bestCost = Infinity;
      for (const b of list) {
        const c = center(b);
        const along = (c.x - from.x) * ux + (c.y - from.y) * uy;
        const across = Math.abs((c.x - from.x) * uy) + Math.abs((c.y - from.y) * ux);
        if (along < 4) continue;
        const cost = along + across * 2.2 + (across > along ? 5000 : 0); // ななめ 45 度より外は、ほかに ないときだけ
        if (cost < bestCost) [best, bestCost] = [b, cost];
      }
      best?.focus();
    },
  };
  return api;
}
