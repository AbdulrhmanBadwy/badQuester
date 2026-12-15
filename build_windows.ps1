$ErrorActionPreference = "Stop"

$repoRoot = $PSScriptRoot
Push-Location $repoRoot
try {
    $python = Join-Path $repoRoot ".venv\Scripts\python.exe"
    if (-not (Test-Path $python)) {
        $pythonCommand = Get-Command "python.exe" -ErrorAction Stop
        $python = $pythonCommand.Source
    }

    $appVersion = (& $python -c "from src.ui_shared.app_identity import APP_VERSION; print(APP_VERSION)").Trim()
    if ($LASTEXITCODE -ne 0 -or -not $appVersion) {
        throw "Failed to resolve APP_VERSION from src.ui_shared.app_identity."
    }
    Write-Host "Building badQuester v$appVersion..." -ForegroundColor Cyan

    # 1. Generate and verify Neo-Brutalist 24-bpp BMP installer banners across 100%-250% DPI
    $prevQpa = $env:QT_QPA_PLATFORM
    $env:QT_QPA_PLATFORM = "offscreen"
    try {
        & $python "scripts\generate_installer_assets.py"
        if ($LASTEXITCODE -ne 0) {
            throw "Installer asset generation failed with exit code $LASTEXITCODE."
        }
        & $python "scripts\generate_installer_assets.py" --check
        if ($LASTEXITCODE -ne 0) {
            throw "Installer asset verification failed with exit code $LASTEXITCODE."
        }
    } finally {
        if ($null -eq $prevQpa) {
            Remove-Item Env:QT_QPA_PLATFORM -ErrorAction SilentlyContinue
        } else {
            $env:QT_QPA_PLATFORM = $prevQpa
        }
    }

    # 2. Build trimmed --onedir PySide6 bundle via badQuester.spec
    & $python -m PyInstaller --noconfirm --clean "badQuester.spec"
    if ($LASTEXITCODE -ne 0) {
        throw "PyInstaller failed with exit code $LASTEXITCODE."
    }

    $bundleDir = Join-Path $repoRoot "dist\badQuester"
    $exePath = Join-Path $bundleDir "badQuester.exe"
    if (-not (Test-Path $exePath)) {
        throw "Expected frozen executable not found: $exePath"
    }

    # 3. Verify zero forbidden Qt runtime DLLs leaked into dist\badQuester\
    $forbiddenPatterns = @(
        "Qt6Qml*",
        "Qt6Quick*",
        "Qt6Pdf*",
        "Qt6Multimedia*",
        "Qt6WebEngine*",
        "QtWebEngine*",
        "opengl32sw.dll"
    )
    $leaked = @()
    foreach ($pattern in $forbiddenPatterns) {
        $hits = Get-ChildItem -Path $bundleDir -Recurse -File -Filter $pattern -ErrorAction SilentlyContinue
        if ($hits) {
            $leaked += $hits
        }
    }
    if ($leaked.Count -gt 0) {
        $names = ($leaked | ForEach-Object { $_.FullName }) -join "`n  "
        throw "Forbidden Qt binaries leaked into dist\badQuester:`n  $names"
    }

    $bundleBytes = (Get-ChildItem -Path $bundleDir -Recurse -File | Measure-Object Length -Sum).Sum
    $bundleMB = [Math]::Round($bundleBytes / 1MB, 2)
    Write-Host "Bundle size (dist\badQuester): $bundleMB MB (zero excluded Qt DLLs)" -ForegroundColor Green

    # 4. Frozen smoke test (explicitly exercises PySide6 UI across all 7 screens)
    $smokeFile = Join-Path $env:TEMP ("bq-smoke-" + [Guid]::NewGuid().ToString("N") + ".json")
    $prevQpa2 = $env:QT_QPA_PLATFORM
    $env:QT_QPA_PLATFORM = "offscreen"
    try {
        $smokeProc = Start-Process `
            -FilePath $exePath `
            -ArgumentList @("--ui", "qt", "--smoke", "--data-file", $smokeFile) `
            -Wait `
            -PassThru
        if ($smokeProc.ExitCode -ne 0) {
            throw "Frozen Qt smoke test failed with exit code $($smokeProc.ExitCode)."
        }
        Write-Host "Frozen Qt smoke test passed (exit 0)." -ForegroundColor Green
    } finally {
        if ($null -eq $prevQpa2) {
            Remove-Item Env:QT_QPA_PLATFORM -ErrorAction SilentlyContinue
        } else {
            $env:QT_QPA_PLATFORM = $prevQpa2
        }
        Remove-Item -Path $smokeFile -Force -ErrorAction SilentlyContinue
    }

    # 5. Compile themed Windows installer with Inno Setup 6 or 7
    $iscc = Get-Command "ISCC.exe" -ErrorAction SilentlyContinue
    if ($null -eq $iscc) {
        $innoCandidates = @(
            "$env:LOCALAPPDATA\Programs\Inno Setup 7\ISCC.exe",
            "${env:ProgramFiles(x86)}\Inno Setup 7\ISCC.exe",
            "$env:ProgramFiles\Inno Setup 7\ISCC.exe",
            "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
            "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
            "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
        )
        $isccPath = $innoCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
    } else {
        $isccPath = $iscc.Source
    }
    if (-not $isccPath) {
        throw "The executable bundle is in dist\badQuester\. Install Inno Setup 6 or 7 and rerun this script to create the setup installer."
    }

    & $isccPath "/DAppVersion=$appVersion" "installer\badQuester.iss"
    if ($LASTEXITCODE -ne 0) {
        throw "Inno Setup failed with exit code $LASTEXITCODE."
    }
} finally {
    Pop-Location
}
