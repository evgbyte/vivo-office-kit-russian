param([string]$Destination = (Join-Path $PSScriptRoot 'dist'))
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    $version = python -c "from localization import VERSION; print(VERSION)"
    if ($LASTEXITCODE -ne 0) { throw 'Не удалось прочитать версию.' }
    $Destination = [System.IO.Path]::GetFullPath($Destination)
    $supplement = Join-Path $PSScriptRoot 'ru-supplement.json'
    python -m PyInstaller --noconfirm --clean --onedir --windowed --noupx --name 'Vivo Russian Kit' --add-data "${supplement}:." --distpath $Destination --workpath (Join-Path $Destination 'build') --specpath $Destination gui.py
    if ($LASTEXITCODE -ne 0) { throw 'Сборка установщика завершилась ошибкой.' }
    $stage = Join-Path $Destination 'Vivo Russian Kit'
    Copy-Item -LiteralPath 'README.md','README.en.md','LICENSE','LICENSE-BENHUR2A.txt','CHANGELOG.md','VALIDATION.md','LOCALIZATION-AUDIT.md','GLOSSARY.md','ARCHITECTURE.md','UI-DEFECTS.md','KNOWN-ISSUES.md','BUILD.md','COMPATIBILITY.md','INSTALLER-VALIDATION.md','TROUBLESHOOTING.md','VERSION-ADAPTERS.md','VIVOSCREEN-RESEARCH.md' -Destination $stage
    Copy-Item -LiteralPath 'licenses' -Destination $stage -Recurse
    $zip = Join-Path $Destination "Vivo-Russian-Kit-$version-Windows-x64.zip"
    python -X utf8 pack_windows.py $stage $zip
    if ($LASTEXITCODE -ne 0) { throw 'Ошибка проверки ZIP.' }
    $sha = (Get-FileHash -LiteralPath $zip).Hash.ToLowerInvariant()
    "$sha  $([IO.Path]::GetFileName($zip))" | Set-Content -Encoding ascii "$zip.sha256"
    Get-Item -LiteralPath $zip,"$zip.sha256"
} finally {
    Pop-Location
}
