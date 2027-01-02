// 組み立て役。ルール (sim / playground)・絵 (view)・画面 (ui)・音 (audio)・保存 (save) をつなぐ。
//
// いまの場面は screen の 1 つだけで決まる:
//   loading → title ⇄ shop / missions / records / settings
//             title → run ⇄ pause、run → offer → run | over、over → run | title | shop
//             title ⇄ stages → run → clear → run | stages | title (ステージは offer と over のかわりに clear)
//             お話の場面 (story) は、はじめての run の前と、文字を見つけた run のあと
//             最後の場面のあとは end (おしまい) → run | over | title

import { keepFresh } from './update.js';
import { CHARM, CONTINUE_PRICES, DIFFICULTIES, HATS, HINTS, ITEMS, LETTERS, OBSTACLES, PHYSICS, UPGRADE_PRICES, WORLDS, WORLD_LENGTH, STORAGE } from './config.js';
import { createRun, paceOf, isDusk, worldAt, worldIndexAt } from './sim.js';
import { createPlayground } from './playground.js';
import { openSave, POWERS } from './save.js';
import { createGamepad } from './gamepad.js';
import { createInput } from './input.js';
import { createUi, number } from './ui.js';
import { createView, KNOCK_BACK } from './view.js';
import { createReactions, dustColor } from './reactions.js';
import { createLobby, createWipe } from './lobby.js';
import { createTheater } from './theater.js';
import { BEAT } from './movie.js';
import { openingOf } from './openings.js';
import { createCaption } from './caption.js';
import { SCENES, foundBy, lettersOf, nextPieceOf, questOf, unseenScenes } from './story.js';
import { HELP_AFTER, allCleared, beatBossOf, earned, isCleared, isOpen, resultTarget, reachedBoss, stageById, stagesOf, ROUTE } from './stages.js';
import { paintLogo } from './logo.js';
import { prepareAudio, unlockAudio, isAudioRunning, setSfxOn, setBgmOn, hushBgm, sfx, bgm } from './audio.js';

const OFFER_TIME = 7;
const RESUME_STEP = 0.5;
const STORY_SLOW = 0.6; // お話の文字を見つけたとき、何秒ゆっくりになるか
const HOME_AFTER = 2.6; // 最後の文字の ことばを読み終わるくらい (秒)

function browserStorage() {
  try {
    if (import.meta.env.DEV && location.hash !== '#save') return undefined; // 手元で立ち上げたときは、いつも まっさらから始める。記録の点検だけ #save を付けて開く
    return window.localStorage;
  } catch {
    return undefined; // 保存を禁止している設定
  }
}

const save = openSave(browserStorage());
const canvas = document.getElementById('scene');
const calmQuery = window.matchMedia('(prefers-reduced-motion: reduce)');

let screen = 'loading';
let view = null;
let react = null; // 出来事に絵で反応する (reactions.js)
let lobby = null; // タイトルの後ろで流れるムービー (lobby.js)
let theater = null; // お話の場面 (theater.js)
let run = null;
let toy = null;
let hitStop = 0;
let resumeLeft = 0; // ひとやすみ明けの 3・2・1
let storyLeft = 0; // お話の文字を見つけたあと、時間がゆっくりになる残り
let homeLeft = 0; // 最後の文字を見つけてから、おかえりの場面へ行くまでの残り
let offerLeft = 0;
let banked = 0; // この回の貝がらのうち、もう財布に入れたぶん
let doneAtStart = []; // この回を始める前に達成していたミッション
let lastRunAt = 0;
let backTo = 'title';
let picking = null; // ステージえらびで、いま選んでいる面。走っている面は run.state.stage
let misses = {}; // 面の id → つづけて しっぱいした数。何回かつづいたら、あわバリアを わたす
let usingKeys = !window.matchMedia('(pointer: coarse)').matches;
let usingPad = false; // コントローラーで遊んでいる (usingKeys も true)
let deafUntil = 0; // この時刻まで、コントローラーの けってい を数えない
const queue = []; // 次のコマで sim に渡す操作
let missionsSeen = save.data.missions.done.length; // ミッションの画面で、もう見た「できた」の数

const buzz = (pattern) => {
  if (!save.data.settings.vibration) return;
  if (usingPad) pad.rumble(pattern);
  else navigator.vibrate?.(pattern);
};

// ---------------------------------------------------------------------------
// 画面の切りかえ
// ---------------------------------------------------------------------------

const ui = createUi({
  start: () => pressTitle(),
  restart: () => {
    if (!run?.state.stage) return pressStart();
    // 設定から「れんしゅう」を選んだ回も、途中でやり直すときは練習から
    return startStage(run.state.stage, { tutorial: run.state.phase === 'tutorial' });
  },
  startStage: () => startStage(picking),
  stage: chooseStage,
  stageChapter: (id) => chooseStage((save.currentStage.group === id ? save.currentStage : stagesOf(id)[0]).id),
  nextLeg,
  endLegs: () => {
    sfx.uiTap();
    finishRun();
  },
  clearMain: () => {
    save.sync();
    const target = resultTarget(picking, won, save.data.stages);
    if (target) startStage(target);
    else openPanel('stages');
  },
  tutorial: () => pressStart({ tutorial: true }),
  mode: chooseMode,
  endRun: () => {
    sfx.uiTap();
    (afterEnd.run ?? afterEnd.result)();
  },
  storyNext: () => nextLine(),
  storySkip: () => {
    sfx.uiTap();
    theater.skip();
  },
  recordTab: (id) => {
    sfx.uiTap();
    ui.records(id, save.data.records[id], lastRunAt);
  },
  skipTutorial: () => {
    sfx.uiTap();
    run.skipTutorial();
    finishTutorial();
  },
  pause,
  resume,
  quit: () => {
    sfx.uiBack();
    goTitle();
  },
  continueRun,
  giveUp: () => {
    sfx.uiBack();
    finishRun();
  },
  share: shareResult,
  photo: takePhoto,
  go: openPanel,
  back: closePanel,
  color: chooseColor,
  hat: chooseHat,
  power: choosePower,
  shopMain: pressShopMain,
  setting: changeSetting,
  reset: resetData,
  tab: () => {
    sfx.uiTap();
    pick(null);
  },
});

const input = createInput({
  canvas,
  buttons: [...document.querySelectorAll('#controls .ctl')],
  mode: () => {
    if (ui.cancelDialog) return null;
    if (screen === 'run') return 'play';
    if (screen === 'title') return 'toy';
    return screen === 'shop' ? 'spin' : null;
  },
  onAction: (action) => {
    if (screen === 'title') lobby.touch();
    queue.push(action);
  },
  onTap: touchTitle,
  onSpin: (dx) => view.dragSpin(dx * 0.012),
  onPoint: (x) => screen === 'title' && view.lookAt((x / view.size.width) * 2 - 1),
});

/** options: { focus: 選んでおくボタン, slide: 前の画面の部品をすべらせて消す } */
function showScreen(name, options) {
  if (screen === 'story' && name !== 'story') {
    typing = null;
    sfx.storyLine();
  }
  if (screen === 'clear' && name !== 'clear') sfx.leaveClear();
  hushBgm(name === 'story');
  if (name !== 'run') sfx.air(null);
  // ぶつかる直前の連打で、つづきの貝がらを はらったり、けっかを飛ばしたりしないように
  if ((screen === 'run' && name !== 'pause') || name === 'end') deafUntil = performance.now() + 700;
  screen = name;
  ui.show(name, options);
  if (usingPad && !options?.focus && !['run', 'story'].includes(name)) ui.focusMain();
  input.clear();
  queue.length = 0;
  layout();
}

/** パネルにかくれていない所へ、みくちゃんを入れる */
function layout() {
  if (!view) return;
  view.setFree(ui.insets());
  toy?.setWidth(view.playWidth());
}
window.addEventListener('resize', () => requestAnimationFrame(layout));

function refresh() {
  const { data } = save;
  missionsSeen = Math.min(missionsSeen, data.missions.done.length); // 全部けしたときと、ミッションが 1 周したときは、数が減る
  ui.look(data);
  ui.wallet(data.shells);
  ui.mode(save.mode);
  ui.stars(data.stages);
  ui.settings(data.settings);
  ui.found(data.story.found);
  ui.news({
    shop: HATS.some((h) => !data.hats.includes(h.id) && h.price <= data.shells) || POWERS.some((k) => UPGRADE_PRICES[data.upgrades[k]] <= data.shells),
    missions: data.missions.done.length > missionsSeen,
  });
}

let switchVersion = () => {}; // 新しい版が届いていたら切り替える

function goTitle({ resumeMovie = false } = {}) {
  clearTimeout(tuneLater);
  bankShells();
  run = null;
  toy = null;
  showScreen('title');
  refresh();
  bgm.play('title');
  bgm.muffle(false);
  lobby.open({ color: save.data.color, calm: calmQuery.matches, from: resumeMovie ? null : 0, covered: !resumeMovie });
  switchVersion();
}

