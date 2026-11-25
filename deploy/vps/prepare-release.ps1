# Packages backend+frontend release zip for Windows deploy (run on local machine)
$ErrorActionPreference = 'Stop'
$Root = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
if (-not (Test-Path "$Root\backend\package.json")) {
  $Root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
}
$Out = Join-Path $Root 'deploy\release'
New-Item -ItemType Directory -Force -Path $Out | Out-Null

Write-Host "Root=$Root"

# Backend: dist + prisma + package files (install prod deps on server)
$apiStage = Join-Path $Out 'api-stage'
Remove-Item -Recurse -Force $apiStage -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force -Path $apiStage | Out-Null
Copy-Item "$Root\backend\dist" "$apiStage\dist" -Recurse
Copy-Item "$Root\backend\prisma" "$apiStage\prisma" -Recurse
Copy-Item "$Root\backend\package.json" "$apiStage\"
Copy-Item "$Root\backend\package-lock.json" "$apiStage\"
if (Test-Path "$Root\ecosystem.config.cjs") {
  Copy-Item "$Root\ecosystem.config.cjs" "$apiStage\"
}

# Frontend static
$wwwStage = Join-Path $Out 'www-stage'
Remove-Item -Recurse -Force $wwwStage -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force -Path $wwwStage | Out-Null
Copy-Item "$Root\frontend\.output\public\*" $wwwStage -Recurse -Force

# Zip
$apiZip = Join-Path $Out 'api.zip'
$wwwZip = Join-Path $Out 'www.zip'
if (Test-Path $apiZip) { Remove-Item $apiZip -Force }
if (Test-Path $wwwZip) { Remove-Item $wwwZip -Force }
Compress-Archive -Path "$apiStage\*" -DestinationPath $apiZip -CompressionLevel Optimal
Compress-Archive -Path "$wwwStage\*" -DestinationPath $wwwZip -CompressionLevel Optimal

Get-ChildItem $Out\*.zip | Select-Object Name, Length, LastWriteTime
Write-Host 'RELEASE_OK'
