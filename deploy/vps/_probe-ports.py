import socket

HOST = "171.22.25.220"
PORTS = [22, 80, 443, 3389, 5985, 5986, 2222, 21, 8080, 8443, 2200]

for p in PORTS:
    s = socket.socket()
    s.settimeout(4)
    try:
        r = s.connect_ex((HOST, p))
        print(f"{p}: {'OPEN' if r == 0 else f'closed/filtered ({r})'}")
    except Exception as e:
        print(f"{p}: err {e}")
    finally:
        s.close()