// 開始位置が画面の外、または用意待ちのあいだは静かにする。起動時の幕開けも除く。
let wipePending = false;
let wipeCovered = false;
const wipe = createWipe((k, side, world) => {
  ui.wipe(k, side, world);
  // お話から走り出すときは、同じ布が閉じたまま start がもう一度呼ばれる。
  if (world && !(wipeCovered && k === 0)) wipePending = document.documentElement.dataset.ready === 'true';
  wipeCovered = k === 0;
  if (!wipePending || k === null || k === 0 || Math.abs(k) >= 0.9) return;
  wipePending = false;
  const cloth = document.getElementById('wipe');
  if (!cloth.hidden && cloth.getClientRects().length && getComputedStyle(cloth).visibility === 'visible') sfx.wipe();
});

/** タイトルの曲が、いま何拍目か。鳴っていなければ null */
function musicBeat() {
  const { deck } = bgm;
  if (deck?.name !== 'title' || !isAudioRunning()) return null;
  const { context } = deck.gain;
  const now = context.currentTime - (context.outputLatency || 0);
  return now < deck.at ? null : (deck.pos + (now - deck.at) * deck.rate) / BEAT;
}

/** ムービーから遊び場へ */
function openToy(at) {
  toy = createPlayground({ seed: Date.now(), color: save.data.color, width: view.playWidth(), at });
  hints.restart();
}

function openPanel(name) {
  sfx.uiTap();
  backTo = screen === 'over' ? 'over' : 'title';
  if (name === 'stages') {
    bankShells();
    save.sync();
    // クリア後に「ステージ」から始めるときも、大きなボタンと同じ次の面を選ぶ。
    picking = screen === 'clear' ? resultTarget(picking, won, save.data.stages) ?? save.currentStage : save.currentStage;
    showPicked();
  }
  if (backTo === 'title') {
    lobby.close();
    view.enter('result');
    view.miku.setMood('normal');
  }
  if (name === 'shop') {
    if (backTo === 'over') bankShells();
    view.enter('shop');
    view.miku.setMood('happy');
    picked = null;
    fillShop(true);
    ui.shopHint(usingPad ? 'L・R で くるくる まわせるよ' : usingKeys ? 'ドラッグで くるくる まわせるよ' : 'ゆびで くるくる まわせるよ');
  }
  if (name === 'missions') missionsSeen = save.data.missions.done.length;
  if (name === 'missions') ui.missions(save.data.missions.slots.map((m) => ({ ...m, done: false })), save.data.missions.done.length);
  if (name === 'records') ui.records(save.mode, save.record, lastRunAt);
  showScreen(name);
  if (name === 'stages') ui.stages(save.data.stages, picking.id); // 選んだ章の見出しを見える所へ動かすので、画面を出してから
  refresh();
}

function closePanel() {
  sfx.uiBack();
  if (screen === 'shop') pick(null); // ためしていた物は、もとに戻す
  if (screen === 'shop') view.miku.setMood('normal');
  if (backTo !== 'over') {
    // けっか → ステージえらび → タイトルでも走りを終える。タイトルから開いたときだけ、ムービーの続きへ
    goTitle({ resumeMovie: !run });
    return;
  }
  view.enter('result');
  showScreen('over', { focus: usingKeys ? 'btn-retry' : undefined });
  refresh();
}

// ---------------------------------------------------------------------------
// 1 回のプレイ
// ---------------------------------------------------------------------------

/** スタートのボタン。つぎの面から、一本道で進む */
function pressStart(options) {
  save.sync();
  if (!options?.tutorial && allCleared(save.data.stages)) {
    if (unseen().length) return tell({ result: goTitle });
    return openPanel('stages');
  }
  startStage(save.currentStage, options);
}

/** タイトル・ミッション・きろくの「スタート！」は、同じ続きから遊べるようにする */
async function pressTitle() {
  if (save.sync()) refresh();
  const { stages } = save.data;
  if (screen === 'over' || !ROUTE.some((s) => isCleared(stages, s))) return pressStart();
  const complete = allCleared(stages);
  // 最後のボスに勝ってから結末の途中で閉じた場合は、再戦させずに結末を流す。
  if (complete && unseen().length) return pressStart();
  sfx.uiTap();
  const name = ({ label, name: text }) => `${label} ${text}`;
  const from = await ui.ask({
    title: 'どこから あそぶ？',
    buttons: [
      complete
        ? { label: 'ステージを えらぶ', text: 'ぜんぶ クリアしたよ！', kind: 'choice primary', value: 'stages' }
        : { label: 'つづきから', text: name(save.currentStage), kind: 'choice primary', value: 'on' },
      { label: 'さいしょから', text: name(ROUTE[0]), kind: 'choice', value: 'first' },
    ],
    focus: 0,
  });
  if (from === 'stages') return openPanel('stages');
  if (from === 'on') return pressStart();
  if (from !== 'first') return undefined;
  const ok = await ui.ask({
    title: 'さいしょから あそぶ？',
    text: 'ほしと おはなしは、はじめに もどるよ。貝がらと ぼうしは、そのままだよ。',
    buttons: [{ label: 'やめる', value: false }, { label: 'さいしょから', kind: 'primary', value: true }],
    focus: 0,
  });
  if (!ok) return undefined;
  save.restart();
  misses = {};
  refresh();
  return pressStart();
}

function chooseMode(id) {
  sfx.uiTap();
  save.update((d) => { d.mode = id; });
  refresh();
  if (screen === 'title') hints.say(DIFFICULTIES.find((d) => d.id === id).text);
}

// ---- お話 ----

/** まだ見ていない場面の番号 */
function unseen(stage, cleared = false) {
  const { found, seen } = save.data.story;
  const through = stage ? foundBy(0, (chapter) => reachedBoss(stage, chapter, cleared)) : found;
  return unseenScenes(Math.min(found, through), seen).map((s) => SCENES.indexOf(s));
}

/** その場面で ぬいつける文字の番号。第 1 章の場面だけで、ほかは -1 */
const sewn = (index) => (index > 0 && index <= LETTERS.length ? index - 1 : -1);

/** 場面を流してから after を呼ぶ。流す物がなければ、すぐ呼ぶ */
function playStory(list, after) {
  if (!list.length) {
    after();
    return;
  }
  const { tag, speaker } = (SCENES[list[0]] ?? list[0]).beats[0];
  ui.line({ text: '', speaker, tag: sewn(list[0]) >= 0 ? tag - 1 : tag ?? lettersOf(save.data.story.found) }); // 新しい文字は、このあと ぬいつける
  showScreen('story');
  bgm.play('title');
  bgm.muffle(false);
  theater.play(list, {
    color: save.data.color,
    calm: calmQuery.matches,
    onOpen: () => {
      lobby.close();
      toy = null;
    },
    onDone: after,
  });
}

let afterEnd = null; // おしまいの画面から行ける所 { run, result }

/** まだ見ていない場面と、also (その面の前の お話) を流してから、次へ進む。お話が終わったら、おしまいの画面を出す */
function tell(next, also = null, memories = unseen()) {
  const list = [...new Set([...memories, also])].filter((scene) => scene !== null);
  const ended = list.includes(SCENES.length - 1);
  playStory(list, () => {
    if (ended) showEnd(next);
    else (next.run ?? next.result)();
  });
}

function showEnd(next) {
  afterEnd = next;
  view.resetThings();
  view.enter('result', { cut: true });
  view.miku.setMood('happy');
  showScreen('end', { focus: usingKeys ? 'btn-end-run' : undefined });
  refresh();
  view.cheer(3);
  view.fx.confetti(0, 2, 0.6, 200);
}

let typing = null;

/** さわられた。文字が出ている途中なら ぜんぶ出し、出おわっていれば次の行へ */
function nextLine() {
  if (!typing || typing.done) return theater.next();
  typing.finish();
}

function onStoryLine(beat, { index, line }) {
  const fresh = line === 0 ? sewn(index) : -1;
  ui.line({ ...beat, tag: beat.tag ?? lettersOf(save.data.story.found) }, fresh); // ステージの前の お話では、いま持っている文字を出す
  typing = createCaption(beat, { show: ui.typed, sound: sfx.type, calm: calmQuery.matches });
  layout();
  sfx.glide(beat.act === 'scatter'); // 風の音
  if (fresh >= 0) sfx.letter(fresh);
  const gift = line === 0 && index > 1 && index < SCENES.length - 1; // おみやげを もらう音
  sfx.storyLine(beat, gift, fresh >= 0);
  if (line === 0 && [LETTERS.length, SCENES.length - 1].includes(index)) sfx.lettersDone();
  if (beat.act === 'jump') view.fx.hearts(0, 1.5, 0.5, 4);
  if (beat.act === 'call') {
    sfx.good();
    view.fx.confetti(0, 2, 0.4, 70);
  }
}

// ---- ステージ ----

function chooseStage(id) {
  sfx.uiTap();
  picking = stageById(id);
  showPicked();
  ui.stages(save.data.stages, id);
}

