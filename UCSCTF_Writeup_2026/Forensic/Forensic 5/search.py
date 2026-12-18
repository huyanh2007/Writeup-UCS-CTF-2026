data = open("memory.raw", "rb").read()
for i in range(0, len(data), 4096):
    chunk = data[i:i+4096]
    if set(chunk) - {0, 0xff}:
        print(f"Page {i//4096} (Offset {hex(i)}): {chunk[:64]}")
