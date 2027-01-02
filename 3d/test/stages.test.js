import { test } from 'node:test';
import assert from 'node:assert/strict';
import { beatBossOf, STAGES, ROUTE, PLAYABLE, GROUPS, stagesOf, CHAPTERS, STAGES_PER_WORLD, STAR_REWARD, stageById, currentStage, earned, isOpen, nextStage, parseStages, resultTarget, starsOf, totalStars } from '../src/stages.js';
import { LANES, WORLDS } from '../src/config.js';
import { createRun, newStats } from '../src/sim.js';
import { openSave } from '../src/save.js';
import { createBot } from './bot.js';
import { MISSIONS } from '../src/missions.js';

const DT = 1 / 60;
/** ボスとだけ戦う面 (いちばん強いボス) */
const DUELS = CHAPTERS.map((c) => stageById(`boss-${c}`));
/** 人なみの自動プレイヤーで、1 面を走る。center: にじスターで大きい間は まん中を走る (横並びの 3 つを全部はじける) */
function play(stage, color, { center = false, ...options } = {}) {
  const run = createRun({ seed: stage.seed, color, stage, ...options });
  const bot = createBot({ color, greedy: true });
  const s = run.state;
  const kinds = new Map();
  const events = [];
  const shells = new Set();
  while (!['cleared', 'offer'].includes(s.phase) && s.time < 150) {
    const actions = bot.actions(s);
    const toCenter = s.player.lane === 1 ? [] : [s.player.lane < 1 ? 'right' : 'left'];
    events.push(...run.step(DT, { actions: center && s.powers.fever && !s.boss ? toCenter : actions }));
    for (const o of s.obstacles) kinds.set(o.id, o.kind);
    for (const i of s.items) if (i.kind === 'shell') shells.add(i.id);
  }
  return { s, events, shells: shells.size, count: (kind) => [...kinds.values()].filter((k) => k === kind).length };
}

test('ステージ: 各章に 5 面ずつ、だんだん長く速くなり、門は景色の区切りに立つ', () => {
  assert.equal(STAGES.length, GROUPS.length * STAGES_PER_WORLD);
  assert.equal(new Set(STAGES.map((s) => s.id)).size, STAGES.length);
  assert.deepEqual(new Set(STAGES.map((s) => s.world)), new Set(WORLDS.map((w) => w.id)));
  assert.equal(STAGES.at(-1).world, 'beach', '旅の終わりは海');
  STAGES.forEach((s, i) => {
    assert.equal(s.length % 30, 0, s.id);
    assert.equal(s.stars.length, 3);
    for (const { stat } of s.stars.slice(1)) assert.ok(stat in newStats(), `${s.id} ${stat}`);
    if (!i) return;
    assert.ok(s.length >= STAGES[i - 1].length, s.id);
    assert.ok(s.difficulty.startSpeed > STAGES[i - 1].difficulty.startSpeed, s.id);
  });
});

for (const color of ['pink', 'yellow', 'red']) {
  test(`ステージ: ぜんぶの面で、走りきると その世界のボスが出て、人の反応の速さで たおせて、たおすとクリアになる (${color})`, () => {
    for (const stage of STAGES) {
      const { s, events } = play(stage, color);
      assert.equal(s.phase, 'cleared', `${stage.id} は ${Math.round(s.dist)}m で ${s.hitBy}`);
      assert.equal(s.world, stage.world);
      assert.ok(s.time > 25 && s.time < 100, `${stage.id} ${s.time.toFixed(0)}秒`);
      const order = events.map((e) => e.type).filter((type) => ['bossCame', 'bossDown'].includes(type));
      assert.deepEqual(order, ['bossCame', 'bossDown'], stage.id);
      assert.equal(events.filter((e) => e.type === 'bossHit').length, stage.boss.hp, stage.id);
      assert.equal(stage.boss.name, stageById(`boss-${stage.chapter}`).name);
      assert.deepEqual(events.filter((e) => e.type === 'phase').map((e) => e.phase), ['run', 'goal', 'cleared'], stage.id);
      assert.ok(!events.some((e) => e.type === 'worldChanged' || e.type === 'letter'), stage.id);
    }
  });
}

