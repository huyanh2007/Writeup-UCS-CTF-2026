import base64, re
data = open("Microsoft-Windows-PowerShell%4Operational.evtx", "rb").read().decode("utf-16le", errors="ignore")
for m in re.findall(r"VUNTQ1RG[A-Za-z0-9+/=]+", data):
    print("Base64:", m)
    print("FLAG:", base64.b64decode(m).decode("utf-8", errors="ignore"))