/** 選んだ面の世界を、うしろに出す。まだ読めていなければ、読めてから替える */
function showPicked() {
  const { world, dusk } = picking;
  const selected = () => screen === 'stages' && picking.world === world && picking.dusk === dusk;
  const swap = () => {
    if (!selected() || (view.worldId === world && view.dusk === dusk)) return;
    // 布が閉じるまでに別の面を選んだら、前の選択で景色を上書きしない
    wipe.start(world, () => { if (selected()) showWorld(world, dusk); });
  };
  view.need(world).then(swap, (err) => console.warn('世界を読めませんでした', world, err));
}

function startStage(stage, options) {
  if (!stage || !isOpen(save.data.stages, stage)) return;
  picking = stage;
  const again = run?.state.stage === stage; // やり直しでは、同じ お話を くり返さない
  prepare(stage.world, stage.boss?.tricks ? stage.chapter : null); // お話のあいだに、つぎの街とボスを読んでおく
  tell({ run: () => startRun({ ...options, stage, seed: stage.seed }) }, again ? null : openingOf(stage), unseen(stage));
}

/** ゴールしたか、ぶつかって終わった */
function finishStage(cleared) {
  bankShells();
  const { stage, stats, dist } = run.state;
  const first = cleared && !save.data.stages[stage.id];
  const got = earned(stage, stats, cleared);
  const { fresh, reward } = save.recordStage({ id: stage.id, stars: got, score: run.state.score, missions: missionList(), doneAtStart });
  misses[stage.id] = cleared ? 0 : (misses[stage.id] ?? 0) + 1;
  if (cleared) save.update((d) => {
    d.story.found = foundBy(d.story.found, (chapter) => reachedBoss(stage, chapter, true) && beatBossOf(d.stages, chapter));
  });
  const memories = unseen(stage, cleared);
  const told = memories.length > 0;
  tell({ result: () => showClear({ stage, cleared, first, stats, dist, got, fresh, reward, told }) }, null, memories);
}

let won = false; // 結果画面の「つぎへ」と「もう一回」を区別する
function resultLabel() {
  const target = resultTarget(picking, won, save.data.stages);
  return !target ? 'ステージを えらぶ' : won ? `つぎへ！ ${target.label}` : 'もう一回！';
}

function showClear({ stage, cleared, first, stats, dist, got, fresh, reward, told }) {
  save.sync();
  picking = stage;
  won = cleared;
  ui.clear({ stage, records: save.data.stages, stats, got, left: run.state.boss?.hp ?? 0, meters: Math.ceil(stage.length - dist), shells: stats.shells + reward, main: resultLabel() });
  view.resetThings();
  view.enter('result', { cut: told });
  view.miku.setMood(cleared ? 'happy' : 'normal');
  showScreen('clear', { focus: usingKeys ? 'btn-clear-main' : undefined });
  refresh();
  bgm.muffle(false);
  clearTimeout(tuneLater);
  tuneLater = setTimeout(() => { if (['clear', 'stages'].includes(screen)) bgm.play('title'); }, 3000);
  if (!cleared) {
    sfx.gameOver();
    if (misses[stage.id] === HELP_AFTER) ui.toast('つぎは あわ つき！');
    return;
  }
  if (fresh) sfx.record();
  else sfx.good();
  sfx.clear(got, stats.shells + reward);
  view.cheer(3);
  view.fx.confetti(0, 2, 0.6, first && stage === ROUTE.at(-1) ? 200 : 90);
  if (first && stage === ROUTE.at(-1)) ui.toast('ぜんぶ クリアしたよ！');
}

/** 世界を 1 つ走りきった。ひとやすみして、つづけるか、おしまいにするかを選ぶ */
function restLeg() {
  if (homeLeft > 0) { // 最後の文字を、門のすぐ手前で見つけた。ひとやすみせず、おかえりへ
    finishRun();
    return;
  }
  bankShells();
  const { state: s } = run;
  const here = WORLDS.findIndex((w) => w.id === s.world);
  if (s.telling && !run.missed) save.update((d) => { d.story.at = Math.min(here + 1, WORLDS.length - 1); }); // つぎに遊ぶときも、ここから始まる
  ui.rest({ here, missed: run.missed, story: s.telling, found: save.data.story.found, shells: s.stats.shells });
  view.resetThings();
  view.enter('result');
  view.miku.setMood('happy');
  showScreen('rest', { focus: usingKeys ? 'btn-rest' : undefined });
  refresh();
  sfx.good();
  view.cheer(3);
  view.fx.confetti(0, 2, 0.6, 90);
}

function nextLeg() {
  if (screen !== 'rest') return;
  sfx.start();
  run.next();
  announced = called = 0;
  const { world, dist } = run.state;
  const dusk = isDusk(dist);
  view.enter('run', { cut: true, startDist: dist });
  if (view.ready(world)) {
    wipe.start(world, null, { covered: true });
    showWorld(world, dusk);
  } else wipe.start(world, () => showWorld(world, dusk), { covered: true, until: prepare(world) });
  view.miku.setMood('normal');
  showScreen('run');
  ui.startHud(save.data.settings.buttons, null, true);
  ui.hud(run.state);
  ready();
}

/** 走っているときの曲。ボス戦は、どのボスも同じ曲 */
const tuneOf = (s) => (s.boss ? 'boss' : s.world);

/** 世界を先に用意しておく。返り値は「用意が終わったか」をたずねる関数 (読めなかったときも、終わりにする) */
function prepare(world, boss = null) {
  let left = 0;
  const load = (what) => { left += 1; what.catch((err) => console.warn('読めませんでした', world, err)).finally(() => { left -= 1; }); };
  if (!view.ready(world)) load(view.need(world));
  if (boss && !view.bossReady(boss)) load(view.needBoss(boss));
  return () => !left;
}
/** 読めなかった世界は、いつでも出せる五反田の景色で走る */
const showWorld = (world, dusk, sight = null) => view.setWorld(view.ready(world) ? world : WORLDS[0].id, true, dusk, view.ready(world) ? sight : null);

function startRun({ tutorial = !save.data.tutorialDone, startDist = 0, seed = Date.now(), stage = null } = {}) {
  sfx.start();
  bankShells();
  const fromTitle = ['title', 'settings', 'missions', 'records', 'stages'].includes(screen);
  lobby.close();
  const { color, upgrades, missions, known } = save.data;
  doneAtStart = missions.done;
  run = createRun({ seed, color, mode: save.mode, upgrades, missions: missions.slots, bestDist: stage ? 0 : save.record.bestDist, known, tutorial, startDist, found: stage ? null : save.data.story.found, at: save.data.story.at, stage, help: Boolean(stage) && !stage.bonus && misses[stage.id] >= HELP_AFTER, charms: !stage?.bonus, legs: !stage });
  banked = 0;
  hitStop = resumeLeft = storyLeft = homeLeft = 0;
  announced = called = 0;
  const { world } = run.state;
  const dusk = Boolean(stage?.dusk);
  const boss = stage?.boss?.tricks ? stage.chapter : null;
  const show = () => showWorld(world, dusk, stage?.sight && { variant: stage.sight.variant, ahead: stage.sight.at - run.state.dist });
  if (fromTitle) {
    // カメラが後ろへ回りこむ間に走りだす。ちがう世界にいたときは、布の裏で替える
    view.enter('run', { startDist });
    if (view.worldId !== world || view.dusk !== dusk || stage?.sight || (boss && !view.bossReady(boss))) wipe.start(world, show, { until: prepare(world, boss) });
  } else {
    view.enter('run', { cut: true, startDist });
    if (view.ready(world) && !(boss && !view.bossReady(boss))) {
      wipe.start(world, null, { covered: true });
      show();
    } else wipe.start(world, show, { covered: true, until: prepare(world, boss) });
  }
  view.miku.setMood('normal');
  showScreen('run', { slide: fromTitle });
  ui.startHud(save.data.settings.buttons, stage, !stage);
  ui.hud(run.state);
  ui.skippable(tutorial);
  if (tutorial) {
    bgm.play('title');
    ui.coach(null, 'みくちゃん、しゅっぱつ！');
  } else {
    ready();
  }
}

function ready() {
  bgm.stop();
  ui.count('よーい');
}

function finishTutorial() {
  if (!save.data.tutorialDone) save.update((d) => { d.tutorialDone = true; });
  ui.skippable(false);
  ui.coach();
  ready();
  sfx.count(0);
}

function pause() {
  if (screen !== 'run' || !run || !['run', 'ready', 'tutorial'].includes(run.state.phase)) return;
  resumeLeft = 0;
  if (run.state.stage) ui.stageGoals(run.state.stage, save.data.stages, run.state.stats);
  else ui.missions(missionList(), save.data.missions.done.length);
  showScreen('pause', { focus: usingKeys ? 'btn-resume' : undefined });
  bgm.muffle(true);
  sfx.uiBack();
}