test('ステージ: 星の めあてに足りるだけの物が、コースに出る', () => {
  for (const stage of STAGES) {
    const { shells, count } = play(stage, 'pink');
    for (const { stat, goal } of stage.stars) {
      if (stat === 'gathered') assert.ok(shells >= goal * 1.4, `${stage.id} 貝がら ${shells}/${goal}`);
      if (stat === 'stomps') assert.ok(count('critter') >= goal * 1.4, `${stage.id} ちびキャラ ${count('critter')}/${goal}`);
      if (stat === 'nearMiss') assert.ok(count('low') + count('bar') + count('wall') + count('mover') + count('flock') >= goal * 3, stage.id);
    }
  }
});

test('ステージ: ぶつかると星は なし。続けて しっぱいすると、あわバリアを もって始まる', () => {
  const run = createRun({ seed: 1, stage: STAGES[0] });
  while (run.state.phase !== 'offer') run.step(DT);
  assert.equal(earned(STAGES[0], run.state.stats, false), 0);
  const helped = createRun({ seed: 1, stage: STAGES[0], help: true });
  while (helped.state.phase !== 'run') helped.step(DT);
  assert.ok(helped.state.powers.bubble);
  assert.equal(helped.state.stats.bubble, 0);
});

test('ステージ: 前の面をクリアすると次が開き、星は別々の回で取ってもたまる', () => {
  const [a, b] = STAGES;
  const save = openSave();
  assert.ok(isOpen(save.data.stages, a) && !isOpen(save.data.stages, b));
  const missions = [];
  assert.deepEqual(save.recordStage({ id: a.id, stars: 0, missions }), { fresh: 0, reward: 0 });
  assert.ok(!isOpen(save.data.stages, b));
  assert.deepEqual(save.recordStage({ id: a.id, stars: 0b011, missions }), { fresh: 2, reward: STAR_REWARD * 2 });
  assert.deepEqual(save.recordStage({ id: a.id, stars: 0b101, missions }), { fresh: 1, reward: STAR_REWARD });
  assert.deepEqual(save.recordStage({ id: a.id, stars: 0b001, missions }), { fresh: 0, reward: 0 });
  assert.equal(starsOf(save.data.stages, a), 3);
  assert.equal(save.data.shells, STAR_REWARD * 3);
  assert.ok(isOpen(save.data.stages, b));
  assert.equal(currentStage(save.data.stages), nextStage(a));
  assert.ok(isOpen(save.data.stages, nextStage(a)));
  assert.equal(nextStage(ROUTE.at(-1)), null);
  save.update((d) => { d.color = 'red'; });
  assert.equal(totalStars(save.data.stages), 3);
});

test('ステージ: 旧版の星を残し、通常面は未クリアの面から再開する', () => {
  const old = { '2-5': 1, 'k1-1': 7, 'bonus-snow': 3, 'g1-1': 7, 'g1-3': 1 };
  assert.deepEqual(parseStages(old), old);
  assert.equal(totalStars(old), 4);
  assert.equal(currentStage(old).label, '1-2');
  assert.equal(nextStage(currentStage(old), old).label, '1-4');
  assert.ok(isOpen(old, currentStage(old)));
});

test('ステージ: こわれた記録は捨て、エンドレスの記録には まざらない', () => {
  assert.deepEqual(parseStages({ '1-1': 7, '1-2': 6, '9-9': 7, '1-3': 'x', '1-4': 99 }), { '1-1': 7, '1-4': 3 });
  for (const v of [null, 3, 'a', []]) assert.deepEqual(parseStages(v), {});
  const save = openSave();
  save.recordStage({ id: 'g1-1', stars: 7, missions: [] });
  assert.equal(save.best, 0);
  assert.equal(save.data.records.normal.top.length, 0);
});

