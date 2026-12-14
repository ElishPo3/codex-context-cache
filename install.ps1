param(
    [ValidateSet("codex", "antigravity", "claude", "all")]
    [string]$Platform = "codex",

    [ValidateSet("global", "project")]
    [string]$Scope = "global",

    [string]$ProjectPath = (Get-Location).Path
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$PlatformsDir = Join-Path $RepoRoot "platforms"

if (-not (Test-Path $PlatformsDir)) {
    python (Join-Path $RepoRoot "scripts\sync.py")
}

function Install-SkillSet {
    param([string]$Plat, [string]$DestSkillsDir)
    $src = Join-Path $PlatformsDir $Plat
    if (-not (Test-Path $src)) { throw "Missing platform bundle: $src" }
    New-Item -ItemType Directory -Force -Path $DestSkillsDir | Out-Null
    foreach ($skill in @("context-cache", "token-saver")) {
        $skillDest = Join-Path $DestSkillsDir $skill
        if (Test-Path $skillDest) { Remove-Item -Recurse -Force $skillDest }
        Copy-Item -Path (Join-Path $src $skill) -Destination $skillDest -Recurse -Force
    }
    Write-Host "[$Plat] Installed ($Scope) -> $DestSkillsDir"
}

$targets = if ($Platform -eq "all") { @("codex", "antigravity", "claude") } else { @($Platform) }

foreach ($p in $targets) {
    switch ($p) {
        "codex" {
            $dest = if ($Scope -eq "global") { Join-Path $HOME ".agents\skills" } else { Join-Path $ProjectPath ".agents\skills" }
            Install-SkillSet -Plat "codex" -DestSkillsDir $dest
        }
        "antigravity" {
            $dest = if ($Scope -eq "global") { Join-Path $HOME ".gemini\config\skills" } else { Join-Path $ProjectPath ".agents\skills" }
            Install-SkillSet -Plat "antigravity" -DestSkillsDir $dest
        }
        "claude" {
            $dest = if ($Scope -eq "global") { Join-Path $HOME ".claude\skills" } else { Join-Path $ProjectPath ".claude\skills" }
            Install-SkillSet -Plat "claude" -DestSkillsDir $dest
        }
    }
}
