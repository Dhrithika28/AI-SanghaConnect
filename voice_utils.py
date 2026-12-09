import os
import uuid

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "voice_uploads")
MAX_BYTES = 3 * 1024 * 1024

TYPES = {"audio/webm": "webm", "audio/ogg": "ogg", "audio/mp4": "m4a",
         "audio/mpeg": "mp3", "audio/wav": "wav", "audio/x-wav": "wav"}
MIME = {"webm": "audio/webm", "ogg": "audio/ogg", "m4a": "audio/mp4",
        "mp3": "audio/mpeg", "wav": "audio/wav"}


def voice_path(kind, filename):
    return os.path.join(BASE, kind, filename)


def save_voice(file_storage, kind):
    """Returns (filename, error). Both are None when no file was sent."""
    if not file_storage or not file_storage.filename:
        return None, None
    ctype = (file_storage.mimetype or "").split(";")[0].lower()
    ext = TYPES.get(ctype)
    if not ext:
        return None, "Unsupported audio format."
    data = file_storage.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        return None, "Voice message is too large (maximum 3 MB)."
    if len(data) < 500:
        return None, "Voice message is empty. Please record again."
    folder = os.path.join(BASE, kind)
    os.makedirs(folder, exist_ok=True)
    name = uuid.uuid4().hex + "." + ext
    with open(os.path.join(folder, name), "wb") as f:
        f.write(data)
    return name, None