for (const color of ['pink', 'yellow', 'red']) {
  test(`ボスとボーナス: おまもりなしでも、人の反応の速さで勝てる・ゴールできる (${color})`, () => {
    for (const stage of [...DUELS, ...PLAYABLE.filter((s) => s.bonus)]) {
      const { s, events } = play(stage, color);
      assert.equal(s.phase, 'cleared', `${stage.id} は ${Math.round(s.dist)}m で ${s.hitBy}`);
      assert.ok(s.time < 60, `${stage.id} ${s.time.toFixed(0)}秒`);
      if (stage.boss) {
        assert.deepEqual(events.filter((e) => e.type === 'bossHit').map((e) => e.hp), Array.from({ length: stage.boss.hp }, (_, i) => stage.boss.hp - 1 - i));
        assert.equal(events.filter((e) => e.type === 'bossDown').length, 1);
      }
      if (stage.bonus === 'shells') assert.ok(!events.some((e) => e.type === 'hit' || e.type === 'smashed'));
    }
  });
}

test('貝がらの道: ボスの手前や技の切り替えで短くなった列も、出た分を取りきれば数える', () => {
  // 3 つ目は、雪のボスを 2-3 の長さで。とちゅうで切れた列を取りきる場面が、かならず出る
  const { chapter, world, boss } = stageById('4-2');
  const cut = { ...stageById('3-5'), id: 'cut', chapter, world, boss };
  for (const [stage, lines] of [[stageById('4-2'), 7], [stageById('3-5'), 5], [cut, 6]]) {
    const { s, events } = play(stage, 'pink', { charms: true });
    assert.equal(s.phase, 'cleared');
    assert.equal(s.stats.lines, lines, stage.label);
    assert.equal(events.filter((e) => e.type === 'line').length, s.stats.lines);
    if (stage.id === '4-2') assert.ok(earned(stage, s.stats, true) & 4);
  }
});

test('京都とパリの道中には違う動きが必要。全レーンを跳び続ける区間を作らない', () => {
  for (const stage of STAGES.filter((s) => ['kyoto', 'paris'].includes(s.chapter))) {
    const run = createRun({ stage, seed: stage.seed });
    const bot = createBot({ color: 'pink', greedy: true });
    const rows = new Map();
    while (!run.state.boss && run.state.time < 60 && run.state.phase !== 'offer') {
      run.step(DT, { actions: bot.actions(run.state) });
      for (const o of run.state.obstacles) {
        if (o.home >= stage.length) continue;
        if (!rows.has(o.home)) rows.set(o.home, [null, null, null]);
        rows.get(o.home)[o.lane] = o.kind;
      }
    }
    assert.ok(run.state.boss, stage.label);
    const kinds = new Set([...rows.values()].flat().filter(Boolean));
    assert.ok(kinds.size >= 5, stage.label);
    let streak = 0;
    for (const row of rows.values()) {
      streak = row.every((kind) => kind === 'low' || kind === 'mover') ? streak + 1 : 0;
      assert.ok(streak <= 2, stage.label);
    }
  }
});

test('終盤のボスは案内を読んでから動ける。雪は途中でつらら、最後の海は最初からけいとだま', () => {
  for (const stage of STAGES.slice(-5)) {
    const run = createRun({ stage, seed: stage.seed, charms: true });
    const bot = createBot({ color: 'pink', greedy: true });
    const s = run.state;
    const times = new Map();
    const rows = new Map();
    while (s.phase !== 'cleared' && s.phase !== 'offer' && s.time < 100) {
      for (const e of run.step(DT, { actions: bot.actions(s) })) {
        if (!times.has(e.type)) times.set(e.type, s.time);
      }
      for (const o of s.obstacles) {
        if (o.home >= stage.length && o.enterAt >= 0) rows.set(o.home, { kind: o.kind, at: o.enterAt });
      }
    }
    assert.equal(s.phase, 'cleared', stage.label);
    const attacks = [...rows.values()];
    const first = Math.min(attacks[0].at, times.get('yarnThrown') ?? Infinity);
    const lead = first - times.get('bossCall');
    assert.ok(lead >= 2 && lead <= 4, `${stage.label} 案内のあと ${lead} 秒`);
    if (stage.chapter === 'snow') {
      const kinds = attacks.map((o) => o.kind);
      assert.ok(kinds.indexOf('bar') > kinds.indexOf('mover') && kinds.indexOf('bar') < kinds.lastIndexOf('mover'));
    }
    if (stage.chapter === 'home') {
      assert.ok(times.get('yarnThrown') < attacks[0].at);
      assert.ok(times.get('bossHit') - times.get('bossCame') < 6);
    }
  }
});