function resume() {
  if (screen !== 'pause') return;
  sfx.uiTap();
  showScreen('run');
  ui.startHud(save.data.settings.buttons, run.state.stage, !run.state.stage);
  ui.hud(run.state);
  bgm.muffle(false);
  if (run.state.phase === 'tutorial') {
    ui.skippable(true);
    if (run.state.tutorial.stage !== 'walk') coach(run.state.tutorial.stage === 'frozen');
  } else {
    resumeLeft = RESUME_STEP * 3;
    ui.count('3');
    sfx.count(3);
  }
}

const missionList = () => run.state.missions.map((m) => ({ id: m.id, progress: run.missionProgress(m), done: m.done }));

/** この回にひろった貝がらを財布へ入れる。途中でやめても失わない */
function bankShells() {
  if (!run) return;
  const fresh = run.state.stats.shells - banked;
  if (fresh <= 0) return;
  banked += fresh;
  save.bankShells({ shells: fresh, missions: missionList(), doneAtStart });
}

function offerOrFinish() {
  if (homeLeft > 0) { // 最後の文字は もう見つけた。つづきは聞かずに、おかえりへ
    finishRun();
    return;
  }
  if (run.state.stage) {
    finishStage(false);
    return;
  }
  bankShells();
  const cost = CONTINUE_PRICES[run.state.stats.revives];
  if (cost === undefined || save.data.shells < cost) {
    finishRun();
    return;
  }
  offerLeft = OFFER_TIME;
  ui.offer(cost, save.data.shells);
  showScreen('offer', { focus: usingKeys ? 'btn-continue' : undefined });
  bgm.muffle(true);
}

function continueRun() {
  if (screen !== 'offer' || !save.spend(CONTINUE_PRICES[run.state.stats.revives])) return;
  run.revive();
  view.miku.setMood('happy');
  showScreen('run');
  ui.startHud(save.data.settings.buttons, null, true);
  bgm.play(tuneOf(run.state));
  bgm.muffle(false);
  sfx.revive();
  view.twirl();
  view.fx.hearts(run.state.player.x, 1.4, 0.4, 5);
}

let tuneLater = 0;
function finishRun() {
  bankShells();
  run.finish();
  const s = run.state;
  const score = Math.floor(s.score);
  const dist = Math.floor(s.dist);
  const list = missionList();
  lastRunAt = Date.now();
  const mode = s.difficulty.id;
  const { newBest, newBestDist, rank } = save.recordRun({ score, dist, color: save.data.color, mode, missions: list, doneAtStart, at: lastRunAt });
  const badge = newBest ? 'さいこう きろく！' : newBestDist ? 'いちばん とおくまで はしった！' : null;
  const told = unseen().length > 0;
  tell({ result: () => showResult({ list, badge, rank, mode, score, dist, told }) });
}

function showResult({ list, badge, rank, mode, score, dist, told }) {
  const s = run.state;
  ui.missions(list, save.data.missions.done.length);
  ui.result({ mode, score, best: save.data.records[mode].best, dist, shells: s.stats.shells, stomps: s.stats.stomps, badge, rank });
  view.resetThings();
  view.enter('result', { cut: told });
  view.miku.setMood(badge ? 'happy' : 'normal');
  showScreen('over', { focus: usingKeys ? 'btn-retry' : undefined });
  refresh();
  bgm.muffle(false);
  clearTimeout(tuneLater);
  tuneLater = setTimeout(() => { if (screen === 'over' || screen === 'shop') bgm.play('title'); }, 3000); // 終わりの音 (約 3 秒) とかさねない
  if (!badge && !told) sfx.gameOver(); // 思い出の場面のあとには、しょんぼりした音は鳴らさない
  if (badge) {
    sfx.record();
    view.cheer(3);
    view.fx.confetti(0, 2, 0.6, 90);
  }
}

// ---------------------------------------------------------------------------
// 走っている間の出来事 → 絵・音・画面
// ---------------------------------------------------------------------------

const HINT_TEXT = {
  move: ['よこに スワイプして よけよう！', '← → キーで よけよう！', 'ボタンで よこに よけよう！', 'スティックを よこに たおして よけよう！'],
  jump: ['タップで ジャンプ！', 'スペースキーで ジャンプ！', 'きいろの ボタンで ジャンプ！', 'ボタンを おして ジャンプ！'],
  slide: ['したに スワイプで すべろう！', '↓ キーで すべろう！', 'したむきの ボタンで すべろう！', 'スティックを したに たおして すべろう！'],
  stomp: ['ジャンプして うえから ふもう！', 'ジャンプして うえから ふもう！', 'ジャンプして うえから ふもう！', 'ジャンプして うえから ふもう！'],
};
let coachStep = 'move';

function coach(waiting) {
  ui.coach(coachStep, HINT_TEXT[coachStep][usingPad ? 3 : usingKeys ? 1 : save.data.settings.buttons ? 2 : 0], waiting);
}

const at = (e, up = 1.2) => view.project(e.x ?? run.state.player.x, up, Math.min(1, run.state.travel - (e.d ?? run.state.travel)));
const me = () => run.state.player;

/** 絵の反応は reactions.js。ここでは音・ふるえ・文字だけ */
const onRunEvent = {
  phase({ phase }) {
    if (phase === 'run') {
      ui.count('ゴー！', true);
      const mine = run;
      setTimeout(() => { if (run === mine && screen === 'run' && resumeLeft <= 0) ui.count(''); }, 750);
      sfx.go();
      bgm.play(tuneOf(run.state));
      view.miku.setMood('normal');
    }
    if (phase === 'goal') {
      bgm.stop();
      sfx.lettersDone();
      buzz([20, 40, 60]);
      ui.word('ゴール！', 'gold');
    }
    if (phase === 'cleared') finishStage(true);
    if (phase === 'rest') restLeg();
    if (phase === 'offer') offerOrFinish();
  },
  jumped: () => sfx.jump(),
  doubleJumped: () => sfx.doubleJump(),
  landed: () => sfx.land(),
  moved() {
    sfx.step();
    buzz(6);
  },
  slid: () => sfx.slide(),
  fastFell: () => sfx.fastFall(),
  shell: ({ streak }) => sfx.shell(streak),
  line({ bonus }) {
    sfx.line();
    ui.pop(`ぜんぶ とった！ +${bonus}`, at({}, me().y + 2.2), 'gold');
  },
  stomped({ x, d, chain, gained }) {
    sfx.bounce(chain);
    buzz(18);
    hitStop = 0.055;
    ui.pop(chain > 1 ? `${chain}れんぞく！\n+${gained}` : `+${gained}`, at({ x, d }, 1.8), chain > 2 ? 'gold big' : 'gold');
  },
  nearMiss({ x, d, chain, gained }) {
    sfx.nearMiss(chain);
    buzz(12);
    const text = chain > 1 ? `ギリギリ ${chain}れんぞく！\n+${gained}` : `ギリギリ！ +${gained}`;
    ui.pop(text, at({ x: (x + me().x) / 2, d }, 2.1), chain > 3 ? 'gold big' : chain > 1 ? 'cool big' : 'cool');
  },
  flockComing: () => sfx.flock(),
  overFlock({ gained }) {
    sfx.good();
    ui.pop(`むれを とびこえた！\n+${gained}`, at({}, me().y + 2), 'gold big');
  },
  learned({ kind }) {
    save.update((d) => { d.known.push(kind); });
  },
  faster() {
    sfx.speedUp();
    ui.pop('スピードアップ！', at({}, me().y + 2.6), 'big');
  },
  comboUp: ({ multiplier }) => sfx.combo(multiplier),
  comboLost: () => sfx.oops(),
  bumped() {
    sfx.bump();
    buzz(30);
  },
  hit({ kind }) {
    sfx.crash(kind);
    bgm.stop();
    buzz([60, 40, 120]);
    hitStop = 0.09;
    ui.count('');
  },
  smashed({ kind, x, d, gained }) {
    sfx.smash(kind);
    hitStop = Math.max(hitStop, 0.03);
    if (gained) ui.pop(`+${gained}`, at({ x, d }, 2.2), 'gold');
  },
  bubblePopped() {
    sfx.bubblePop();
    buzz([20, 30, 20]);
    hitStop = 0.07;
    ui.pop('セーフ！', at({}, me().y + 2.2), 'cool big');
  },
  charm({ full }) {
    sfx.powerUp('charm');
    buzz(25);
    ui.pop(full ? `おまもり いっぱい！\n貝がら +${CHARM.shells}` : 'おまもり ゲット！', at({}, me().y + 2.3), 'gold big');
  },
  charmUsed({ left }) {
    sfx.revive();
    buzz([20, 30, 20]);
    hitStop = 0.09;
    ui.pop(left ? `おまもりが まもった！\nあと ${left}こ` : 'おまもりが まもった！', at({}, me().y + 2.4), 'cool big');
  },
  treat() {
    sfx.good();
    ui.word('ボーナスタイム！', 'gold');
  },
  yarnThrown() {
    sfx.ball(6, 3);
    buzz(15);
    ui.pop('えいっ！', at({}, me().y + 2.2), 'gold big');
  },
  /** ともした ちょうちん・ひろった宝 */
  bossToken({ x, y, d }) {
    sfx.good();
    view.sparkle(x, y, d);
  },
  decoy({ x, d }) {
    sfx.oops();
    ui.pop('にせもの！', at({ x, d }, 1.8), 'big');
  },
  bossCame({ name }) {
    sfx.bossCame();
    bgm.play('boss');
    buzz([40, 60, 40]);
    ui.word(`${name}が きた！`, 'gold', true);
  },
  bossHit({ hp }) {
    sfx.bossHit(hp, run.state.boss.max);
    buzz([30, 30, 50]);
    hitStop = 0.09;
    if (hp) ui.pop(`あと ${hp}かい！`, at({}, me().y + 2.4), 'gold big');
  },
  bossCall({ text }) {
    ui.word(text, 'gold', true);
  },
  bossLast() {
    sfx.bossLast();
    ui.word('いまだ！ ふんづけろ！', 'gold', true);
  },
  bossMissed() {
    sfx.bossMissed();
    ui.word('もういちど！ ジャンプで ふんづけろ！', 'gold', true);
  },
  bossDown() {
    sfx.bossDown();
    hitStop = 0.12;
    sfx.lettersDone();
    ui.word('ボスに かった！', 'gold');
  },
  letter({ index, letter, story }) {
    sfx.letter(index);
    buzz(15);
    if (story) { // 見つけた文字は、その場で残す。このあと ぶつかっても、とちゅうでやめても なくならない
      save.update((d) => { d.story.found = Math.max(d.story.found, index + 1); });
      ui.foundLetter(index, SCENES[index + 1].line);
      storyLeft = STORY_SLOW;
      if (index === LETTERS.length - 1) homeLeft = HOME_AFTER;
      return;
    }
    ui.pop(`「${letter}」`, at({}, me().y + 2.3), 'gold big');
  },
  word({ shells }) {
    sfx.lettersDone();
    ui.word('みくちゃん かんせい！', 'gold');
    ui.pop(`貝がら +${shells}`, at({}, me().y + 2.8), 'gold');
  },
  powerStarted({ kind }) {
    sfx.powerUp(kind);
    buzz(25);
    if (kind === 'fever') {
      bgm.fever = true;
      ui.word('にじスター！', 'gold');
    } else {
      ui.pop(ITEMS[kind].name, at({}, me().y + 2.3), 'big');
    }
  },
  powerEnding: () => sfx.powerEnding(),
  powerEnded({ kind }) {
    sfx.powerEnd(kind);
    if (kind === 'fever') bgm.fever = false;
  },
  worldChanged({ world }) {
    if (run.state.telling) save.update((d) => { d.story.at = WORLDS.findIndex((w) => w.id === world); }); // つぎも、ここから始まる
    view.setWorld(world);
    bgm.change(world);
    sfx.worldChange(world);
    ui.worldName(WORLDS.find((w) => w.id === world));
  },
  passedBest() {
    sfx.record();
    ui.word('とおさ しんきろく！', 'gold');
  },
  missionDone({ id, reward }) {
    sfx.missionDone();
    ui.missionDone(id, reward);
  },
  tutorialStep({ step }) {
    coachStep = step;
    coach(false);
  },
  tutorialFreeze() {
    coach(true);
    sfx.count(0);
  },
  tutorialOk() {
    sfx.good();
    ui.coach(null, 'じょうず！');
  },
  tutorialRetry() {
    ui.coach(null, 'おしい！ もう一回');
  },
  bonked() {
    sfx.bump();
    ui.coach(null, 'おしい！ もう一回');
  },
  tutorialDone: finishTutorial,
};

