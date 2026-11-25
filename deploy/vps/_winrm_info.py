import winrm

s = winrm.Session(
    "https://171.22.25.220:5986/wsman",
    auth=("Administrator", "Bn3o9j9oi:}QZabg"),
    transport="ntlm",
    server_cert_validation="ignore",
)

ps = r"""
$os = Get-CimInstance Win32_OperatingSystem
$cs = Get-CimInstance Win32_ComputerSystem
$disk = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'"
[pscustomobject]@{
  Computer = $env:COMPUTERNAME
  OS = $os.Caption
  TotalRAM_GB = [math]::Round($cs.TotalPhysicalMemory/1GB, 2)
  FreeRAM_GB = [math]::Round(($os.FreePhysicalMemory*1KB)/1GB, 2)
  DiskTotal_GB = [math]::Round($disk.Size/1GB, 1)
  DiskFree_GB = [math]::Round($disk.FreeSpace/1GB, 1)
} | ConvertTo-Json
Write-Output '---TOOLS---'
foreach ($c in @('node','npm','nginx','mysql','mysqld','git','choco','pm2','certbot')) {
  $cmd = Get-Command $c -ErrorAction SilentlyContinue
  if ($cmd) { Write-Output "$c=$($cmd.Source)" } else { Write-Output "$c=MISSING" }
}
Write-Output '---FEATURES---'
Get-WindowsFeature | Where-Object { $_.Installed -and $_.Name -match 'IIS|Web-|SSH|Hyper|Containers|WSL' } | Select-Object -ExpandProperty Name
Write-Output '---FIREWALL---'
Get-NetFirewallRule -Enabled True -Direction Inbound | Where-Object { $_.DisplayName -match 'HTTP|HTTPS|SSH|Remote Desktop|WinRM|Node|MySQL|Nginx' } | Select-Object DisplayName, Direction, Action | Format-Table -AutoSize | Out-String
Write-Output '---SERVICES---'
Get-Service | Where-Object { $_.Name -match 'W3SVC|WAS|nginx|mysql|mariadb|ssh|WinRM' } | Select-Object Name, Status, StartType | Format-Table -AutoSize | Out-String
"""

r = s.run_ps(ps)
print(r.std_out.decode("utf-8", errors="replace"))
err = r.std_err.decode("utf-8", errors="replace")
if err.strip():
    print("STDERR:", err)
print("exit", r.status_code)
