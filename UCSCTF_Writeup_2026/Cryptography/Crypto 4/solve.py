def xor_bytes(a: bytes, b: bytes) -> bytes:
    return bytes([x ^ y for x, y in zip(a, b)])

# Bước 1: Đọc dữ liệu gốc của notice.txt
with open("notice.txt", "rb") as f:
    notice = f.read().strip()

# Bước 2: Đọc dữ liệu hex từ notice.enc và flag.enc
with open("notice.enc", "r") as f:
    c1 = bytes.fromhex(f.read().strip())

with open("flag.enc", "r") as f:
    c2 = bytes.fromhex(f.read().strip())

# Bước 3: Khôi phục keystream
keystream = xor_bytes(notice, c1)

# Bước 4: Giải mã flag
flag = xor_bytes(c2, keystream)

print("Flag:", flag.decode())
