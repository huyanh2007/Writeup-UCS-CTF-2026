import glob, re

for fname in sorted(glob.glob("*.evtx")):
    print(f"\n==================== {fname} ====================")
    data = open(fname, "rb").read()
    # Trích xuất toàn bộ chuỗi UTF-16LE từ 15 ký tự trở lên
    strings = re.findall(b'(?:[\x20-\x7e\r\n\t]\x00){15,}', data)
    for s in strings:
        text = s.decode('utf-16le', errors='ignore').strip()
        # Lọc bỏ các chuỗi GUID mạng lặp lại và chuỗi decoy
        if "NetBT_Tcpip" not in text and "st0p_tr4wl1ng" not in text and "4nt1_41_sl0p" not in text:
            if any(k in text for k in ["UCSCTF", "{", "Invoke", "powershell", "cmd", "exe", "Process", "User", "Admin", "192.", "10.", "172.", "flag", "Flag", "Base64", "FromBase64"]):
                print(text)
                print("-" * 30)
