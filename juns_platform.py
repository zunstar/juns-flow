"""Offline OS release checks for source, MCP and Chrome host entry points."""
import subprocess
import sys
import re


def supported(os, build, version=None, kind=None):
    if os == 'darwin':
        return bool(re.fullmatch(r'27(?:\.\d+){0,2}', build))
    return (os == 'win32' and version == '26H2' and kind == 'Client'
            and bool(re.fullmatch(r'26300(?:\.\d+)?', build)))


def require_platform():
    values = ()
    try:
        if sys.platform == 'darwin':
            values = (subprocess.check_output(['/usr/bin/sw_vers', '-productVersion'],
                       text=True, timeout=5).strip(),)
        elif sys.platform == 'win32':
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                    r'SOFTWARE\Microsoft\Windows NT\CurrentVersion', 0,
                    winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
                values = tuple(winreg.QueryValueEx(key, name)[0] for name in
                               ('CurrentBuildNumber', 'DisplayVersion', 'InstallationType'))
    except (OSError, subprocess.SubprocessError) as exc:
        raise SystemExit('Cannot determine OS version. JUNS did not start.') from exc
    if not values or not supported(sys.platform, *values):
        raise SystemExit(f'JUNS requires macOS 27 or Windows 11 26H2 (26300). Detected {sys.platform} {values}')
    if not (3, 11) <= sys.version_info[:2] <= (3, 15) or sys.version_info.releaselevel != 'final':
        raise SystemExit('Use a stable Python 3.11 through 3.15. New installations use 3.15.')


if __name__ == '__main__':
    require_platform()
