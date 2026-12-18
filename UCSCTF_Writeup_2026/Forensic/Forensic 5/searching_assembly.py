data = open("memory.raw", "rb").read()
enc = data[0x200030 : 0x200030 + 0x2d]
print(bytes([b ^ 0x77 for b in enc]).decode())