/** つぎの世界の門を、見えないうちに境目へ立てておく */
let announced = 0;
let called = 0; // どの世界まで、用意をたのんだか
function announceWorld() {
  const { dist, phase, firstWorld, goal } = run.state;
  if (goal === Infinity && run.state.stage) return; // ボスに勝つまで、門は立たない
  if (goal < Infinity) {
    const left = goal - dist;
    if (!run.state.stage && !called && phase === 'run') { // つぎの世界を、走っているあいだに読んでおく
      called = 1;
      prepare(worldAt(goal, firstWorld));
    }
    if (announced || phase === 'tutorial' || left > 200) return;
    announced = 1;
    view.goalGate(left);
    return;
  }
  if (phase === 'tutorial') return;
  const here = worldIndexAt(dist);
  const next = here > announced ? here : here + 1; // 用意が間に合わず、もう着いてしまった世界は、少し先に門を立てる
  if (next === announced) return;
  const world = worldAt(next * WORLD_LENGTH, firstWorld);
  if (called !== next) { // 1 つ手前の世界に入ったら、もう読みはじめる
    called = next;
    prepare(world);
  }
  const ahead = Math.max(90, next * WORLD_LENGTH - dist);
  if (ahead > 200 || !view.ready(world)) return;
  announced = next;
  view.nextWorld(world, ahead, isDusk(next * WORLD_LENGTH));
}

// ---------------------------------------------------------------------------
// タイトルの遊び場
// ---------------------------------------------------------------------------

/** 遊び方のヒントを順番に出す */
const hints = {
  left: 0,
  index: 0,
  restart() {
    Object.assign(this, { left: 4.5, index: 1 });
    this.show();
  },
  /** ムービーが流れはじめた */
  movie() {
    Object.assign(this, { left: 4.5, index: 0 });
    this.show();
  },
  list() {
    const { found, seen } = save.data.story;
    const next = seen ? nextPieceOf(found) : null; // お話を聞く前は、まだ何のことか分からない
    const quest = questOf(found, seen);
    const goal = next ? [quest, `${next.last ? 'さいごの' : 'つぎの'} ${next.kind}は ${next.place}の ボスが もってるよ`] : [quest];
    const { boss } = save.currentStage;
    if (boss) goal.push(`さいごに ${boss.name}が でるよ`);
    if (usingPad) return ['スティックで えらんで、ボタンで けってい', ...goal];
    if (lobby.mode === 'movie') return [...goal, usingKeys ? '← → ↑ ↓ で うごかして あそべるよ' : 'さわって あそべるよ'];
    const twice = 'ジャンプちゅうに もう1回 とべるよ';
    const ability = { pink: usingKeys ? 'スペースを おしっぱなしで ふわふわ' : 'おしっぱなしで ふわふわ とべるよ', yellow: '貝がらが でたら キャッチ！', red: 'ジャンプちゅうに あと 2回 ジャンプ！' }[save.data.color];
    return usingKeys
      ? ['← → ↑ ↓ で うごかして あそべるよ', 'みくちゃんを クリックで つんつん', 'ボールを おとさず なんかい つづく？', twice, ability, 'Enter で スタート', ...goal]
      : ['さわって あそべるよ', 'みくちゃんを つんつん してみて', 'ボールを おとさず なんかい つづく？', twice, ability, ...goal];
  },
  show() {
    const list = this.list();
    ui.hint(list[this.index % list.length]);
  },
  tick(dt) {
    this.left -= dt;
    if (this.left > 0) return;
    this.left = 4.5;
    this.index += 1;
    this.show();
  },
  say(text) {
    this.left = 2.2;
    ui.hint(text);
  },
};

function touchTitle(px, py) {
  const { x, part } = view.pick(px, py);
  lobby.touch();
  if (!toy) return; // 布でかくれていて、まだ遊び場がない
  if (!part) {
    toy.tap(x);
    return;
  }
  const { reaction, count } = toy.poke(part);
  const p = toy.state.player;
  view.squash(0.7);
  buzz(12);
  if (reaction === 'dizzy') {
    if (!count) return;
    sfx.dizzy();
    view.miku.setMood('dizzy');
    hints.say('めが まわる〜');
  } else if (reaction === 'surprised') {
    sfx.poke(count);
    mood('surprised', 0.8);
    queue.push('jump');
    hints.say('わっ！');
  } else {
    sfx.poke(count);
    sfx.giggle();
    mood('happy', 1);
    view.cheer(0.6);
    view.fx.hearts(p.x, p.y + 1.6, 0.5, 2);
    if (count > 2) hints.say(count > 4 ? 'くすぐったいよ〜！' : 'うふふ');
  }
}

let moodLeft = 0;
function mood(id, seconds) {
  view.miku.setMood(id);
  moodLeft = seconds;
}

