"""Get the face matching model from OpenCV the first time the app runs.

The file is 39 MB, so it is not kept in this project.
"""
import hashlib
import os
import urllib.request

URL = ("https://github.com/opencv/opencv_zoo/raw/ba91a3b91d00d76e86540d4013f944bd6b514e39"
       "/models/face_recognition_sface/face_recognition_sface_2021dec.onnx")
SHA256 = "0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79"


def ensure_model(path, url=URL, sha256=SHA256):
    if path.exists():
        return path
    path.parent.mkdir(exist_ok=True)
    with urllib.request.urlopen(url, timeout=60) as reply:
        data = reply.read()
    if hashlib.sha256(data).hexdigest() != sha256:
        raise RuntimeError("The downloaded face model is not the expected file.")
    part = path.with_suffix(".part")
    part.write_bytes(data)
    os.replace(part, path)
    return path
