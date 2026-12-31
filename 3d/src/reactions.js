// 走っている間の出来事に、絵で反応する (粒・つぶれ・ひねり・カメラのゆれ)。
// 本番のプレイとタイトルのムービーで同じ物を使う。音・文字・点は main.js が受けもつ。

import { DUST } from './fx.js';

/** 手を振るコマでだけ、落としたことを知らせる。横に並んだ物もまとめて 1 回。 */
export function poseChief(chief, s, dt, pose, onBossAttack) {
  const { dropped } = chief;
  pose.slam = Boolean(dropped) && dropped !== 'low';
  pose.throwing = dropped === 'low';
  chief.boss.update(dt, pose);
  chief.dropped = null;
  if (dropped && s.phase === 'run' && s.boss.hp > 0) onBossAttack?.(s.stage.boss.tricks);
}

/** 戻り値を (出来事, その回の state) で呼ぶ */
export function createReactions(view) {
  const { fx } = view;
  const dust = (x, n, dir = 0) => fx.dust(x, n, dir, DUST[view.worldId]);
  const ahead = (s, d) => view.zOf(s.travel - d);
  const on = {
    crouch() {
      view.squash(0.42);
    },
    jumped(e, s) {
      view.squash(-0.55);
      dust(s.player.x, 4);
      if (s.chain > 0 || s.combo?.multiplier > 1) view.twirl();
    },
    doubleJumped(e, { player: p }) {
      view.squash(-0.6);
      view.twirl();
      fx.ring(p.x, p.y + 0.1, 0, { color: '#ffd9d0', size: 1.3 });
    },
    landed({ impact }, { player: p }) {
      view.squash(Math.min(0.75, impact / 26));
      dust(p.x, Math.round(impact / 2.2));
      if (impact > 20) {
        fx.ring(p.x, 0.05, 0, { size: 1.9 });
        view.kickCamera(0.35);
      }
    },
    moved({ dir }, { player: p }) {
      if (p.mode !== 'air') dust(p.x, 3, dir);
    },
    edge() {
      view.squash(0.15);
    },
    slid(e, { player: p }) {
      dust(p.x, 5);
    },
    shell({ x, y }) {
      fx.sparkle(x, y, 0.2, '#ffd9e2', 3);
    },
    stomped({ id, x }) {
      view.flatten(id);
      view.squash(-0.5);
      view.twirl();
      view.kickCamera(0.3);
      fx.ring(x, 0.5, 0, { color: '#ffe27a', size: 2 });
      fx.burst(x, 0.5, 0, ['#ffd23f', '#ffffff', '#ff8fa3'], 10, 5);
    },
    nearMiss({ chain }, { player: p }) {
      if (chain > 1) fx.sparkle(p.x, p.y + 1, 0.4, '#8fe0ff', 3 + chain * 2);
    },
    overFlock(e, { player: p }) {
      view.twirl();
      fx.confetti(p.x, p.y + 0.6, 0, 40);
    },
    faster() {
      view.kickCamera(0.25);
    },
    bumped() {
      view.squash(0.4);
      view.kickCamera(0.4);
    },
    hit({ kind }, { player: p }) {
      view.miku.setMood('dizzy');
      view.kickCamera(1);
      view.squash(0.8);
      fx.burst(p.x, 0.9, -0.4, kind === 'wall' ? ['#ffffff', '#ffd23f'] : ['#ffffff', '#ffb0a0', '#ffd23f'], 16, 6);
    },
    smashed({ id, x, d }, s) {
      view.fling(id, s.player.x);
      view.kickCamera(0.45);
      fx.burst(x, 1, ahead(s, d), ['#ffd23f', '#ff8a3d', '#4fb8ff', '#ffffff'], 14, 7);
    },
    bubblePopped(e, { player: p }) {
      fx.bubbles(p.x, p.y + 0.7, 0.2, 16);
      view.kickCamera(0.6);
    },
    charmUsed(e, { player: p }) {
      fx.burst(p.x, p.y + 0.8, 0.3, ['#ff5a5f', '#ffd24a', '#fffaf0'], 22, 7);
      fx.ring(p.x, p.y + 0.7, 0.2, { size: 3, flat: false });
      view.kickCamera(0.6);
      view.twirl();
    },
    charm(e, { player: p }) {
      fx.sparkle(p.x, p.y + 0.9, 0.4, '#ffd24a', 14);
      fx.ring(p.x, p.y + 0.7, 0.2, { size: 2.4, flat: false });
    },
    treat(e, { player: p }) {
      fx.confetti(p.x, 2.6, -3, 60);
    },
    yarnThrown({ x, y }) {
      view.throwYarn(x, y);
      view.squash(-0.5);
    },
    bossHit() {
      const at = view.bossHit();
      if (at) fx.burst(at.x, at.y, at.z, ['#ff9a2e', '#ffd24a', '#ffffff'], 30, 9);
      view.kickCamera(0.7);
    },
    bossDown(e, { player: p }) {
      fx.confetti(p.x, 2.6, -3, 120);
      view.cheer(2);
    },
    letter({ x, y }) {
      fx.sparkle(x, y, 0.3, '#ffd23f', 9);
    },
    word(e, { player: p }) {
      fx.confetti(p.x, 2.4, -1.5, 80);
    },
    powerStarted({ kind }, { player: p }) {
      if (kind === 'fever') {
        view.miku.setMood('happy');
        view.kickCamera(0.7);
        view.twirl();
      }
      fx.sparkle(p.x, p.y + 0.8, 0.4, '#ffffff', 10);
      fx.ring(p.x, p.y + 0.7, 0.2, { size: 2.4, flat: false });
    },
    powerEnded({ kind }, { player: p }) {
      if (kind !== 'fever') return;
      view.miku.setMood('normal');
      fx.ring(p.x, 0.1, 0, { size: 2.4 });
    },
    phase({ phase }, { player: p }) {
      if (phase !== 'goal') return;
      view.miku.setMood('happy');
      view.twirl();
      fx.confetti(p.x, 2.6, -2.5, 90);
    },
    passedBest() {
      fx.confetti(0, 2.5, -2, 70);
    },
    tutorialOk(e, { player: p }) {
      fx.sparkle(p.x, p.y + 1.4, 0.3, '#ffd23f', 8);
    },
    bonked() {
      view.kickCamera(0.5);
    },
    /** ムービーだけ: 貝がらが、まわりへ はじけとぶ */
    shellBurst(e, { player: p }) {
      view.burstShells(p.x, p.y + 0.7, 14);
      fx.burst(p.x, p.y + 0.8, 0.4, ['#ffd23f', '#ffffff', '#ff8fa3', '#8fe0ff'], 26, 8);
      fx.ring(p.x, p.y + 0.7, 0.2, { size: 3, flat: false });
    },
  };
  return (e, state) => on[e.type]?.(e, state);
}

export const dustColor = (world) => DUST[world];
