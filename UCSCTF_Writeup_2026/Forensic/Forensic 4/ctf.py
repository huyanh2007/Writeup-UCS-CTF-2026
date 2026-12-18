from Crypto.Cipher import AES
from Crypto.Util.Padding import unpad

# 1. Đọc file dump bộ nhớ và file mã hóa
with open("cryptor_memory.dmp", "rb") as f:
    mem = f.read()

with open("DarkVault_Ransomware_Artifacts/victim_files/confidential_flag.txt.enc", "rb") as f:
    enc_data = f.read()

# 2. Tách IV (16 bytes từ byte thứ 10) và Ciphertext (từ byte thứ 26)
iv = enc_data[10:26]
ciphertext = enc_data[26:]

print(f"[*] Đang quét {len(mem)} bytes trong memory dump để tìm Master Key...")

# 3. Thử từng khối 32 bytes liên tiếp làm khóa AES-256
for offset in range(len(mem) - 32):
    candidate_key = mem[offset : offset + 32]
    try:
        cipher = AES.new(candidate_key, AES.MODE_CBC, iv)
        decrypted = cipher.decrypt(ciphertext)
        
        # Kiểm tra padding PKCS#7 hợp lệ
        plaintext = unpad(decrypted, 16)
        
        # Kiểm tra xem nội dung giải mã có phải văn bản đọc được không
        text = plaintext.decode("utf-8")
        if all(32 <= ord(c) < 127 or c in "\r\n\t" for c in text):
            print("\n[+] TÌM THẤY MASTER KEY THÀNH CÔNG!")
            print(f"[+] Offset trong dump: {hex(offset)}")
            print(f"[+] Master Key (Hex):  {candidate_key.hex()}")
            print(f"[+] Nội dung giải mã:\n{text}")
            break
    except Exception:
        continue
