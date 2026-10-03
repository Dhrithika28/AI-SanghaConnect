import os
from deepface import DeepFace

p1 = "test_photos/face1.jpg"
p2 = "test_photos/face2.jpg"

for p in (p1, p2):
    if not os.path.exists(p):
        raise SystemExit("Missing file: " + p)

for det in ("opencv", "mtcnn", "skip"):
    try:
        r = DeepFace.verify(p1, p2, model_name="Facenet",
                            detector_backend=det,
                            enforce_detection=(det != "skip"))
        print("Detector used:", det)
        print("MATCH" if r["verified"] else "NO MATCH",
              "- distance:", round(r["distance"], 3))
        break
    except Exception as e:
        print("Detector", det, "failed:", str(e)[:120])