$RepoRoot = Split-Path -Parent $PSScriptRoot
python "$RepoRoot/scripts/breachctl.py" run @args
