from PIL import Image
import numpy as np
import os

img = Image.open('chall.png')
arr = np.array(img)
os.makedirs('output', exist_ok=True)

channels = ['R', 'G', 'B']
for c in range(3):
    for bit in range(8):
        plane = ((arr[:, :, c] >> bit) & 1) * 255
        Image.fromarray(plane.astype(np.uint8)).save(f'output/{channels[c]}_bit{bit}.png')

for k in[1,2,4]:
    mask = (1 << k) - 1
    hidden_img = (arr & mask) << (8 - k)
    Image.fromarray(hidden_img.astype(np.uint8)).save(f'output/lsb_{k}bit.png')

for bit in range(4):
    for c in range(3):
        raw_bytes = np.packbits((arr[:, :, c] >> bit) & 1).tobytes()
        for magic, ext in [(b'\x89PNG', 'png'), (b'PK\x03\x04', 'zip'), (b'\xff\xd8\xff', 'jpg'), (b'Rar!', 'rar'), (b'7z\xbc\xaf', '7z')]:
            idx = raw_bytes.find(magic)
            if idx != -1:
                print(f"[!] Tìm thấy file {ext} tại Kênh {channels[c]}, Bit {bit}, vị trí byte {idx}")
                open(f'output/extracted_{channels[c]}_bit{bit}.{ext}', 'wb').write(raw_bytes[idx:])

print("Đã xuất xong! Hãy mở thư mục 'output' và xem các ảnh vừa tạo.")
