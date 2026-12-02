$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$pythonPath = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $pythonPath)) {
    Write-Host 'First follow the environment setup in README.md.'
    exit 1
}
& $pythonPath -m streamlit run app.py --browser.gatherUsageStats false