const onToyEvent = {
  jumped() {
    sfx.jump();
    view.squash(-0.5);
    view.fx.dust(toy.state.player.x, 4, 0, dustColor(view.worldId));
  },
  doubleJumped() {
    sfx.doubleJump();
    view.twirl();
    view.fx.ring(toy.state.player.x, toy.state.player.y + 0.1, 0, { color: '#ffd9d0', size: 1.3 });
  },
  landed({ impact }) {
    sfx.land();
    view.squash(Math.min(0.7, impact / 26));
    view.fx.dust(toy.state.player.x, 6, 0, dustColor(view.worldId));
  },
  moved() {
    sfx.step();
  },
  slid() {
    sfx.slide();
    view.fx.dust(toy.state.player.x, 5, 0, dustColor(view.worldId));
  },
  fastFell() {
    sfx.fastFall();
  },
  shellPopped({ x }) {
    sfx.pop();
    view.fx.dust(x, 4, 0, dustColor(view.worldId));
  },
  shell({ count, x, y }) {
    sfx.shell(3);
    view.fx.sparkle(x, y, 0.3, save.data.color === 'yellow' ? '#fff0a0' : '#ffd9e2', save.data.color === 'yellow' ? 12 : 6);
    ui.pop(`+${count}`, view.project(x, y + 0.6, 0), 'gold');
    save.update((d) => { d.shells += count; });
    ui.wallet(save.data.shells);
    mood('happy', 0.8);
  },
  kicked({ x, y, z, power, juggle }) {
    sfx.ball(power, juggle);
    view.squash(0.35);
    view.fx.sparkle(x, y, z + 0.3, '#ffffff', 4);
    if (juggle > 1) ui.pop(`${juggle}`, view.project(x, y + 0.7, z), juggle > 4 ? 'gold big' : 'cool big');
  },
  juggleEnd({ count }) {
    if (count < 3) return;
    if (count > save.data.bestJuggle) {
      save.update((d) => { d.bestJuggle = count; });
      hints.say(`${count}かい！ しんきろく！`);
      sfx.good();
      mood('happy', 1.4);
      view.cheer(1.2);
    } else {
      hints.say(`${count}かい！ さいこうは ${save.data.bestJuggle}かい`);
    }
  },
  ballBounced({ speed }) {
    sfx.ball(speed);
  },
  recovered() {
    view.miku.setMood('normal');
    mood('happy', 0.8);
  },
};

// ---------------------------------------------------------------------------
// きせかえ・設定・写真・シェア
// ---------------------------------------------------------------------------

let thumbs = {};
let thumbColor = null;
let picked = null; // お店で選んでいる、まだ買っていない物 { kind: 'hat' | 'power', id, cost }
function fillShop(redraw = false) {
  const trying = picked?.kind === 'hat' ? picked.id : null;
  if (redraw && thumbColor !== save.data.color) {
    thumbColor = save.data.color;
    thumbs = view.hatThumbs(trying ?? save.data.hat);
  }
  ui.hats(save.data, thumbs, trying);
  ui.powers(save.data, picked?.kind === 'power' ? picked.id : null);
  if (picked && picked.cost <= save.data.shells) ui.shopMain(picked.kind === 'hat' ? 'かう' : 'つよくする', picked.cost);
  else ui.shopMain('できた！');
}

/** 選びなおす。null なら、ためしていたぼうしも もとへ戻す */
function pick(next) {
  const trying = picked?.kind === 'hat';
  picked = next;
  if (trying && next?.kind !== 'hat') view.miku.setHat(save.data.hat);
  fillShop();
}

function chooseColor(id) {
  if (id === save.data.color) return;
  sfx.equip();
  save.update((d) => { d.color = id; });
  view.changeColor(id);
  toy?.setColor(id);
  lobby.setColor(id);
  if (screen === 'title') {
    hints.index = 2;
    hints.left = 0;
  } else {
    fillShop(true);
  }
  refresh();
  if (!usingKeys) ui.blurTouch();
}

function wearHat(id) {
  view.miku.setHat(id);
  view.squash(0.5);
  view.cheer(1);
}

/** 持っているぼうしは すぐかぶる。まだの物は ためしにかぶって、大きなボタンで買う */
function chooseHat(id) {
  const hat = HATS.find((h) => h.id === id);
  if (save.data.hats.includes(id)) {
    sfx.equip();
    save.update((d) => { d.hat = id; });
    pick(null);
    wearHat(id);
    return;
  }
  const short = hat.price - save.data.shells;
  if (short > 0) {
    sfx.denied();
    ui.toast(`あと ${number(short)}まいで かえるよ`);
  } else {
    sfx.uiTap();
  }
  pick({ kind: 'hat', id, cost: hat.price });
  wearHat(id);
}

function choosePower(kind) {
  const cost = UPGRADE_PRICES[save.data.upgrades[kind]];
  if (cost === undefined || cost > save.data.shells) {
    sfx.denied();
    ui.toast(cost === undefined ? 'もう いちばん つよいよ' : `あと ${number(cost - save.data.shells)}まいで つよくなるよ`);
    pick(null);
    return;
  }
  sfx.uiTap();
  pick({ kind: 'power', id: kind, cost });
}

function pressShopMain() {
  if (!picked || picked.cost > save.data.shells) {
    closePanel();
    return;
  }
  const { kind, id } = picked;
  if (kind === 'hat') {
    save.buyHat(id);
    wearHat(id);
    view.twirl();
    view.fx.confetti(0, 1.6, 0.8, 50);
  } else {
    save.buyUpgrade(id);
    view.cheer(1);
    view.fx.sparkle(0, 1.2, 0.8, '#ffd23f', 14);
  }
  sfx.buy();
  picked = null;
  fillShop();
  refresh();
}

function applySettings() {
  const { music, sfx: sound, quality } = save.data.settings;
  setBgmOn(music);
  setSfxOn(sound);
  view.setQuality(quality);
}

function changeSetting(key, value) {
  save.update((d) => { d.settings[key] = value; });
  ui.settings(save.data.settings);
  if (key === 'quality') view.setQuality(value);
  if (key === 'music') setBgmOn(value);
  if (key === 'sfx') setSfxOn(value);
  if (key === 'vibration') buzz(40);
  sfx.uiTap();
}

async function resetData() {
  sfx.uiTap();
  const ok = await ui.ask({
    title: 'ほんとうに けす？',
    text: '貝がら・ぼうし・きろくが ぜんぶ なくなるよ。もとには もどせないよ。',
    buttons: [{ label: 'ぜんぶ けす', kind: 'small danger', value: true }, { label: 'やめる', kind: 'primary' }],
  });
  if (!ok) return;
  save.reset();
  misses = {};
  view.miku.setColor(save.data.color);
  view.miku.setHat(save.data.hat);
  toy?.setColor(save.data.color);
  lobby.setColor(save.data.color);
  sfx.good();
  refresh();
  ui.toast('さいしょから になったよ');
}

const blobOf = (c, type, q) => new Promise((resolve) => { c.toBlob(resolve, type, q); });

/** 額ぶちをつけた 1 枚の写真にする */
function framePhoto(shot) {
  const W = 1080;
  const H = 1350;
  const c = document.createElement('canvas');
  c.width = W;
  c.height = H;
  const g = c.getContext('2d');
  g.fillStyle = '#fff7ec';
  g.fillRect(0, 0, W, H);
  const pic = { x: 44, y: 44, w: W - 88, h: 1050 };
  // みくちゃんが いつも同じ大きさに写るように、まわりを切りぬく
  const scale = shot.width / view.size.width;
  const center = view.project(0, 1, 0);
  const meter = (view.project(1, 1, 0).x - center.x) * scale;
  const w = Math.min(meter * 3.7, shot.width, (shot.height * pic.w) / pic.h);
  const h = (w * pic.h) / pic.w;
  const cx = center.x * scale;
  const cy = center.y * scale;
  g.save();
  g.beginPath();
  g.roundRect(pic.x, pic.y, pic.w, pic.h, 44);
  g.clip();
  g.drawImage(shot, Math.max(0, Math.min(shot.width - w, cx - w / 2)), Math.max(0, Math.min(shot.height - h, cy - h / 2)), w, h, pic.x, pic.y, pic.w, pic.h);
  g.restore();
  // ふちの内側に、ぬい目
  g.lineWidth = 5;
  g.lineCap = 'round';
  g.setLineDash([22, 16]);
  g.strokeStyle = '#c99f79';
  g.beginPath();
  g.roundRect(22, 22, W - 44, H - 44, 60);
  g.stroke();
  g.setLineDash([]);
  paintLogo(g, W / 2, 1222, 640);
  g.fillStyle = '#4a2b26';
  g.textAlign = 'center';
  g.font = '900 44px "M PLUS Rounded 1c", sans-serif';
  g.fillText('みくちゃんの だいぼうけん', W / 2, 1281);
  return c;
}

async function takePhoto() {
  sfx.shutter();
  ui.flash();
  view.cheer(0);
  const photo = framePhoto(view.snapshot());
  const blob = await blobOf(photo, 'image/jpeg', 0.92);
  const file = new File([blob], 'mikuchan.jpg', { type: 'image/jpeg' });
  const canShare = Boolean(navigator.canShare?.({ files: [file] })) && window.matchMedia('(pointer: coarse)').matches;
  const url = URL.createObjectURL(blob);
  const choice = await ui.ask({ title: 'とれたよ！', image: url, buttons: [{ label: 'とじる' }, { label: canShare ? 'みせる・ほぞん' : 'ほぞん', kind: 'primary', value: 'save' }] });
  if (choice === 'save') {
    let shared = false;
    if (canShare) {
      try {
        await navigator.share({ files: [file] });
        shared = true;
      } catch (err) {
        shared = err.name === 'AbortError'; // 自分でやめたときは何もしない
      }
    }
    if (!shared) {
      const a = Object.assign(document.createElement('a'), { href: url, download: file.name });
      a.click();
      ui.toast('ほぞんしたよ');
    }
  }
  setTimeout(() => URL.revokeObjectURL(url), 10000);
}

