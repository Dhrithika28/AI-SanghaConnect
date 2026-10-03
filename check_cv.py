import cv2, os
p = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
print(p)
print("EXISTS:", os.path.exists(p))