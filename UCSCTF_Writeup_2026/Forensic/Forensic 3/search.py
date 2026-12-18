from PIL import Image 
import numpy as np 

#Mở tệp chall.png (ảnh đề bài)
img = Image.open("chall.png")
print("Mode:" ,img.mode, "Size:", img.size)

arr = np.array(img)
channels = arr.shape[2] if len(arr.shape) == 3 else 1

# Kiểm tra LSB từng kênh màu riêng biệt (R , G , B , A)
for c in range(channels):
    for bit in range(8):
        bits = (arr[:,:,c] >> bit) & 1
        #Thử ghép bit theo hàng ngang (Row-major) và cột (Column-major)
        for order_name, flat in [("Row", bits.flatten()), ("Col", bits.T.flatten())]:
            data =  np.packbits(flat).tobytes()
            #Tìm chuỗi ký tự đọc được hoặc header tệp tin (PNG, ZIP, PK...)
            for sig in [b'{',b'flag',b'FLAG',b'CTF',b'PNG',b'PK\x03\x04']:
                idx = data.find(sig)
                if idx != -1 :
                    print(f"[Channel {c} | Bit {bit} | {order_name}] Found {sig}: {data[max(0, idx-20):idx+60]}")

#Kiểm tra LSB xen kẽ các kênh màu (RGB / RGBA)
flat_rgb = arr.flatten()
bits_rgb = flat_rgb & 1
data_rgb = np.packbits(bits_rgb).tobytes()
print("Interleaved RGB LSB sample:" , data_rgb[:100])