import os
import numpy as np
from deepface import DeepFace

FOLDER = "test_photos"
ENROLLED = "face1.jpg"
TESTS = ["bright.jpg", "dim.jpg", "glasses.jpg", "side.jpg", "far.jpg", "other.jpg"]
THRESHOLD = 0.40

def embed(name):
    path = os.path.join(FOLDER, name)
    r = DeepFace.represent(img_path=path, model_name="Facenet",
                           detector_backend="opencv", enforce_detection=True)
    return np.array(r[0]["embedding"], dtype=float)

def cosine(a, b):
    return 1 - float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))

base = embed(ENROLLED)
print("Enrolled:", ENROLLED)
print("%-14s %-9s %s" % ("Photo", "Distance", "Result"))
for t in TESTS:
    if not os.path.exists(os.path.join(FOLDER, t)):
        print("%-14s %-9s %s" % (t, "-", "file missing"))
        continue
    try:
        d = cosine(base, embed(t))
        print("%-14s %-9.3f %s" % (t, d, "MATCH" if d < THRESHOLD else "NO MATCH"))
    except Exception:
        print("%-14s %-9s %s" % (t, "-", "face not detected"))