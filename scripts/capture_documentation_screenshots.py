import os
import sys
import json
import time
import subprocess
from PIL import Image

def generate_screenshots():
    edge_bin = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
    os.makedirs("docs/screenshots", exist_ok=True)

    print("1. Capturing Claim Investigation screenshot via Edge Headless...")
    cmd1 = [
        edge_bin,
        "--headless",
        "--disable-gpu",
        "--hide-scrollbars",
        "--window-size=1400,2380",
        "--screenshot=C:/Users/ASUS/FraudFusion AI/docs/screenshots/claim_investigation.png",
        "http://127.0.0.1:5000/?demo=investigation_instant"
    ]
    subprocess.run(cmd1, capture_output=True, text=True)
    if os.path.exists("docs/screenshots/claim_investigation.png"):
        size1 = os.path.getsize("docs/screenshots/claim_investigation.png")
        print(f"   ✓ Generated docs/screenshots/claim_investigation.png ({size1:,} bytes)")
        try:
            im1 = Image.open("docs/screenshots/claim_investigation.png")
            crop1 = im1.crop((0, 70, 1400, 2300))
            crop1.save("docs/screenshots/claim_investigation_dossier.png", quality=95)
            print("   ✓ Saved focused docs/screenshots/claim_investigation_dossier.png")
        except Exception as e:
            print("   [!] Crop error:", e)

    print("2. Capturing ML Models (Predict) screenshot via Edge Headless...")
    cmd2 = [
        edge_bin,
        "--headless",
        "--disable-gpu",
        "--hide-scrollbars",
        "--window-size=1400,2250",
        "--screenshot=C:/Users/ASUS/FraudFusion AI/docs/screenshots/ml_models_predict.png",
        "http://127.0.0.1:5000/?demo=predict_instant"
    ]
    subprocess.run(cmd2, capture_output=True, text=True)
    if os.path.exists("docs/screenshots/ml_models_predict.png"):
        size2 = os.path.getsize("docs/screenshots/ml_models_predict.png")
        print(f"   ✓ Generated docs/screenshots/ml_models_predict.png ({size2:,} bytes)")
        try:
            im2 = Image.open("docs/screenshots/ml_models_predict.png")
            crop2 = im2.crop((0, 1200, 1400, 2220))
            crop2.save("docs/screenshots/ml_models_predict_verdict.png", quality=95)
            print("   ✓ Saved focused docs/screenshots/ml_models_predict_verdict.png")
        except Exception as e:
            print("   [!] Crop error:", e)

    print("3. Capturing Isolation Forest Deep-Dive screenshot via Edge Headless...")
    cmd3 = [
        edge_bin,
        "--headless",
        "--disable-gpu",
        "--hide-scrollbars",
        "--window-size=1400,1200",
        "--screenshot=C:/Users/ASUS/FraudFusion AI/docs/screenshots/isolation_forest_deep_dive.png",
        "http://127.0.0.1:5000/?demo=iso"
    ]
    subprocess.run(cmd3, capture_output=True, text=True)
    if os.path.exists("docs/screenshots/isolation_forest_deep_dive.png"):
        size3 = os.path.getsize("docs/screenshots/isolation_forest_deep_dive.png")
        print(f"   ✓ Generated docs/screenshots/isolation_forest_deep_dive.png ({size3:,} bytes)")

if __name__ == "__main__":
    generate_screenshots()
