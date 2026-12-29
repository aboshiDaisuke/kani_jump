// 世界 id → 景色の並べ方。{ variants: 種類の数, build(b, i, gate) }
import { beach } from './beach.js';
import { town } from './town.js';
import { festival } from './festival.js';
import { snow } from './snow.js';
import { gotanda } from './gotanda.js';

export const LAYOUTS = { gotanda, town, festival, snow, beach };
