$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$os = Get-ItemProperty -LiteralPath 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
if ($os.InstallationType -ne 'Client' -or $os.CurrentBuildNumber -ne '26300' -or $os.DisplayVersion -ne '26H2') {
    throw 'JUNS Flow requires Windows 11 26H2 (26300).'
}
foreach ($tool in @('uv','ffmpeg')) {
    if (-not (Get-Command $tool -CommandType Application -ErrorAction SilentlyContinue)) {
        throw "Missing $tool. Install uv and FFmpeg as described in README.md, then reopen PowerShell."
    }
}
& uv sync --locked --python cpython-3.15-windows-x86_64-none
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed' }
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$main = Join-Path $PSScriptRoot 'juns_flow.py'
& $python -X utf8 $main doctor
if ($LASTEXITCODE -ne 0) { throw 'JUNS Flow doctor failed' }
& $python -X utf8 (Join-Path $PSScriptRoot 'install_local.py')
exit $LASTEXITCODE
