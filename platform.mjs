import {execFileSync} from 'node:child_process';
import {join} from 'node:path';

export function supported(os, build, version, type) {
  if (os === 'darwin') return /^27(?:\.\d+){0,2}$/.test(build);
  return os === 'win32' && version === '26H2' && type === 'Client' && /^26300(?:\.\d+)?$/.test(build);
}

export function supportedNode(version, lts) {
  return Boolean(lts) && /^(22|24|26)\.\d+\.\d+$/.test(version);
}

// Windows on Arm runs the x64 toolchain so FFmpeg and Python wheels use the same ABI.
export function wheelFor(os, arch) {
  return os === 'win32' && arch === 'arm64' ? 'win32-x64' : os + '-' + arch;
}

export function requirePlatform() {
  const os = process.platform;
  const read = (exe, args) => execFileSync(exe,args,{encoding:'utf8',windowsHide:true,timeout:5000}).trim();
  let values = [];
  try {
    if (os === 'darwin') values = [read('/usr/bin/sw_vers',['-productVersion'])];
    if (os === 'win32') {
      const reg = join(process.env.SystemRoot,'System32','reg.exe');
      const key = 'HKLM\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion';
      values = ['CurrentBuildNumber','DisplayVersion','InstallationType'].map(name =>
        read(reg,['query',key,'/v',name,'/reg:64']).split(/\s+REG_SZ\s+/).at(-1).trim());
    }
  } catch {
    throw Error('Cannot determine the operating system version. JUNS did not start.');
  }
  if (!supported(os,...values))
    throw Error('JUNS requires macOS 27 or Windows 11 26H2 (26300). Detected '+os+' '+values.join(' '));
  if (!supportedNode(process.versions.node,process.release.lts))
    throw Error('Use Node.js 26 LTS (22 and 24 LTS also supported). Detected '+process.version);
}