test('さいごの踏みつけ: 頭に飛び乗る途中で横や下を押しても、中央で踏んではねる', () => {
  for (const id of ['g1-1', '3-5', 'h1-5']) {
    const stage = stageById(id);
    const run = createRun({ stage, seed: stage.seed, charms: true });
    const s = run.state;
    const bot = createBot({ color: 'pink', greedy: true });
    while (!s.boss?.leap && s.time < 100 && s.phase !== 'offer') run.step(DT, { actions: bot.actions(s) });
    assert.ok(s.boss?.leap, id);
    for (let i = 0; i < 30 && !s.boss.leaving; i++) run.step(DT, { actions: ['left', 'down'] });
    assert.ok(s.boss.leaving && s.player.y > 4 && s.player.vy > 0, id);
    assert.equal(s.player.x, 0);
    run.step(DT, { actions: ['right'] });
    assert.equal(s.player.lane, 2);
  }
});

test('ネコ部長: 当てるたびに技が増え、さいごは ふんづけるまで何度でも近づいてくる', () => {
  const stage = stageById('boss-gotanda');
  for (let seed = 1; seed <= 12; seed++) {
    const { s, events } = play({ ...stage, seed }, 'pink');
    assert.equal(s.phase, 'cleared', `種 ${seed}: ${s.hitBy}`);
    assert.deepEqual(events.filter((e) => e.type === 'bossTrick').map((e) => e.level), [1, 2]);
  }
  // 1 つ目の技のあいだは書類だけ。スタンプは、1 回当ててから
  const run = createRun({ seed: stage.seed, stage });
  const s = run.state;
  s.safe = 1e9;
  const step = (n) => { const out = []; for (let i = 0; i < n * 60; i++) out.push(...run.step(DT)); return out; };
  step(6);
  assert.ok(s.obstacles.length && s.obstacles.every((o) => o.kind === 'low'));
  s.boss.flying.push(0);
  step(5);
  assert.ok(s.obstacles.some((o) => o.kind === 'wall'));
  // とばないと、痛くないまま また来る。とべば勝ち
  s.boss.hp = 1;
  s.boss.flying.push(0);
  const missed = step(9).filter((e) => e.type === 'bossMissed');
  assert.ok(missed.length >= 2 && s.phase === 'run');
  while (s.boss.gap > 3.5 || s.boss.dizzy) run.step(DT);
  run.step(DT, { actions: ['jump'] });
  assert.ok(step(0.8).some((e) => e.type === 'bossDown'));
});

test('タコ船長: 足が近くにあれば、いつ とんでも ふめる。8 本で勝ち、けいとだまは出ない', () => {
  const stage = stageById('boss-beach');
  for (const early of [0.35, 0.5, 0.65, 0.8, 0.95]) {
    const run = createRun({ seed: stage.seed, stage });
    const s = run.state;
    const foot = () => s.obstacles.find((o) => o.kind === 'critter' && o.state === 'on' && o.home > s.travel);
    s.safe = 1e9;
    while (s.phase !== 'run' || !foot()) run.step(DT);
    s.safe = 0;
    s.obstacles = [foot()];
    s.player.lane = foot().lane;
    s.player.x = foot().x;
    while ((foot().home - s.travel) / s.speed > early) run.step(DT);
    const events = [...run.step(DT, { actions: ['jump'] })];
    for (let i = 0; i < 70; i++) events.push(...run.step(DT));
    assert.deepEqual(events.filter((e) => e.type === 'bossHit').map((e) => e.hp), [7], `${early} 秒前`);
  }
  for (let seed = 1; seed <= 12; seed++) {
    const { s, events } = play({ ...stage, seed }, 'pink');
    assert.equal(s.phase, 'cleared', `種 ${seed}: ${s.hitBy}`);
    assert.deepEqual(events.filter((e) => e.type === 'bossTrick').map((e) => e.level), [1, 2]);
    assert.ok(!events.some((e) => e.type === 'yarnThrown' || e.type === 'bossLast'));
  }
});

