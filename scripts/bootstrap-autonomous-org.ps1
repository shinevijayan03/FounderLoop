$ErrorActionPreference = "Stop"
Write-Host "Bootstrapping Codex L5 autonomous organization..."

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
  throw "git is required."
}
if (-not (Get-Command py -ErrorAction SilentlyContinue) -and -not (Get-Command python -ErrorAction SilentlyContinue)) {
  throw "Python 3 is required for hooks and quality gates."
}

New-Item -ItemType Directory -Force -Path ".codex/state" | Out-Null

if (Get-Command py -ErrorAction SilentlyContinue) {
  py -3 scripts/validate-autonomous-org.py
} else {
  python scripts/validate-autonomous-org.py
}

Write-Host ""
Write-Host "Next:"
Write-Host "1. Edit .codex/quality-gates.json with your canonical project commands."
Write-Host "2. Start Codex from this repository and trust the project."
Write-Host "3. Open /hooks and trust the repository hooks."
Write-Host "4. Run: python scripts/run-quality-gates.py"
