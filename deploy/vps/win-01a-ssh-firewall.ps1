$ErrorActionPreference = 'Continue'
Write-Output '==> Start OpenSSH (already present)'
Set-Service -Name sshd -StartupType Automatic
Start-Service sshd
Get-Service sshd | Select-Object Name, Status, StartType | Format-List | Out-String

Write-Output '==> Firewall 80/443/22'
foreach ($x in @(
  @{ Name='Rubberbazar-HTTP'; Port=80 },
  @{ Name='Rubberbazar-HTTPS'; Port=443 },
  @{ Name='Rubberbazar-SSH'; Port=22 }
)) {
  if (-not (Get-NetFirewallRule -DisplayName $x.Name -ErrorAction SilentlyContinue)) {
    New-NetFirewallRule -DisplayName $x.Name -Direction Inbound -Protocol TCP -LocalPort $x.Port -Action Allow | Out-Null
    Write-Output "added $($x.Name)"
  } else {
    Write-Output "exists $($x.Name)"
  }
}

Write-Output '==> App dirs'
New-Item -ItemType Directory -Force -Path 'C:\apps\rubberbazar\api','C:\apps\rubberbazar\www','C:\apps\rubberbazar\logs','C:\apps\rubberbazar\api\uploads','C:\tools' | Out-Null
Write-Output 'SSH_FIREWALL_OK'