test('ふんで勝つボス: 2 回とんでも、長押しでも、空中で となりから移っても、飛びこえずに ふめる', () => {
  const presses = [
    { name: '1 回' }, { name: '長押し', hold: true }, { name: '2 回', again: 0.2 }, { name: '2 回 (おそめ)', again: 0.35 },
    { name: '2 回 長押し', again: 0.25, hold: true }, { name: '空中で横へ', side: 0.1 },
  ];
  for (const chapter of ['home', 'beach', 'kyoto']) {
    const stage = STAGES.find((x) => x.chapter === chapter);
    for (const color of ['pink', 'yellow', 'red']) {
      for (const { name, hold = false, again, side } of presses) {
        for (const early of [0.22, 0.4, 0.6, 0.8, 0.95]) {
          const run = createRun({ seed: stage.seed, stage, color });
          const s = run.state;
          const idle = () => { s.safe = 1e9; run.step(DT); };
          while (!s.boss) idle();
          while (s.boss.by !== 'stomp') { // ヤドカリは、けいとだまの段のあと
            if (!s.boss.flying.length && !s.boss.dizzy) s.boss.flying.push(0.1);
            idle();
          }
          const foot = () => s.obstacles.find((o) => o.kind === 'critter' && !o.decoy && o.state === 'on' && o.home > s.travel + s.speed * 1.3);
          while (!foot()) idle();
          const target = foot();
          s.obstacles = [target];
          const lane = side ? (target.lane + 1) % 3 === 0 ? 1 : target.lane + 1 : target.lane;
          Object.assign(s.player, { lane, x: LANES[lane], mode: 'run', y: 0, vy: 0 });
          Object.assign(s, { safe: 0, charms: 0, powers: {} });
          while ((target.home - s.travel) / s.speed > early) run.step(DT);
          const events = [];
          for (let i = 0; s.travel < target.home + 8 && s.phase === 'run'; i++) {
            const actions = i === 0 || (again && i === Math.round(again * 60)) ? ['jump'] : side && i === Math.round(side * 60) ? [target.lane < lane ? 'left' : 'right'] : [];
            events.push(...run.step(DT, { actions, hold }));
          }
          assert.equal(events.filter((e) => e.type === 'bossHit').length, 1, `${stage.id} ${color} ${name} ${early} 秒前`);
        }
      }
    }
  }
});

test('おそうじロボ: ゴミぶくろへ 1 回とぶだけで、踏んではねて、けいとだまが とれる。3 つ詰まらせると、ふんづけなくても勝ち', () => {
  for (const stage of [stageById('boss-town'), ...STAGES.filter((x) => x.chapter === 'town')]) {
    for (const early of [0.3, 0.45, 0.6, 0.75, 0.95]) {
      for (const side of [0, 1, 2]) {
        const run = createRun({ seed: stage.seed, stage });
        const s = run.state;
        s.safe = 1e9;
        const bag = () => s.obstacles.find((o) => o.soft && o.lane === side && o.d > s.travel + 20);
        while (s.phase !== 'run' || !bag()) run.step(DT);
        const { home } = bag();
        s.obstacles = s.obstacles.filter((o) => o.home === home);
        Object.assign(s.player, { lane: side, x: bag().x });
        s.safe = 0;
        while ((home - s.travel) / s.speed > early) run.step(DT);
        const events = [...run.step(DT, { actions: ['jump'] })];
        while (s.travel < home + 12) events.push(...run.step(DT));
        const count = (type) => events.filter((e) => e.type === type).length;
        assert.deepEqual([count('stomped'), count('yarnThrown'), count('charmUsed') + count('hit')], [1, 1, 0], `${stage.id} ${early} 秒前 レーン ${side}`);
      }
    }
  }
  for (let seed = 1; seed <= 12; seed++) {
    const { s, events } = play({ ...stageById('boss-town'), seed }, 'pink');
    assert.equal(s.phase, 'cleared', `種 ${seed}: ${s.hitBy}`);
    assert.ok(!events.some((e) => e.type === 'bossLast'));
    assert.equal(s.stats.stomps, 0, '「ちびキャラを ふむ」の数には入れない');
  }
});

