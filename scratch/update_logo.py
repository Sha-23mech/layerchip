from PIL import Image
import os

new_logo_path = r"C:\Users\thush\Desktop\antigravityautocad\LYERCiP\WhatsApp Image 2026-05-02 at 2.34.49 PM.jpeg"
target_logo_path = r"c:\Users\thush\Desktop\antigravityautocad\LYERCiP\frontend\logo.png"
ico_path = r"c:\Users\thush\Desktop\antigravityautocad\LYERCiP\app_icon.ico"

if os.path.exists(new_logo_path):
    img = Image.open(new_logo_path)
    # Save as PNG for the web UI
    img.save(target_logo_path, "PNG")
    # Save as ICO for the app icon
    img.save(ico_path, format='ICO', sizes=[(256, 256), (128, 128), (64, 64), (32, 32), (16, 16)])
    print(f"Logo and Icon updated from {new_logo_path}")
else:
    print(f"Error: {new_logo_path} not found")
