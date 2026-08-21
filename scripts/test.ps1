$RepoRoot = Split-Path -Parent $PSScriptRoot
python "$RepoRoot/scripts/breachctl.py" test @args
