$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

Write-Output '==> Chocolatey'
if (-not (Get-Command choco -ErrorAction SilentlyContinue)) {
  Set-ExecutionPolicy Bypass -Scope Process -Force
  $script = (New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1')
  Invoke-Expression $script
}
$env:Path = [System.Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [System.Environment]::GetEnvironmentVariable('Path','User')
choco -v

Write-Output '==> nodejs-lts git caddy'
choco install nodejs-lts git caddy -y --no-progress
$env:Path = [System.Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [System.Environment]::GetEnvironmentVariable('Path','User')

Write-Output '==> Refresh PATH permanently for services'
$machinePath = [Environment]::GetEnvironmentVariable('Path','Machine')
Write-Output "PATH_LEN=$($machinePath.Length)"

Write-Output '==> Versions'
node -v
npm -v
git --version
caddy version
Write-Output 'CHOCO_NODE_OK'
