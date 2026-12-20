#requires -Version 7.0
[CmdletBinding()]
param(
    [string]$OutputRoot,
    [switch]$IncludeLocalPalestine
)

$ErrorActionPreference = "Stop"

$repoRoot = $PSScriptRoot
Push-Location $repoRoot
try {
    if ($IncludeLocalPalestine -and ($env:CI -or $env:GITHUB_ACTIONS)) {
        throw "Private Palestine font bundles are never permitted in CI."
    }
    $privateFont = Join-Path $repoRoot "assets\fonts\Palestine-Regular.otf"
    if ($IncludeLocalPalestine -and -not (Test-Path -LiteralPath $privateFont -PathType Leaf)) {
        throw "Private build requires author-supplied assets/fonts/Palestine-Regular.otf."
    }

    $distRoot = Join-Path $repoRoot "dist"
    $workRoot = Join-Path $repoRoot "build"
    if ($OutputRoot) {
        $outputPath = [IO.Path]::GetFullPath($OutputRoot, $repoRoot).TrimEnd('\', '/')
        # A fresh root prevents PyInstaller --clean/--noconfirm from touching prior builds.
        if (Test-Path -LiteralPath $outputPath) {
            throw "OutputRoot must be a NEW dedicated folder: $outputPath"
        }
        $protectedPaths = @($repoRoot, $distRoot, (Join-Path $workRoot "badQuester"))
        foreach ($name in @("src", "assets", "installer", "tests", "scripts", ".github", ".git", ".venv")) {
            $protectedPaths += Join-Path $repoRoot $name
        }
        foreach ($protected in $protectedPaths) {
            $same = $outputPath.Equals($protected, [StringComparison]::OrdinalIgnoreCase)
            $ancestor = $protected.StartsWith($outputPath + '\', [StringComparison]::OrdinalIgnoreCase)
            $descendant = $outputPath.StartsWith($protected + '\', [StringComparison]::OrdinalIgnoreCase)
            # A new child of the repository is fine, but not of protected contents.
            if ($same -or $ancestor -or ($protected -ne $repoRoot -and $descendant)) {
                throw "OutputRoot collides with a protected path: $protected"
            }
        }
        $ancestorPath = Split-Path -Parent $outputPath
        while ($ancestorPath) {
            if (Test-Path -LiteralPath $ancestorPath) {
                if ((Get-Item -LiteralPath $ancestorPath -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) {
                    throw "OutputRoot cannot traverse a junction or symbolic link: $ancestorPath"
                }
            }
            $ancestorPath = Split-Path -Parent $ancestorPath
        }
        $distRoot = Join-Path $outputPath "dist"
        $workRoot = Join-Path $outputPath "work"
    }
    $bundleDir = Join-Path $distRoot "badQuester"
    $installerDir = Join-Path $distRoot "installer"
    foreach ($target in @($bundleDir, (Join-Path $workRoot "badQuester"), $installerDir)) {
        if (Test-Path -LiteralPath $target) {
            throw "Refusing to overwrite existing output: $target. Use -OutputRoot with a NEW folder."
        }
    }

    $python = Join-Path $repoRoot ".venv\Scripts\python.exe"
    if (-not (Test-Path $python)) {
        $pythonCommand = Get-Command "python.exe" -ErrorAction Stop
        $python = $pythonCommand.Source
    }

    $appVersion = (& $python -c "from src.ui_shared.app_identity import APP_VERSION; print(APP_VERSION)").Trim()
    if ($LASTEXITCODE -ne 0 -or -not $appVersion) {
        throw "Failed to resolve APP_VERSION from src.ui_shared.app_identity."
    }
    Write-Host "Building المتخاذل v$appVersion..." -ForegroundColor Cyan

    # 1. Generate and verify Neo-Brutalist 24-bpp BMP installer banners across 100%-250% DPI
    $prevQpa = $env:QT_QPA_PLATFORM
    $env:QT_QPA_PLATFORM = "offscreen"
    try {
        # Fresh CI checkouts need BMPs; preserve and verify existing artwork locally.
        if (-not (Test-Path -LiteralPath (Join-Path $repoRoot "installer\generated"))) {
            & $python "scripts\generate_installer_assets.py"
            if ($LASTEXITCODE -ne 0) {
                throw "Installer asset generation failed with exit code $LASTEXITCODE."
            }
        }
        & $python "scripts\generate_installer_assets.py" --check --check-icons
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
    $previousPrivateFont = $env:BADQUESTER_INCLUDE_LOCAL_PALESTINE
    try {
        $env:BADQUESTER_INCLUDE_LOCAL_PALESTINE = if ($IncludeLocalPalestine) { "1" } else { "0" }
        & $python -m PyInstaller --noconfirm --clean --distpath $distRoot --workpath $workRoot "badQuester.spec"
        if ($LASTEXITCODE -ne 0) {
            throw "PyInstaller failed with exit code $LASTEXITCODE."
        }
    } finally {
        $env:BADQUESTER_INCLUDE_LOCAL_PALESTINE = $previousPrivateFont
    }

    $exePath = Join-Path $bundleDir "badQuester.exe"
    if (-not (Test-Path $exePath)) {
        throw "Expected frozen executable not found: $exePath"
    }

    # 3. Reject excluded Qt/Tk runtimes and personal save data in the bundle.
    $forbiddenPatterns = @(
        "Qt6Qml*",
        "Qt6Quick*",
        "Qt6Pdf*",
        "Qt6Multimedia*",
        "Qt6WebEngine*",
        "QtWebEngine*",
        "opengl32sw.dll",
        "tkinter*",
        "_tkinter*",
        "_tcl*",
        "_tk*",
        "tcl*",
        "tk",
        "tk[0-9]*",
        "data.json",
        "data.json.*"
    )
    $leaked = @()
    foreach ($pattern in $forbiddenPatterns) {
        $hits = Get-ChildItem -Path $bundleDir -Recurse -Force -ErrorAction SilentlyContinue |
            Where-Object { $_.Name -like $pattern }
        if ($hits) {
            $leaked += $hits
        }
    }
    if ($leaked.Count -gt 0) {
        $names = ($leaked | ForEach-Object { $_.FullName }) -join "`n  "
        throw "Forbidden runtime or save data leaked into dist\badQuester:`n  $names"
    }

    $bundleFiles = @(Get-ChildItem -LiteralPath $bundleDir -Recurse -File -Force)
    $translationPath = Join-Path $bundleDir "_internal\PySide6\translations\qtbase_ar.qm"
    $translations = @($bundleFiles | Where-Object { $_.Extension -eq ".qm" })
    if ($translations.Count -ne 1 -or $translations[0].FullName -ne $translationPath) {
        throw "Bundle must contain ONLY _internal/PySide6/translations/qtbase_ar.qm."
    }
    $fonts = @($bundleFiles | Where-Object { $_.Extension -in @(".ttf", ".otf", ".ttc", ".woff", ".woff2") })
    $fontNames = @("SpaceGrotesk[wght].ttf", "PlusJakartaSans[wght].ttf", "JetBrainsMono[wght].ttf")
    if ($IncludeLocalPalestine) {
        $fontNames += "Palestine-Regular.otf"
    }
    if ($fonts.Count -ne $fontNames.Count) {
        throw "Unexpected font binaries in the bundle."
    }
    foreach ($name in $fontNames) {
        $expectedFont = Join-Path $bundleDir "_internal\assets\fonts\$name"
        $sourceFont = Join-Path $repoRoot "assets\fonts\$name"
        if ((Get-FileHash -LiteralPath $expectedFont).Hash -ne (Get-FileHash -LiteralPath $sourceFont).Hash) {
            throw "Bundled font differs from source: $name"
        }
    }

    $bundleBytes = (Get-ChildItem -Path $bundleDir -Recurse -File | Measure-Object Length -Sum).Sum
    $bundleMB = [Math]::Round($bundleBytes / 1MB, 2)
    Write-Host "Bundle size (dist\badQuester): $bundleMB MB (no excluded runtimes or save data)" -ForegroundColor Green

    # 4. Frozen smoke test (exercises PySide6 UI across all eight screens)
    $smokeFile = Join-Path $env:TEMP ("bq-smoke-" + [Guid]::NewGuid().ToString("N") + ".json")
    $prevQpa2 = $env:QT_QPA_PLATFORM
    $env:QT_QPA_PLATFORM = "offscreen"
    try {
        $smokeProc = Start-Process `
            -FilePath $exePath `
            -ArgumentList @("--smoke", "--data-file", "`"$smokeFile`"") `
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
    $innoCandidates = @(
        "$env:LOCALAPPDATA\Programs\Inno Setup 7\ISCC.exe",
        "${env:ProgramFiles(x86)}\Inno Setup 7\ISCC.exe",
        "$env:ProgramFiles\Inno Setup 7\ISCC.exe",
        "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
        "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
        "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
    )
    $iscc = Get-Command "ISCC.exe" -ErrorAction SilentlyContinue
    if ($null -ne $iscc -and (Test-Path -LiteralPath (Join-Path (Split-Path -Parent $iscc.Source) "Languages\Arabic.isl") -PathType Leaf)) {
        $isccPath = $iscc.Source
    } else {
        $isccPath = $innoCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
        if (-not $isccPath -and $null -ne $iscc) {
            $isccPath = $iscc.Source
        }
    }
    if (-not $isccPath) {
        throw "The executable bundle is in dist\badQuester\. Install Inno Setup 6 or 7 and rerun this script to create the setup installer."
    }

    $arabicMessages = Join-Path (Split-Path -Parent $isccPath) "Languages\Arabic.isl"
    if (-not (Test-Path -LiteralPath $arabicMessages -PathType Leaf)) {
        throw "Inno Setup Arabic.isl is required before compilation: $arabicMessages"
    }
    $isccArgs = @("/DAppVersion=$appVersion", "/DBundleDir=$bundleDir", "/O$installerDir")
    if ($IncludeLocalPalestine) {
        $isccArgs += "/DIncludeLocalPalestine=1"
    }
    & $isccPath @isccArgs "installer\badQuester.iss"
    if ($LASTEXITCODE -ne 0) {
        throw "Inno Setup failed with exit code $LASTEXITCODE."
    }
} finally {
    Pop-Location
}
