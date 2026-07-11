from PIL import Image
import os

img_path = r"c:\Users\thush\Desktop\antigravityautocad\LYERCiP\frontend\logo.png"
ico_path = r"c:\Users\thush\Desktop\antigravityautocad\LYERCiP\app_icon.ico"

if os.path.exists(img_path):
    img = Image.open(img_path)
    img.save(ico_path, format='ICO', sizes=[(256, 256), (128, 128), (64, 64), (32, 32), (16, 16)])
    print(f"Icon saved to {ico_path}")
else:
    print(f"Error: {img_path} not found")
