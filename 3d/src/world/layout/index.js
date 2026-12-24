// 世界 id → 景色の並べ方。{ variants: 種類の数, build(b, i, gate) }
import { beach } from './beach.js';
import { town } from './town.js';
import { festival } from './festival.js';
import { snow } from './snow.js';

export const LAYOUTS = { beach, town, festival, snow };