async function shareResult() {
  sfx.uiTap();
  const s = run.state;
  const text = `カニジャンプの「${s.difficulty.name}」で ${number(s.score)}てん！ みくちゃんと ${number(s.dist)}m はしったよ。`;
  const url = window.location.href.split(/[?#]/)[0];
  if (navigator.share) {
    try {
      await navigator.share({ title: 'カニジャンプ', text, url });
      return;
    } catch (err) {
      if (err.name === 'AbortError') return;
    }
  }
  try {
    await navigator.clipboard.writeText(`${text}\n${url}`);
    ui.toast('コピーしたよ。\u200bはりつけて みせてね');
  } catch {
    ui.toast('この ブラウザでは できないみたい');
  }
}

// ---------------------------------------------------------------------------
// 毎フレーム
// ---------------------------------------------------------------------------

function stepRun(dt) {
  if (resumeLeft > 0) {
    if (resumeLeft > PHYSICS.inputBuffer) queue.length = 0; // 数えている間の操作は、ためない。走りだす直前だけは間に合う
    const before = Math.ceil(resumeLeft / RESUME_STEP);
    resumeLeft -= dt;
    const now = Math.ceil(resumeLeft / RESUME_STEP);
    if (now !== before) {
      ui.count(now > 0 ? String(now) : '');
      if (now > 0) sfx.count(now);
    }
    return 0;
  }
  // 踏んだ瞬間などに、ほんの一瞬だけ時間を止めて手ごたえを出す
  const slow = hitStop > 0 && !calmQuery.matches ? 0.05 : storyLeft > 0 ? 0.4 : 1;
  hitStop = Math.max(0, hitStop - dt);
  storyLeft = Math.max(0, storyLeft - dt);
  const events = run.step(dt * slow, { actions: queue.splice(0), hold: input.hold || pad.hold });
  const { state } = run;
  for (const e of events) {
    react(e, state);
    onRunEvent[e.type]?.(e);
  }
  if (run) announceWorld();
  if (!run || (screen !== 'run' && screen !== 'offer')) return 0;
  ui.hud(run.state);
  bgm.setIntensity(paceOf(run.state.speed));
  if (run.state.phase === 'down') view.fx.dizzyStars(me().x, me().y + 1.75, KNOCK_BACK, run.state.time);
  if (homeLeft > 0 && screen === 'run' && (homeLeft -= dt) <= 0) {
    finishRun();
    return 0;
  }
  if (me().mode === 'slide' && Math.random() < dt * 40) view.fx.dust(me().x, 1, 0, dustColor(view.worldId));
  if (screen === 'offer') {
    view.fx.dizzyStars(me().x, 1.75, KNOCK_BACK, run.state.time);
    offerLeft -= dt;
    ui.offerTime(Math.max(0, offerLeft / OFFER_TIME), Math.max(0, offerLeft));
    if (offerLeft <= 0) finishRun();
  }
  return slow;
}

function stepToy(dt) {
  if (input.dir) lobby.touch();
  lobby.step(dt);
  ui.beat((musicBeat() ?? lobby.beat) * BEAT);
  hints.tick(dt);
  if (lobby.mode !== 'play') return;
  const events = toy.step(dt, { actions: queue.splice(0), hold: input.hold || pad.hold, dir: input.dir });
  for (const e of events) onToyEvent[e.type]?.(e);
  if (toy.state.dizzyLeft > 0) view.fx.dizzyStars(toy.state.player.x, toy.state.player.y + 1.75, 0.1, toy.state.time);
  if (moodLeft > 0 && (moodLeft -= dt) <= 0 && toy.state.dizzyLeft <= 0) view.miku.setMood('normal');
}

let gliding = false;
let lost = false; // 端末に、絵を描く道具 (WebGL) を取り上げられた
let manual = false; // テストで時間を手で進めているとき
function frame(now) {
  requestAnimationFrame(frame);
  if (lost) return;
  pad.poll(performance.now(), document.hasFocus());
  if (manual) return;
  const dt = view.next(now);
  if (dt !== null) advance(dt);
}

function advance(dt) {
  let moving = 1;
  if (screen === 'run' || screen === 'offer') moving = wipe.waiting ? 0 : stepRun(dt);
  else if (screen === 'pause') moving = 0;
  else if (screen === 'title') stepToy(dt);
  else if (screen === 'story') {
    typing?.step(dt);
    theater.step(dt);
  }
  wipe.step(dt);
  const running = screen === 'run' && resumeLeft <= 0 && !wipe.waiting && run.state.phase === 'run' && !run.state.boss;
  const telling = screen === 'story' && !wipe.waiting && theater.take; // お話でも、その街の音がする
  sfx.air(running ? run.state.world : telling ? theater.take.shot.world : null, telling ? 'story' : 'run');
  view.frame(dt, { run, playground: toy, take: theater.take ?? lobby.take, moving, mouth: typing?.mouth });
  showHint();
  const flying = screen === 'run' ? run.state.player.gliding : lobby.mode === 'play' && toy.state.player.gliding;
  if (flying !== gliding) {
    gliding = flying;
    sfx.glide(flying);
  }
}

/** はじめての障害物の上に、ひとことの札をつける */
function showHint() {
  const hint = screen === 'run' && resumeLeft <= 0 ? run.state.hint : null;
  const o = hint && run.state.obstacles.find((x) => x.id === hint.id);
  if (!o) {
    const { goal, dist, phase } = run?.state ?? {};
    const left = goal < Infinity && screen === 'run' && phase === 'run' ? goal - dist : Infinity;
    if (left > 0 && left < 75) ui.tag('ゴール！', view.project(0, 4.6, -left)); // 門の上に札をつける
    else ui.tag(null);
    return;
  }
  ui.tag(HINTS[hint.kind], view.project(o.x, OBSTACLES[o.kind].top + 0.45, run.state.travel + run.state.speed * run.lead - o.d));
}

// ---------------------------------------------------------------------------
// キーボードと、端末の都合
// ---------------------------------------------------------------------------

/** いまの画面を閉じる・とめる。することがなければ false */
function stepBack() {
  if (ui.cancelDialog) ui.cancelDialog();
  else if (screen === 'run') pause();
  else if (screen === 'pause') resume();
  else if (['shop', 'missions', 'records', 'settings', 'stages'].includes(screen)) closePanel();
  else if (screen === 'clear' || screen === 'end') goTitle();
  else if (screen === 'rest') finishRun();
  else return false;
  return true;
}

window.addEventListener('keydown', (e) => {
  usingKeys = true;
  setPad(false);
  const { key } = e;
  if (e.repeat && (key === 'Escape' || key === 'p' || key === 'P' || (key === 'Enter' && ui.cancelDialog))) {
    e.preventDefault();
    return;
  }
  if (screen === 'story') {
    if (key === 'Escape') theater.skip();
    else if ((key === 'Enter' || key === ' ') && document.activeElement?.matches('button')) return; // 「とばす」を選んでいる
    else if (key === 'Enter' || key === ' ' || key.startsWith('Arrow')) nextLine();
    else return;
    e.preventDefault();
    return;
  }
  if (key === 'Escape' || key === 'p' || key === 'P') {
    if (stepBack()) e.preventDefault();
    return;
  }
  if (screen === 'title' && !ui.cancelDialog && key === 'Enter' && !document.activeElement?.matches('button')) {
    e.preventDefault();
    pressTitle();
    return;
  }
  if (key.startsWith('Arrow') && (ui.cancelDialog || !['run', 'title', 'loading'].includes(screen))) {
    e.preventDefault();
    ui.moveFocus(key);
  }
});
window.addEventListener('pointerdown', (e) => {
  usingKeys = e.pointerType === 'mouse';
  setPad(false);
}, true);

// コントローラー。走っている間は、4 つの丸ボタンの どれでもジャンプ
const ARROW = { left: 'ArrowLeft', right: 'ArrowRight', up: 'ArrowUp', down: 'ArrowDown' };
const PLAY = { left: 'left', right: 'right', up: 'jump', down: 'down', ok: 'jump', back: 'jump', other: 'jump', l: 'down', r: 'down' };
let toldSound = false;

function setPad(on) {
  if (usingPad === on) return;
  usingPad = on;
  ui.padMode(on);
  if (screen === 'title') hints.show();
}

const pad = createGamepad({
  read: () => navigator.getGamepads?.() ?? [],
  onPress(name, again) {
    if (screen === 'loading') return;
    usingKeys = true;
    setPad(true);
    if (!again) wakeSound();
    if (ui.cancelDialog) {
      // 下の「えらぶ」へ
    } else if (screen === 'run') {
      if (again) return;
      if (name === 'menu') pause();
      else queue.push(PLAY[name]);
      return;
    } else if (screen === 'story') {
      if (name === 'menu') theater.skip();
      else if (!again && ['ok', 'back', 'other'].includes(name)) nextLine();
      return;
    }
    if (ARROW[name]) ui.moveFocus(ARROW[name]);
    else if (name === 'l' || name === 'r') {
      if (screen === 'shop') view.dragSpin(name === 'l' ? -0.8 : 0.8);
    }
    else if (performance.now() < deafUntil) return;
    else if (name === 'ok') ui.pressFocus();
    else if (name === 'back') stepBack();
    else if (name === 'menu' && screen === 'title' && !ui.cancelDialog) pressTitle();
    else if (name === 'menu') stepBack();
  },
  onLost: pause, // 電池が切れたときなど
});

/** ブラウザは、コントローラーのボタンだけでは音を出させてくれないことがある */
function wakeSound() {
  if (isAudioRunning()) return;
  unlockAudio();
  if (toldSound || screen !== 'title') return;
  toldSound = true;
  setTimeout(() => { if (!isAudioRunning()) ui.toast('がめんを 1かい さわると、おとが でるよ'); }, 600);
}

// マウスや指で押したボタンに選択が残ると、スペースキーのジャンプがボタン押しになってしまう
window.addEventListener('pointerup', () => {
  if (screen === 'title') setTimeout(() => screen === 'title' && !ui.cancelDialog && ui.blurTouch(), 0);
}, true);

document.addEventListener('visibilitychange', () => {
  if (document.hidden) {
    pause();
    bankShells();
  } else if (screen === 'title') {
    if (save.sync()) refresh();
    switchVersion();
  } else if (screen === 'clear' && save.sync()) {
    ui.resultLabel(resultLabel());
    refresh();
  }
});
window.addEventListener('blur', pause);
window.addEventListener('pagehide', bankShells);

// ブラウザは最初の操作まで音を出せない。iPhone は指を離したときにしか許可しないので、全部で試す
for (const type of ['pointerdown', 'pointerup', 'touchend', 'click', 'keydown']) {
  window.addEventListener(type, () => { if (!isAudioRunning()) unlockAudio(); }, { capture: true, passive: true });
}
// iPhone の拡大ジェスチャーを止める
document.addEventListener('gesturestart', (e) => e.preventDefault());

// ---------------------------------------------------------------------------
// はじまり
// ---------------------------------------------------------------------------

/**
 * スマホは、うらに回っている間に 絵を描く道具を取り上げることがある。そのままだと画面が真っ黒のままなので、
 * 貝がらを貯金してから、見えているときに読みこみ直す (続けて起きたら 20 秒あける)
 */
function recover() {
  lost = true;
  pause();
  bankShells();
  const KEY = 'kani-lost';
  let wait = 300;
  try {
    wait = Math.max(wait, 20000 - (Date.now() - Number(sessionStorage.getItem(KEY) ?? 0)));
  } catch { /* 使えない設定なら、そのまま */ }
  const reload = () => {
    if (document.hidden) return;
    document.removeEventListener('visibilitychange', reload);
    try { sessionStorage.setItem(KEY, Date.now()); } catch { /* 同上 */ }
    location.reload();
  };
  setTimeout(() => {
    document.addEventListener('visibilitychange', reload);
    reload();
  }, wait);
}

async function boot() {
  try {
    // 旗の文字は絵として描くので、先に文字の形がいる
    await Promise.all(['900 20px "M PLUS Rounded 1c"', '500 16px "Zen Maru Gothic"', '900 16px "Zen Maru Gothic"'].map((f) => document.fonts.load(f, 'みくちゃん'))).catch(() => {});
    view = await createView({
      canvas, look: save.data, mode: save.data.settings.quality, onProgress: ui.progress,
      onBossAttack: (key) => { if (screen === 'run' && resumeLeft <= 0) sfx.bossAttack(key); },
    });
  } catch (err) {
    const webgl = document.createElement('canvas').getContext('webgl2');
    ui.error(webgl ? 'よみこみに しっぱいしました。でんぱの よい ところで もういちど ひらいてね。' : 'この たんまつでは 3D が うごかないため あそべません。');
    throw err;
  }
  const setCalm = () => view.setCalm(calmQuery.matches);
  calmQuery.addEventListener('change', setCalm);
  setCalm();
  applySettings();
  react = createReactions(view);
  lobby = createLobby({ view, react, wipe, musicBeat, onPlay: openToy, onMovie: () => hints.movie() });
  theater = createTheater({
    view, react, wipe, onLine: onStoryLine, prepare, worldFor: (world) => (view.ready(world) ? world : WORLDS[0].id),
    onSeen: (index) => {
      typing?.finish(); // とばしたときも、口と文字の音を一緒に止める
      sfx.storyLine();
      sfx.glide(false);
      if (index !== null) save.update((d) => { d.story.seen = Math.max(d.story.seen, index + 1); });
    },
  });
  prepareAudio();
  goTitle();
  advance(0); // 画面を出す前に 1 枚描いておく (黒いコマを見せない)
  canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); recover(); });
  requestAnimationFrame(frame);
  document.documentElement.dataset.ready = 'true';
  if (new URLSearchParams(location.search).has('check')) import('./check.js').then((m) => m.showCheck(view, canvas));
  // 通信なしで遊ぶための先読み (はじめに使う曲もふくめ約 40 MB)。最初の読みこみと取り合わないよう、遊べるようになってから始める
  if (import.meta.env.PROD) switchVersion = keepFresh({ workers: navigator.serviceWorker, isIdle: () => screen === 'title', reload: () => location.reload() });
}
boot().then(() => {
  // 開発サーバーだけ: ?story=0,5 で、その番号の場面をすぐ見る。?story=lap1 で、それぞれの街の 1 面目の お話を つづけて見る
  const list = import.meta.env.DEV && new URLSearchParams(location.search).get('story');
  if (/^lap[1-5]$/.test(list)) import('../dev/scenes.js').then((m) => m.showLap(window.__kani, Number(list[3])));
  else if (list) window.__kani.story(list.split(',').map(Number));
  // ?watch で、ボス戦を自動で遊んで見せる
  const seen = import.meta.env.DEV && new URLSearchParams(location.search).get('watch');
  if (import.meta.env.DEV && seen !== null) import('../dev/watch.js').then((m) => m.watch(window.__kani, seen));
  // ?boss=gotanda で、画面をさわったら そのボスと戦う
  const boss = import.meta.env.DEV && stageById(`boss-${new URLSearchParams(location.search).get('boss')}`);
  if (boss) {
    // 「スタート！」を押しても、お話は始めない (ボスと同時に始まると、カメラが お話のほうで止まる)
    let at = null;
    const go = (e) => {
      if (at === null) {
        at = e.timeStamp;
        setTimeout(() => window.__kani.start({ stage: boss, seed: boss.seed }));
      }
      if (e.type !== 'click') return;
      if (e.timeStamp - at < 400) e.stopImmediatePropagation();
      removeEventListener('click', go, true);
    };
    addEventListener('pointerup', go, { once: true, capture: true });
    addEventListener('click', go, true);
  }
});

