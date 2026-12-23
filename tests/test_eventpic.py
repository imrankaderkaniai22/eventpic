import io

import cv2
import numpy as np
import pytest
from PIL import Image

from eventpic.download import ensure_model
from eventpic.faces import FaceFinder, is_match
from eventpic.images import BadPhoto, guest_link, open_photo, qr_png, to_cv, to_jpeg
from eventpic.store import KEEP_SECONDS, MAX_EVENTS, MAX_PHOTOS, EventStore, Photo, TooManyEvents

ASHA = np.array([1.0, 0.0, 0.0])
RAVI = np.array([0.0, 1.0, 0.0])
NOBODY = np.array([0.0, 0.0, 1.0])


def photo_bytes(size=(40, 20), exif=None, kind="JPEG"):
    out = io.BytesIO()
    Image.new("RGB", size, "teal").save(out, kind, **({"exif": exif} if exif else {}))
    return out.getvalue()


def test_guest_gets_only_their_own_photos():
    event = EventStore().add("Fest", [Photo(b"asha", [ASHA]), Photo(b"ravi", [RAVI]),
                                      Photo(b"both", [ASHA, RAVI]), Photo(b"stage", [])])
    assert [p.jpeg for p in event.photos_of(ASHA)] == [b"asha", b"both"]
    assert [p.jpeg for p in event.photos_of(RAVI)] == [b"ravi", b"both"]
    assert event.photos_of(NOBODY) == []


def test_match_threshold():
    assert is_match(ASHA, [np.array([0.40, 0.9, 0.0])])
    assert not is_match(ASHA, [np.array([0.30, 0.9, 0.0])])


def test_events_expire():
    now = [1000.0]
    store = EventStore(clock=lambda: now[0])
    code = store.add("Fest", [Photo(b"x", [])]).code
    now[0] += KEEP_SECONDS - 1
    assert store.get(code)
    now[0] += 2
    assert store.get(code) is None


def test_event_can_be_deleted_and_codes_are_not_guessable():
    store = EventStore()
    a, b = store.add("A", [Photo(b"x", [])]), store.add("B", [Photo(b"x", [])])
    assert a.code != b.code and len(a.code) >= 20
    store.delete(a.code)
    assert store.get(a.code) is None and store.get(b.code) is b
    assert store.get("wrong") is None


def test_limits():
    store = EventStore()
    with pytest.raises(ValueError):
        store.add("none", [])
    with pytest.raises(ValueError):
        store.add("many", [Photo(b"x", [])] * (MAX_PHOTOS + 1))
    for _ in range(MAX_EVENTS):
        store.add("ok", [Photo(b"x", [])])
    with pytest.raises(TooManyEvents):
        store.add("full", [Photo(b"x", [])])


def test_bad_files_are_refused():
    for data in (b"", b"not a photo", photo_bytes()[:60]):
        with pytest.raises(BadPhoto):
            open_photo(data)


def test_sideways_phone_photo_is_turned_and_exif_is_removed():
    exif = Image.Exif()
    exif[274] = 6             # orientation: turned
    exif[271] = "SecretPhone"  # camera maker
    image = open_photo(photo_bytes((40, 20), exif))
    assert image.size == (20, 40)
    saved = to_jpeg(image)
    assert b"SecretPhone" not in saved
    assert not Image.open(io.BytesIO(saved)).getexif()


def test_qr_code_reads_back():
    link = "https://example.com/?event=abcdefghijklmnopqrstuv"
    picture = cv2.imdecode(np.frombuffer(qr_png(link), np.uint8), cv2.IMREAD_GRAYSCALE)
    assert cv2.QRCodeDetector().detectAndDecode(picture)[0] == link


def test_photo_without_faces():
    assert FaceFinder().faces(to_cv(Image.new("RGB", (300, 200), "white"))) == []


def test_changed_model_file_is_refused(tmp_path):
    source = tmp_path / "source.bin"
    source.write_bytes(b"not the model")
    target = tmp_path / "models" / "model.onnx"
    with pytest.raises(RuntimeError):
        ensure_model(target, url=source.as_uri())
    assert not target.exists()


def test_guest_link_uses_the_public_address():
    for page in ("https://a.streamlit.app/~/+/", "https://a.streamlit.app/~/+?event=old", "https://a.streamlit.app", "https://a.streamlit.app/"):
        assert guest_link(page, "abc") == "https://a.streamlit.app/?event=abc"
    assert guest_link("http://localhost:8501/", "abc") == "http://localhost:8501/?event=abc"
