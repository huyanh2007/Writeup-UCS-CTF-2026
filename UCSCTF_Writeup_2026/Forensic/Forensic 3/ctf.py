from PIL import Image
import numpy as np

img = Image.open('chall.png')
arr = np.array(img)

# Lấy bit 0 của cả 3 kênh R, G, B và gộp (OR) lại thành 1 ảnh trắng đen duy nhất
r0 = arr[:, :, 0] & 1
g0 = arr[:, :, 1] & 1
b0 = arr[:, :, 2] & 1

qr = ((r0 | g0 | b0) * 255).astype(np.uint8)
Image.fromarray(qr).save('qr_final.png')
print("Đã lưu mã QR hoàn chỉnh tại: qr_final.png")

# Thử giải mã trực tiếp bằng OpenCV (nếu máy bạn có cài opencv-python)
try:
    import cv2
    detector = cv2.QRCodeDetector()
    data, _, _ = detector.detectAndDecode(qr)
    if data:
        print("FLAG:", data)
    else:
        # Đảo ngược màu đen/trắng trong trường hợp nền đen chữ trắng làm trình quét khó đọc
        data_inv, _, _ = detector.detectAndDecode(255 - qr)
        print("FLAG (đảo màu):", data_inv)
except ImportError:
    print("Bạn hãy mở file 'qr_final.png' và dùng điện thoại quét trực tiếp nhé!")