/** ボス面で、いちばん手前の kind の列だけを残し、before 秒前に action をして通りすぎる。減った体力を返す */
function meet(id, kind, { action = null, before = 0.3, pick = () => true, safe = 0 } = {}) {
  const stage = stageById(id);
  const run = createRun({ seed: stage.seed, stage });
  const s = run.state;
  s.safe = 1e9;
  const row = () => s.obstacles.filter((o) => o.kind === kind && o.home > s.travel + 12);
  while (s.phase !== 'run' || !row().some(pick)) {
    if (s.phase === 'run' && s.boss.hp > 1 && s.time > 12) s.boss.hp = 1; // あとの段の技も出す
    run.step(DT);
  }
  const target = row().find(pick);
  s.obstacles = s.obstacles.filter((o) => Math.abs(o.home - target.home) < 1);
  s.items = [];
  s.boss.hp = s.boss.max;
  s.safe = safe;
  Object.assign(s.player, { lane: target.lane, x: target.x });
  const events = [];
  let left = action;
  while (s.travel < target.home + 5 && s.phase === 'run') {
    const now = left && (target.home - s.travel) / s.speed < before;
    events.push(...run.step(DT, { actions: now ? [left] : [] }));
    if (now) left = null;
  }
  return { hits: events.filter((e) => e.type === 'bossHit').length, events, phase: s.phase };
}

test('のこりのボス: 当て方どおりに切りぬけたときだけ、横 1 列で 1 回ぶん', () => {
  // キツネは本物だけ。にせものを ふんでも、いたくないが数えない
  assert.equal(meet('boss-kyoto', 'critter', { action: 'jump', before: 0.5, pick: (o) => !o.decoy }).hits, 1);
  const fake = meet('boss-kyoto', 'critter', { action: 'jump', before: 0.5, pick: (o) => o.decoy });
  assert.deepEqual([fake.hits, fake.phase, fake.events.filter((e) => e.type === 'decoy').length], [0, 'run', 1]);
  // 雪玉は とびこえると 1 回
  assert.equal(meet('boss-snow', 'mover', { action: 'jump', before: 0.36 }).hits, 1);
  assert.equal(meet('boss-snow', 'low', { action: 'jump', before: 0.36 }).hits, 0);
  // コンセントは すべりぬけると 1 回
  assert.equal(meet('boss-cyber', 'bar', { action: 'down', before: 0.25 }).hits, 1);
  // パンは、よけ方を問わない。ぶつかった列は数えない
  assert.equal(meet('boss-paris', 'low', { action: 'jump', before: 0.36 }).hits, 1);
  assert.equal(meet('boss-paris', 'bar', { action: 'down', before: 0.25 }).hits, 1);
  assert.deepEqual([meet('boss-paris', 'low').hits, meet('boss-paris', 'low').phase], [0, 'down']);
});

test('パリ: 横に並んだパンは、どのレーンでぶつかっても回避にならない', () => {
  for (const lane of [0, 1, 2]) {
    const { hits, phase } = meet('boss-paris', 'low', { pick: (o) => o.lane === lane });
    assert.deepEqual([hits, phase], [0, 'down'], String(lane));
  }
  const stage = stageById('4-1');
  const run = createRun({ stage, seed: stage.seed, charms: true });
  const bot = createBot({ color: 'pink', greedy: true });
  const s = run.state;
  while (!s.boss && s.time < 60 && s.phase !== 'offer') run.step(DT, { actions: bot.actions(s) });
  const before = s.charms;
  const deadline = s.time + 6; // 案内を読み終え、最初のパンが届くまで待つ
  while (s.time < deadline && s.charms === before) run.step(DT);
  assert.equal(s.charms, before - 1);
  assert.equal(s.boss.hp, s.boss.max);
});

