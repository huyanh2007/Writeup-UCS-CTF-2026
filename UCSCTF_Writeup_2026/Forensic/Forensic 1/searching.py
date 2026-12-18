import glob, re
for f in sorted(glob.glob("*.evtx")):
    data = open(f, "rb").read().decode("utf-16le", errors="ignore")
    for line in data.splitlines():
        if any(w in line for w in ["SecretSessionToken", "VUNTQ1RG", "Attacker", "START_PROCESS", "stage2"]):
            print(f, "->", line.strip())