if (import.meta.env.DEV) {
  window.__kani = {
    get lobby() { return lobby; },
    get state() { return { screen, run: run?.state ?? null, toy: toy?.state ?? null, save: save.data, best: save.best }; },
    get view() { return view; },
    get ui() { return ui; },
    get info() { return { ...view.info, level: view.level, audio: isAudioRunning(), track: bgm.track, playing: bgm.deck?.name ?? null }; },
    /** 時間を手で進める。manual(true) のあと step(秒, 操作の一覧) */
    manual(v) { manual = v; },
    step(seconds, actions = []) {
      queue.push(...actions);
      for (let t = 0; t < seconds; t += 1 / 60) advance(1 / 60);
    },
    tick: (dt) => advance(dt),
    /** ムービーの、頭から s 秒の所へ */
    film(s) { lobby.open({ color: save.data.color, calm: false, from: 0, covered: true }); for (let t = 0; t < s; t += 1 / 60) advance(1 / 60); },
    get theater() { return theater; },
    story: (list, after = () => { view.enter('result', { cut: true }); goTitle(); }) => playStory(list, after),
    act: (a) => queue.push(a),
    stage: (id) => startStage(stageById(id)),
    start: (options = {}) => startRun({ tutorial: false, ...options }),
    power: (kind) => run.debug.power(kind),
    world: (id) => view.setWorld(id),
    clear: () => run.debug.clear(),
    place: (t) => run.debug.place(t),
    give: (shells) => { save.update((d) => { d.shells += shells; }); refresh(); },
    keys: { save: STORAGE.save, best: STORAGE.best },
  };
}
