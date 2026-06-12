$ErrorActionPreference = 'Stop'

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location -Path $ProjectRoot

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
  throw 'python was not found in PATH. Install Python 3 and ensure it is on PATH.'
}

if (-not (Test-Path -Path (Join-Path $ProjectRoot 'requirements.txt'))) {
  throw 'requirements.txt not found in project root.'
}

$VenvDir = Join-Path $ProjectRoot 'venv'

if (-not (Test-Path -Path $VenvDir)) {
  python -m venv $VenvDir
}

$ActivateScript = Join-Path $VenvDir 'Scripts\Activate.ps1'
if (-not (Test-Path -Path $ActivateScript)) {
  throw "Virtualenv activate script not found at: $ActivateScript"
}

. $ActivateScript

$VenvPython = Join-Path $VenvDir 'Scripts\python.exe'
if (-not (Test-Path -Path $VenvPython)) {
  throw "Virtualenv python not found at: $VenvPython"
}

python -m pip install --upgrade pip
python -m pip install -r requirements.txt

if (-not (Get-Command pm2 -ErrorAction SilentlyContinue)) {
  throw 'pm2 was not found in PATH. Install Node.js then run: npm i -g pm2'
}

${_prevErrorActionPreference} = $ErrorActionPreference
$ErrorActionPreference = 'SilentlyContinue'
pm2 stop Shree-Bhagwati-BE 2>$null | Out-Null
pm2 delete Shree-Bhagwati-BE 2>$null | Out-Null
$ErrorActionPreference = ${_prevErrorActionPreference}

pm2 start ecosystem.config.cjs
pm2 save
pm2 status
