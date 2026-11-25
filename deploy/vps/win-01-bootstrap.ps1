$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

Write-Output '==> Pagefile / memory pressure relief'
$cs = Get-CimInstance Win32_ComputerSystem
if (-not $cs.AutomaticManagedPagefile) {
  $cs | Set-CimInstance -Property @{ AutomaticManagedPagefile = $true }
}

Write-Output '==> Enable OpenSSH Server'
Add-WindowsCapability -Online -Name OpenSSH.Server~~~~0.0.1.0 -ErrorAction SilentlyContinue | Out-Null
Set-Service -Name sshd -StartupType Automatic
Start-Service sshd -ErrorAction SilentlyContinue
New-ItemProperty -Path 'HKLM:\SOFTWARE\OpenSSH' -Name DefaultShell -Value 'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe' -PropertyType String -Force -ErrorAction SilentlyContinue | Out-Null

Write-Output '==> Firewall HTTP/HTTPS/SSH'
New-NetFirewallRule -DisplayName 'HTTP-In' -Direction Inbound -Protocol TCP -LocalPort 80 -Action Allow -ErrorAction SilentlyContinue | Out-Null
New-NetFirewallRule -DisplayName 'HTTPS-In' -Direction Inbound -Protocol TCP -LocalPort 443 -Action Allow -ErrorAction SilentlyContinue | Out-Null
New-NetFirewallRule -DisplayName 'OpenSSH-In' -Direction Inbound -Protocol TCP -LocalPort 22 -Action Allow -ErrorAction SilentlyContinue | Out-Null

Write-Output '==> Install Chocolatey'
if (-not (Get-Command choco -ErrorAction SilentlyContinue)) {
  Set-ExecutionPolicy Bypass -Scope Process -Force
  iex ((New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1'))
}
$env:Path = [System.Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [System.Environment]::GetEnvironmentVariable('Path','User')

Write-Output '==> Install Node.js 20 LTS + Git + Caddy'
choco install nodejs-lts git caddy -y --no-progress
$env:Path = [System.Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [System.Environment]::GetEnvironmentVariable('Path','User')

Write-Output '==> Global PM2'
npm install -g pm2 pm2-windows-startup --no-fund --no-audit
pm2-startup install 2>$null

Write-Output '==> App directories'
New-Item -ItemType Directory -Force -Path 'C:\apps\rubberbazar\api' | Out-Null
New-Item -ItemType Directory -Force -Path 'C:\apps\rubberbazar\www' | Out-Null
New-Item -ItemType Directory -Force -Path 'C:\apps\rubberbazar\logs' | Out-Null
New-Item -ItemType Directory -Force -Path 'C:\apps\rubberbazar\api\uploads' | Out-Null
New-Item -ItemType Directory -Force -Path 'C:\tools' | Out-Null

Write-Output '==> Versions'
node -v
npm -v
git --version
caddy version
pm2 -v
Write-Output 'BOOTSTRAP_OK'
