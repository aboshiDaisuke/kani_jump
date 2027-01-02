// コースの部品表。1 つの部品 = 手で組んだ「避け方のある並び」。
//
// rows は手前から順に 1 拍ずつ。3 文字が左・中・右のレーン。
//   .  なにもない          o  貝がら (地面)        j  貝がらのジャンプの弧
//   L  低い物   l  低い物 + 飛びこえる弧の貝がら
//   B  くぐる物 b  くぐる物 + 下をくぐる貝がら
//   W  大きな壁             M  迫ってくる物  m  迫ってくる物 + 弧の貝がら
//   D  ちびキャラの にせもの (ボスだけ)
//   C  ちびキャラ           c  ちびキャラ + 踏んだあとの弧の貝がら
//   F  鳥の群れ (跳ばなければ当たらない)      f  鳥の群れ + 下を走りぬける貝がら
//   P  ごほうびの場所       H  ジャンプで届く高さの ごほうびの場所
//   Y  ゴミぶくろを踏んで はねた先の、けいとだまだけの場所 (1 つ手前の段の袋から、貝がらの弧で つなぐ)
//      (P と H は、文字 → パワーアップ → 貝がら の順に、出番の来ているものが入る)
//
// 位置はすべて「秒」で決まるので、スピードが上がってもリズムは変わらない。
// 1 つの部品の貝がらは、全部つなげると安全な (またはかっこいい) 通り道になる。
// ステージでは、ここに書いたレーンのままだと まん中にかたよるので、spread.js が安全なレーンへ散らす。
// 跳ぶしかない物のあとの群れは、着地してから来るように 4 拍以上あける (test で確かめている)。
// tier: ふつう・むずかしい での段。easy / hard: かんたん・むずかしい だけの段 (config.js の DIFFICULTIES が選ぶ)。neko: ボスの得意技 (stages.js の tricks が選ぶ)。
// easy のついた部品は、どこかのレーンが はじめから終わりまで あいている (test で確かめている)。
// rigid: 踏みつけの連続のように、体の動きと拍がぴったり合う部品 (拍をちぢめない)

export const BEAT = 0.3;
export const BOUNCE_BEAT = 0.285; // 3 拍で、踏みつけ 1 回ぶんの滞空