test('のこりのボス: 取ってすぐ当たる物、さいごに ふむボス、段ごとに当て方の変わるボス', () => {
  const count = (events, type) => events.filter((e) => e.type === type).length;
  const lamps = play(stageById('boss-festival'), 'pink').events;
  assert.deepEqual([count(lamps, 'bossToken'), count(lamps, 'yarnThrown'), count(lamps, 'bossLast')], [8, 0, 0]);
  const chase = play(stageById('boss-newyork'), 'pink').events;
  assert.deepEqual([count(chase, 'bossToken'), count(chase, 'bossLast'), count(chase, 'bossDown')], [6, 1, 1]);
  const king = play(stageById('boss-home'), 'pink').events;
  assert.deepEqual(king.filter((e) => e.type === 'bossCall').map((e) => e.text), stageById('boss-home').boss.calls);
  assert.equal(count(king, 'bossLast'), 1);
});

test('ボス: どの並びでも勝てる', () => {
  for (const stage of DUELS) {
    for (let seed = 1; seed <= 6; seed++) {
      const { s } = play({ ...stage, seed }, 'pink');
      assert.equal(s.phase, 'cleared', `${stage.id} 種 ${seed}: ${s.hitBy}`);
    }
  }
});

test('ボス: 落としてくる物は、見えてから 1.4 秒より前に ぶつからない', () => {
  for (const stage of DUELS) {
    const run = createRun({ seed: stage.seed, stage });
    run.state.safe = 1e9;
    while (run.state.phase !== 'run' || run.state.time < 8) run.step(DT);
    assert.ok(run.state.boss.gap / run.state.speed > 1.4, stage.id);
  }
});

test('全 10 面で 10 体を一度ずつ倒し、最後の海で終了。ボーナスは任意', () => {
  assert.deepEqual(ROUTE.map((s) => s.label), ['1-1', '1-2', '1-3', '1-4', '1-5', '2-1', '2-2', '2-3', '2-4', '2-5']);
  assert.deepEqual(ROUTE.map((s) => s.chapter), ['gotanda', 'beach', 'town', 'kyoto', 'festival', 'snow', 'paris', 'newyork', 'cyber', 'home']);
  assert.deepEqual(ROUTE.map((s) => s.chapter), CHAPTERS, '面の順は、街の順と同じ');
  assert.equal(new Set(ROUTE.map((s) => s.boss.name)).size, 10);
  assert.equal(new Set(ROUTE.map((s) => s.visit)).size, 10);
  assert.equal(PLAYABLE.length, 12);
  for (const group of GROUPS) {
    const list = stagesOf(group);
    const bonus = list.at(-1);
    assert.equal(list.length, 6);
    assert.ok(bonus.bonus);
    assert.equal(new Set(list.slice(0, 5).map((s) => s.world)).size, 5);
    assert.equal(nextStage(bonus), null);
    assert.ok(!isOpen({}, bonus) && isOpen({ [list[4].id]: 1 }, bonus));
  }
  assert.equal(nextStage(ROUTE.at(-1)), null);
  assert.equal(totalStars(Object.fromEntries(PLAYABLE.map((s) => [s.id, 7]))), 36);
  assert.equal(currentStage({ 'g1-1': 7, 'g1-2': 7, 'g1-3': 5 }).label, '1-4');
  assert.ok(!isOpen({ 'g1-1': 1 }, ROUTE[5]) && isOpen({ [ROUTE[4].id]: 1 }, ROUTE[5]));
  assert.ok(!beatBossOf({ 'h1-4': 1 }, 'home') && beatBossOf({ 'h1-5': 1 }, 'home'));
  assert.deepEqual(parseStages({ 'boss-gotanda': 3 }), { 'boss-gotanda': 3 });
  assert.ok(beatBossOf({ 'boss-gotanda': 1 }, 'gotanda') && beatBossOf({ 'g1-1': 1 }, 'gotanda') && !beatBossOf({ '1-1': 1 }, 'gotanda'));
});

test('結果画面のまま別タブで先へ進んだらクリア済みの面に戻さない。全クリアや初期化なら面選択', () => {
  const [a, b, c] = ROUTE;
  const stars = { [a.id]: 1 };
  assert.equal(resultTarget(a, true, stars), b);
  stars[b.id] = 1;
  assert.equal(resultTarget(a, true, stars), c);
  assert.equal(resultTarget(b, false, stars), b);
  assert.equal(resultTarget(b, true, {}), null);
  assert.equal(resultTarget(a, true, Object.fromEntries(ROUTE.map((s) => [s.id, 1]))), null);
});

