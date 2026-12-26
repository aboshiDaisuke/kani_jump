import { cpSync, mkdirSync, rmSync } from 'node:fs';
import { execSync } from 'node:child_process';
import { resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');

execSync('npm run build', { cwd: resolve(root, '3d'), stdio: 'inherit' });

const dist = resolve(root, 'dist');
rmSync(dist, { recursive: true, force: true });
mkdirSync(dist, { recursive: true });

cpSync(resolve(root, 'index.html'), resolve(dist, 'index.html'));
cpSync(resolve(root, 'portal-assets'), resolve(dist, 'portal-assets'), { recursive: true });
cpSync(resolve(root, '3d', 'dist'), resolve(dist, '3d'), { recursive: true });

console.log('==> dist/ assembled at:', dist);
