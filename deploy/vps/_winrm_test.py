import winrm

HOST = "171.22.25.220"
USER = "Administrator"
PASS = "Bn3o9j9oi:}QZabg"

endpoints = [
    f"https://{HOST}:5986/wsman",
    f"http://{HOST}:5985/wsman",
]

for url in endpoints:
    print(f"Trying {url} ...")
    try:
        s = winrm.Session(
            url,
            auth=(USER, PASS),
            transport="ntlm",
            server_cert_validation="ignore",
        )
        r = s.run_cmd("hostname")
        print("status", r.status_code)
        print("stdout", r.std_out.decode("utf-8", errors="replace").strip())
        print("stderr", r.std_err.decode("utf-8", errors="replace").strip())
        if r.status_code == 0:
            r2 = s.run_ps(
                "$os=Get-CimInstance Win32_OperatingSystem; "
                "[pscustomobject]@{Computer=$env:COMPUTERNAME; OS=$os.Caption; Version=$os.Version; "
                "Arch=$env:PROCESSOR_ARCHITECTURE; FreeGB=[math]::Round($os.FreePhysicalMemory/1MB,1)} | ConvertTo-Json"
            )
            print(r2.std_out.decode("utf-8", errors="replace"))
            break
    except Exception as e:
        print("FAIL:", type(e).__name__, e)