test('通常面の道中は、速さと間隔を除いても最初の 8 列までに別の並びになる', () => {
  const roads = new Map();
  for (const stage of STAGES) {
    const run = createRun({ seed: stage.seed, stage, charms: true });
    const rows = new Map();
    while (rows.size < 8 && !run.state.boss && run.state.time < 100) {
      run.state.safe = 1e9;
      run.step(DT);
      for (const o of run.state.obstacles) {
        if (o.home >= stage.length) continue;
        if (!rows.has(o.home)) rows.set(o.home, ['', '', '']);
        rows.get(o.home)[o.lane] = o.kind;
      }
    }
    const road = [...rows.values()].slice(0, 8).map((r) => r.join(','));
    assert.ok(road.length, stage.label);
    for (const [label, other] of roads) {
      const n = Math.min(road.length, other.length);
      assert.notDeepEqual(road.slice(0, n), other.slice(0, n), `${label} と ${stage.label}`);
    }
    roads.set(stage.label, road);
  }
});

test('1-3 は最初に横へ動くだけでは、おまもりがあってもボスまで届かない', () => {
  const stage = stageById('g1-3');
  for (const actions of [['left'], [], ['right']]) {
    const run = createRun({ seed: stage.seed, stage, charms: true });
    while (run.state.phase === 'ready') run.step(DT);
    run.step(DT, { actions });
    while (run.state.phase === 'run' && !run.state.boss && run.state.time < 60) run.step(DT);
    assert.equal(run.state.phase, 'down', actions[0] ?? '中央');
  }
});

test('おまもりは貝がら 1 つと入れかわるだけで、面の並びを変えない', () => {
  const layout = (stage, charms) => {
    const run = createRun({ seed: stage.seed, stage, charms });
    const seen = new Map();
    while (!run.state.boss) { // ボスが出るまでの道
      run.state.safe = 1e9;
      run.step(DT);
      for (const o of [...run.state.obstacles, ...run.state.items]) seen.set(o.id, `${o.kind} ${o.lane} ${o.x} ${o.y}`);
    }
    return [...seen.values()];
  };
  for (const stage of STAGES) {
    const [plain, charmed] = [layout(stage, false), layout(stage, true)];
    const changed = plain.flatMap((o, i) => (o === charmed[i] ? [] : [[o.split(' ')[0], charmed[i]?.split(' ')[0]]]));
    assert.equal(plain.length, charmed.length, stage.id);
    assert.ok(changed.length <= 1 && changed.every(([a, b]) => a === 'shell' && b === 'charm'), `${stage.id} ${JSON.stringify(changed)}`);
  }
});

test('ミッションは どれも、一本道の どこかの面で できる', () => {
  const best = {};
  const total = {};
  for (const stage of ROUTE) {
    const { s } = play(stage, 'yellow', { charms: !stage.bonus, center: true });
    assert.equal(s.stats.score, Math.floor(s.score), stage.id);
    for (const [k, v] of Object.entries(s.stats)) {
      best[k] = Math.max(best[k] ?? 0, v);
      total[k] = (total[k] ?? 0) + v;
    }
  }
  total.nearMiss += best.nearMiss; // ギリギリは、ねらわない自動プレイだと 1 周で 19 回。ためられるので、1 面だけ遊び直せば届く
  for (const m of MISSIONS) assert.ok((m.once ? best : total)[m.stat] >= m.goal, m.id);
});

test('スタートは一本道: 五反田から番号順に、ぜんぶの面を 1 回ずつ通る', () => {
  const records = {};
  const walked = [];
  while (walked.length < ROUTE.length) {
    const stage = currentStage(records);
    assert.ok(isOpen(records, stage), stage.id);
    walked.push(stage);
    records[stage.id] = 1;
  }
  assert.deepEqual(walked, ROUTE);
});

test('どのボスにも、戦っている間ずっと出す 戦い方の ことばがある', () => {
  for (const { id, boss } of ROUTE.filter((s) => s.boss)) {
    assert.equal(boss.calls.filter(Boolean).length, boss.ways.length, id);
  }
});
