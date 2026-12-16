// Local checkout entry point. No npm package or global Node dependency required.
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {requirePlatform} from './platform.mjs';
requirePlatform();
const cwd = fileURLToPath(new URL('.', import.meta.url));
const command = process.platform === 'win32' ? 'powershell.exe' : './juns-flow';
const args = process.platform === 'win32' ? ['-NoProfile','-File','setup.ps1'] : ['setup'];
const result = spawnSync(command, args, {cwd, stdio:'inherit'});
if (result.error) throw result.error;
process.exitCode = result.status ?? 1;