export const PATTERNS = [
  // ---- 0: はじめて ----
  { id: 'wall', tier: 0, easy: 0, rows: ['.o.', 'o..', 'oW.', 'o..', 'P..'] },
  { id: 'low', tier: 0, easy: 0, rows: ['.o.', '...', '.l.', '...', '.P.'] },
  { id: 'lowRow', tier: 0, rows: ['.o.', '...', 'LlL', '...', '.P.'] },
  { id: 'barRow', tier: 0, rows: ['.o.', '...', 'BbB', '...', '.P.'] },
  { id: 'doubleWall', tier: 0, easy: 0, rows: ['o..', 'oWW', 'oWW', 'o..'] },
  { id: 'critter', tier: 0, easy: 0, rows: ['.o.', '.o.', '...', '.c.', '...', '...', '.P.'] },
  { id: 'bigGap', tier: 0, easy: 0, rows: ['.o.', 'WoW', 'WoW', '.o.', '.P.'] },
  { id: 'mover', tier: 0, easy: 1, rows: ['..o', 'M.o', '..o', '..P', '...', '...'] },

  // ---- 1: なれてきた ----
  { id: 'twoGates', tier: 1, rows: ['o..', 'oWW', 'o..', '.o.', '..o', 'WWo', '..o'] },
  { id: 'jumpSlide', tier: 1, rows: ['LlL', '...', '...', '...', 'BbB', '...', '.P.'] },
  { id: 'slideJump', tier: 1, rows: ['BbB', '...', '...', '...', 'LlL', '...', '.P.'] },
  { id: 'chain3', tier: 1, easy: 1, rigid: true, rows: ['.o.', '...', '.c.', '...', '...', '.c.', '...', '...', '.c.', '...', '...', '.P.'] },
  { id: 'hallLow', tier: 1, rows: ['.o.', 'WoW', 'W.W', 'WlW', 'W.W', '.P.'] },
  { id: 'hallBar', tier: 1, rows: ['.o.', 'WoW', 'WbW', 'W.W', '.P.'] },
  { id: 'sideMovers', tier: 1, easy: 2, rows: ['.o.', 'MoM', '.o.', '.P.', '...', '...'] },
  { id: 'choose', tier: 1, rows: ['...', 'BlW', '...', '...', 'P..', 'P..'] },
  { id: 'lowTwice', tier: 1, rows: ['LlL', '...', '...', '...', 'LlL', '...', '.P.'] },
  { id: 'critterDoor', tier: 1, rows: ['.o.', '...', 'WcW', '...', '...', '.H.'] },

  // ---- 2: いそがしい ----
  { id: 'threeGates', tier: 2, rows: ['oWW', 'o..', '.o.', 'WoW', '.o.', '..o', 'WWo', '..P'] },
  { id: 'chainZig', tier: 2, rigid: true, rows: ['o..', '...', 'c..', '...', '...', '.c.', '...', '...', '..c', '...', '...', '..P'] },
  { id: 'hopHop', tier: 2, rows: ['LlL', '...', '...', 'LlL', '...', '...', 'LlL', '...', '.P.'] },
  { id: 'mixRow', tier: 2, rows: ['WlB', '...', '...', '...', 'BWl', '...', 'P..'] },
  { id: 'moverLow', tier: 2, rows: ['...', 'MlM', '...', '...', '...', 'oWW', 'P..'] },
  { id: 'slalomMovers', tier: 2, rows: ['Mo.', '.o.', '..o', '.Mo', '..o', '...', '...', '..P'] },
  { id: 'hallLong', tier: 2, rows: ['WoW', 'WbW', 'W.W', 'WoW', 'WlW', 'W.W', '.P.'] },
  { id: 'slideSlide', tier: 2, rows: ['BbB', '...', '...', 'BbB', '...', '...', 'LlL', '...', 'P..'] },
  { id: 'critterWall', tier: 2, rigid: true, rows: ['.o.', '...', 'WcW', '...', '...', 'LcL', '...', '...', '.P.'] },
  { id: 'prizeOver', tier: 2, rows: ['.o.', 'W.W', 'WLW', 'W.W', '...', '.H.'] },
  { id: 'flockRow', tier: 2, rows: ['.o.', '...', 'FfF', '...', '...', '.P.'] },
  { id: 'lowFlock', tier: 2, rows: ['LlL', '...', '...', '...', 'FfF', '...', '.P.'] },
  { id: 'flockBeside', tier: 2, rows: ['.o.', '...', 'FlF', '...', '...', '.P.'] },
  { id: 'flockHall', tier: 2, rows: ['.o.', 'WoW', 'WfW', 'W.W', '.P.'] },

  // ---- 3: てごわい ----
  { id: 'barSlalom', tier: 3, rows: ['bWW', '...', '...', 'WbW', '...', '...', 'WWb', '...', '..P'] },
  { id: 'farGates', tier: 3, rows: ['oWW', 'o..', '.o.', '..o', 'WWo', '..o', '.o.', 'o..', 'oWW', 'P..'] },
  { id: 'chainRow', tier: 3, rigid: true, rows: ['...', '.c.', '...', '...', 'LcL', '...', '...', 'BcB', '...', '...', '.H.'] },
  { id: 'moverRow', tier: 3, rows: ['...', 'MmM', '...', '...', '...', '...', 'BbB', '...', '.P.'] },
  { id: 'lowBarLow', tier: 3, rows: ['LlL', '...', '...', 'BbB', '...', '...', 'LlL', '...', '...', 'BbB', '.P.'] },
  { id: 'corners', tier: 3, rows: ['lWW', '...', '...', 'WlW', '...', '...', 'WWl', '...', '..P'] },
  { id: 'patchwork', tier: 3, rows: ['LbW', '...', '...', 'WLb', '...', '...', 'bWL', '...', 'P..'] },
  { id: 'flockLow', tier: 3, rows: ['...', 'FfF', '...', '...', 'LlL', '...', '...', '...', 'FfF', '...', 'P..'] },
  { id: 'slideFlockJump', tier: 3, rows: ['BbB', '...', '...', 'FfF', '...', '...', 'LlL', '...', '.P.'] },
  { id: 'critterFlock', tier: 3, rigid: true, rows: ['.o.', '...', 'FcF', '...', '...', 'FcF', '...', '...', '...', '...', 'FfF', '...', '.P.'] },

  // ---- 4: たつじん ----
  { id: 'chain6', tier: 4, rigid: true, rows: ['...', 'cW.', '...', '...', 'Wc.', '...', '...', '.Wc', '...', '...', 'WcW', '...', '...', 'cWW', '...', '...', 'P..'] },
  { id: 'rush', tier: 4, rows: ['oWW', 'o..', '..o', 'WWo', '..o', 'o..', 'oWW', '...', '...', 'BbB', '...', 'P..'] },
  { id: 'moverStorm', tier: 4, rows: ['M.M', '...', '.M.', '...', 'M.M', '...', '...', '...', 'LlL', '...', '.P.'] },
  { id: 'needle', tier: 4, rows: ['WlW', '...', '...', 'bWW', '...', '...', 'WlW', '...', '...', 'WWb', '..P'] },
  { id: 'fullMix', tier: 4, rows: ['BLB', '...', '...', 'WBL', '...', '...', 'LWB', '...', '...', 'LlL', '...', '.P.'] },
  { id: 'flockZig', tier: 4, rows: ['lFF', '...', '...', '...', 'FFl', '...', '...', '...', 'FlF', '...', 'P..'] },
  { id: 'flockStorm', tier: 4, rows: ['LlL', '...', '...', '...', 'FfF', '...', '...', 'BbB', '...', '...', 'LlL', '...', '...', '...', 'FfF', '...', 'P..'] },

  // ---- かんたん だけ ----
  { id: 'easyBar', easy: 0, rows: ['.o.', '...', 'Bb.', '...', '.P.'] },
  { id: 'easyLow', easy: 0, rows: ['.o.', '...', 'Ll.', '...', '.P.'] },
  { id: 'easySteps', easy: 0, rows: ['.o.', 'W..', '.o.', '.o.', 'W..', '.P.'] },
  { id: 'easyHop', easy: 1, rows: ['.o.', '...', '.l.', '...', '...', '.l.', '...', '.P.'] },
  { id: 'easyGates', easy: 1, rows: ['.o.', 'WoW', '.o.', '.o.', 'WoW', '.P.'] },
  { id: 'easyMix', easy: 1, rows: ['.o.', '...', 'Ll.', '...', '...', 'Bb.', '...', '.P.'] },
  { id: 'easyFriends', easy: 2, rows: ['.o.', '...', '.c.', '...', '...', '...', 'c..', '...', '...', 'P..'] },
  { id: 'easySlide', easy: 2, rows: ['.o.', '...', '.b.', '...', '...', '.l.', '...', '.P.'] },

  // ---- むずかしい だけ (ちがう避け方が 1 列にまざる) ----
  { id: 'hardMix', hard: 3, rows: ['LWB', '...', '...', 'BLW', '...', '...', 'WBL', '...', 'P..'] },
  { id: 'hardGates', hard: 3, rows: ['bWW', '...', '...', 'LbL', '...', '...', 'WWl', '...', '..P'] },
  { id: 'hardFlock', hard: 3, rows: ['FlB', '...', '...', '...', 'BFl', '...', '...', '..P'] },
  { id: 'hardRush', hard: 4, rows: ['LbW', '...', '...', 'MoM', '...', '...', '...', 'WlB', '...', '...', 'BbB', '...', '.P.'] },

  // ---- ネコ部長 だけ (L = 書類の山、W = だめスタンプ)。段は、けいとだまを当てた数 ----
  { id: 'nekoRow', neko: 0, rows: ['.o.', '...', 'LlL', '...', '...', '...', '.P.'] },
  { id: 'nekoPair', neko: 0, rows: ['.o.', '...', 'Ll.', '...', '...', 'P..'] },
  { id: 'nekoOne', neko: 0, rows: ['.o.', '...', '.l.', '...', '...', '.P.'] },
  { id: 'nekoStamps', neko: 1, rows: ['.o.', 'o..', 'oWW', 'o..', '...', 'P..'] },
  { id: 'nekoStamp', neko: 1, rows: ['.o.', 'o..', 'oW.', 'o..', '...', 'P..'] },
  { id: 'nekoGate', neko: 1, rows: ['.o.', '.o.', 'WoW', '.o.', '...', '.P.'] },
  { id: 'nekoBoth', neko: 2, rows: ['LlL', '...', '...', '...', '...', 'oWW', 'o..', 'P..'] },
  { id: 'nekoTwice', neko: 2, rows: ['o..', 'oWW', 'o..', '.o.', '..o', 'WWo', '..o', '..P'] },
  { id: 'nekoRest', neko: 0, rest: true, rows: ['.o.', '.o.', '.P.', '.o.'] },
  { id: 'nekoRestSide', neko: 0, rest: true, rows: ['o..', '.o.', '..o', '..P', '...'] },
  { id: 'nekoRestHop', neko: 0, rest: true, rows: ['.o.', '...', '.j.', '...', '.P.'] },

  // ---- タコ船長 だけ (c = 砂から出た足の先、W = 立ちふさがる足)。段は、ふんだ数で上がる ----
  { id: 'takoOne', tako: 0, rows: ['.o.', '...', '.c.', '...', '...', '.P.'] },
  { id: 'takoSide', tako: 0, rows: ['o..', '...', 'c..', '...', '...', 'P..'] },
  { id: 'takoWalls', tako: 0, rows: ['o..', 'oWW', 'o..', '...', 'c..', '...', '...', 'P..'] },
  { id: 'takoGuard', tako: 1, rows: ['.o.', '...', 'WcW', '...', '...', '.P.'] },
  { id: 'takoBeside', tako: 1, rows: ['..o', '...', 'WWc', '...', '...', '..P'] },
  { id: 'takoTwice', tako: 2, rigid: true, rows: ['.o.', '...', '.c.', '...', '...', '.c.', '...', '...', '.P.'] },
  { id: 'takoDoors', tako: 2, rigid: true, rows: ['.o.', '...', 'WcW', '...', '...', 'WcW', '...', '...', '.P.'] },
  { id: 'takoRest', tako: 0, rest: true, rows: ['.o.', '.o.', '.P.', '.o.'] },
  { id: 'takoRestSide', tako: 0, rest: true, rows: ['o..', '.o.', '..o', '..P', '...'] },
  { id: 'takoRestHop', tako: 0, rest: true, rows: ['.o.', '...', '.j.', '...', '.P.'] },

  // ---- おそうじロボ だけ (L = ゴミぶくろ、B = モップの のれん、M = ゴミ玉)。ゴミぶくろを踏むと、すぐ先の Y に出る 高い けいとだまへ とどく。高くはねるので、Y のあとは広くあける ----
  { id: 'roboRow', robo: 0, rows: ['.o.', '...', 'LLL', '.Y.', '...', '...', '...'] },
  { id: 'roboPair', robo: 0, rows: ['.o.', '...', 'LL.', '.Y.', '...', '...', '...'] },
  { id: 'roboBag', robo: 0, rows: ['.o.', '...', '.L.', '.Y.', '...', '...', '...'] },
  { id: 'roboMops', robo: 1, rows: ['.o.', '...', 'BbB', '...', '...', '...', '.L.', '.Y.', '...', '...', '...'] },
  { id: 'roboMop', robo: 1, rows: ['.o.', '...', 'Bb.', '...', '...', '...', 'LL.', '.Y.', '...', '...', '...'] },
  { id: 'roboBalls', robo: 2, rows: ['.o.', 'MoM', '.o.', '...', '...', '.L.', '.Y.', '...', '...', '...'] },
  { id: 'roboBoth', robo: 2, rows: ['LLL', '.Y.', '...', '...', '...', '...', 'BbB', '...', '...'] },
  { id: 'roboRest', robo: 0, rest: true, rows: ['.o.', '.o.', '.P.', '.o.'] },
  { id: 'roboRestSide', robo: 0, rest: true, rows: ['o..', '.o.', '..o', '..P', '...'] },
  { id: 'roboRestHop', robo: 0, rest: true, rows: ['.o.', '...', '.j.', '...', '.P.'] },

  // ---- きゅうびの キツネ だけ (C = しっぽの動く本物、D = にせもの、W = きつね火)。本物に貝がらは付けない (しっぽで見わける) ----
  { id: 'foxPair', kitsune: 0, rows: ['.o.', '...', 'DC.', '...', '...', '...'] },
  { id: 'foxApart', kitsune: 0, rows: ['.o.', '...', 'C.D', '...', '...', '...'] },
  { id: 'foxFire', kitsune: 0, rows: ['o..', 'oWW', 'o..', '...', '.DC', '...', '...', '...'] },
  { id: 'foxMiddle', kitsune: 1, rows: ['.o.', '...', 'DCD', '...', '...', '...'] },
  { id: 'foxEdge', kitsune: 1, rows: ['.o.', '...', 'CDD', '...', '...', '...'] },
  { id: 'foxTwice', kitsune: 2, rows: ['.o.', '...', 'DCD', '...', '...', '...', '...', 'DDC', '...', '...', '...'] },
  { id: 'foxGate', kitsune: 2, rows: ['.o.', 'WoW', '.o.', '...', '...', 'CDD', '...', '...', '...'] },
  { id: 'foxRest', kitsune: 0, rest: true, rows: ['.o.', '.o.', '.P.', '.o.'] },
  { id: 'foxRestSide', kitsune: 0, rest: true, rows: ['o..', '.o.', '..o', '..P', '...'] },
  { id: 'foxRestHop', kitsune: 0, rest: true, rows: ['.o.', '...', '.j.', '...', '.P.'] },

  // ---- おばけ ちょうちん だけ (L = 地面の火、W = ぬりかべ、M = 火の玉)。P に 消えた ちょうちんが出る ----
  { id: 'lampRow', chochin: 0, rows: ['.o.', '...', 'LlL', '...', '...', '.P.', '...'] },
  { id: 'lampPair', chochin: 0, rows: ['.o.', '...', 'Ll.', '...', '...', '..P', '...'] },
  { id: 'lampWalls', chochin: 1, rows: ['.o.', 'o..', 'oWW', 'o..', 'P..', '...'] },
  { id: 'lampGate', chochin: 1, rows: ['.o.', 'WoW', '.o.', '.P.', '...'] },
  { id: 'lampFires', chochin: 1, rows: ['.o.', 'MoM', '.o.', '.P.', '...', '...'] },
  { id: 'lampBoth', chochin: 2, rows: ['LlL', '...', '...', '...', '...', 'oWW', 'o..', 'P..', '...'] },
  { id: 'lampRest', chochin: 0, rest: true, rows: ['.o.', '.o.', '.P.', '.o.'] },
  { id: 'lampRestSide', chochin: 0, rest: true, rows: ['o..', '.o.', '..o', '..P', '...'] },
  { id: 'lampRestTurn', chochin: 0, rest: true, rows: ['..o', '.o.', 'o..', 'P..', '...'] },

  // ---- ゆきだるま だいおう だけ (M = ころがる雪玉、L = 雪のかべ、B = つらら) ----
  { id: 'snowRoll', yuki: 0, rows: ['...', '...', 'MmM', '...', '...', '...'] },
  { id: 'snowRollShells', yuki: 0, rows: ['.o.', '.o.', '...', 'MmM', '...', '...', '...', '...', 'BbB', '...', '...'] },
  { id: 'snowThenLow', yuki: 1, rows: ['...', '...', 'MmM', '...', '...', '...', '...', 'LlL', '...', '...'] },
  { id: 'snowTwice', yuki: 1, rows: ['...', '...', 'MmM', '...', '...', '...', '...', '...', 'MmM', '...', '...', '...'] },
  { id: 'snowIcicle', yuki: 2, rows: ['...', '...', 'MmM', '...', '...', '...', '...', 'BbB', '...', '...'] },
  { id: 'snowRest', yuki: 0, rest: true, rows: ['.o.', '.o.', '.P.', '.o.'] },
  { id: 'snowRestSide', yuki: 0, rest: true, rows: ['o..', '.o.', '..o', '..P', '...'] },
  { id: 'snowRestTurn', yuki: 0, rest: true, rows: ['..o', '.o.', 'o..', 'P..', '...'] },

  // ---- パンやの クマ だけ (L = ころがる長いパン、B = 高い所の長いパン、W = 立てたパン) ----
  { id: 'breadRow', pan: 0, rows: ['.o.', '...', 'LlL', '...', '...', '...'] },
  { id: 'breadHigh', pan: 0, rows: ['.o.', '...', 'BbB', '...', '...', '...'] },
  { id: 'breadWalls', pan: 1, rows: ['.o.', 'o..', 'oWW', 'o..', '...', '...'] },
  { id: 'breadGate', pan: 1, rows: ['.o.', '.o.', 'WoW', '.o.', '...', '...'] },
  { id: 'breadUpDown', pan: 2, rows: ['LlL', '...', '...', '...', '...', 'BbB', '...', '...'] },
  { id: 'breadDownUp', pan: 2, rows: ['BbB', '...', '...', '...', '...', 'LlL', '...', '...'] },
  { id: 'breadRest', pan: 0, rest: true, rows: ['.o.', '.o.', '.P.', '.o.'] },
  { id: 'breadRestSide', pan: 0, rest: true, rows: ['o..', '.o.', '..o', '..P', '...'] },
  { id: 'breadRestTurn', pan: 0, rest: true, rows: ['..o', '.o.', 'o..', 'P..', '...'] },

  // ---- かいとう アライグマ だけ (L = ゴミばこ、W = つんだ木ばこ、M = ころがる ふた)。P に 宝が落ちている ----
  { id: 'taxiPair', kaitou: 0, rows: ['.o.', '...', 'Ll.', '...', '...', 'P..', '...'] },
  { id: 'taxiRow', kaitou: 0, rows: ['.o.', '...', 'LlL', '...', '...', '.P.', '...'] },
  { id: 'taxiBoxes', kaitou: 1, rows: ['.o.', 'o..', 'oWW', 'o..', 'P..', '...'] },
  { id: 'taxiGate', kaitou: 1, rows: ['.o.', 'WoW', '.o.', '.P.', '...'] },
  { id: 'taxiLids', kaitou: 1, rows: ['.o.', 'MoM', '.o.', '.P.', '...', '...'] },
  { id: 'taxiZigzag', kaitou: 2, rows: ['o..', 'oWW', 'o..', '.o.', '..o', 'WWo', '..o', '..P', '...'] },
  { id: 'taxiRest', kaitou: 0, rest: true, rows: ['.o.', '.o.', '.P.', '.o.'] },
  { id: 'taxiRestSide', kaitou: 0, rest: true, rows: ['o..', '.o.', '..o', '..P', '...'] },
  { id: 'taxiRestTurn', kaitou: 0, rest: true, rows: ['..o', '.o.', 'o..', 'P..', '...'] },

  // ---- バグの おうさま だけ (B = コンセントのささったケーブル、L = 床のレーザー、W = エラーの窓) ----
  { id: 'plugRow', bagu: 0, rows: ['.o.', '...', 'BbB', '...', '...', '...'] },
  { id: 'plugRowShells', bagu: 0, rows: ['.o.', '.o.', '...', 'BbB', '...', '...', '...', '...', 'LlL', '...', '...'] },
  { id: 'plugLaser', bagu: 1, rows: ['LlL', '...', '...', '...', '...', 'BbB', '...', '...'] },
  { id: 'plugTwice', bagu: 1, rows: ['BbB', '...', '...', '...', 'BbB', '...', '...'] },
  { id: 'plugDoor', bagu: 2, rows: ['.o.', '...', 'WbW', '...', '...', '...'] },
  { id: 'plugMaze', bagu: 2, rows: ['oWW', 'o..', '...', '...', 'BbB', '...', '...', '...'] },
  { id: 'plugRest', bagu: 0, rest: true, rows: ['.o.', '.o.', '.P.', '.o.'] },
  { id: 'plugRestSide', bagu: 0, rest: true, rows: ['o..', '.o.', '..o', '..P', '...'] },
  { id: 'plugRestTurn', bagu: 0, rest: true, rows: ['..o', '.o.', 'o..', 'P..', '...'] },

  // ---- ヤドカリの おうさま だけ。段ごとに勝ち方が変わる: 0 = 高い けいとだま (L = 貝のトゲ)、1 = ハサミを ふむ (C、W = サンゴ)、2 = ころがる貝を とびこえる (M) ----
  { id: 'kingRow', yado: 0, rows: ['.o.', '...', 'LlL', '...', '...', '...'] },
  { id: 'kingPair', yado: 0, rows: ['.o.', '...', 'Ll.', '...', '...', '...'] },
  { id: 'kingClaw', yado: 1, rows: ['.o.', '...', '.c.', '...', '...', '...'] },
  { id: 'kingGuard', yado: 1, rows: ['.o.', '...', 'WcW', '...', '...', '...'] },
  { id: 'kingRoll', yado: 2, rows: ['...', '...', 'MmM', '...', '...', '...'] },
  { id: 'kingRollShells', yado: 2, rows: ['.o.', '.o.', '...', 'MmM', '...', '...', '...'] },
  { id: 'kingHigh', yado: 0, rest: true, rows: ['.o.', '.o.', '.P.', '...', '...', '...'] },
  { id: 'kingHighSide', yado: 0, rest: true, rows: ['.o.', 'o..', 'P..', '...', '...', '...'] },
  { id: 'kingHighWait', yado: 0, rest: true, rows: ['...', '.o.', '.P.', '...', '...', '...'] },

  // ---- ひとやすみ (障害物なし) ----
  { id: 'restLine', tier: 0, easy: 0, rest: true, rows: ['.o.', '.o.', '.o.', '.o.', '.P.', '.o.', '.o.'] },
  { id: 'restWave', tier: 0, easy: 0, rest: true, rows: ['o..', 'o..', '.o.', '.o.', '..o', '..o', '..P', '...'] },
  { id: 'restHop', tier: 0, easy: 0, rest: true, rows: ['.o.', '...', '.j.', '...', '...', '.j.', '...', '.P.'] },
  { id: 'restHigh', tier: 0, easy: 0, rest: true, rows: ['.o.', '.o.', '...', '.H.', '...', '.o.', '.o.'] },
  { id: 'restCritters', tier: 1, easy: 1, rest: true, rigid: true, rows: ['.o.', '...', '.c.', '...', '...', '.c.', '...', '...', '.H.', '...'] },
];

/** ボーナスの部品 (貝がらだけ) */
export const TREATS = [
  { id: 'river', rows: ['o..', 'o..', '.o.', '.o.', '..o', '..o', '.P.', '.o.'] },
  { id: 'wide', rows: ['ooo', 'ooo', '.P.', 'ooo', 'ooo', '...'] },
  { id: 'hops', rows: ['.o.', '...', '.j.', '...', '...', '.j.', '...', '.P.'] },
  { id: 'zigzag', rows: ['o..', '.o.', '..o', '.o.', 'o..', '.o.', '..P', '...'] },
  { id: 'rails', rows: ['o.o', 'o.o', 'o.o', '.P.', 'ooo', '...'] },
  { id: 'bridge', rows: ['ooo', '...', 'jjj', '...', '...', 'oPo', '...'] },
];
