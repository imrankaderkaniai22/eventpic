"""EventPic: scan the QR code, take a selfie, get your own event photos."""
import io
import zipfile
from urllib.parse import urlencode, urlsplit, urlunsplit

import streamlit as st

from eventpic.faces import FaceFinder
from eventpic.images import BadPhoto, open_photo, qr_png, to_cv, to_jpeg
from eventpic.store import MAX_PHOTOS, EventStore, Photo, TooManyEvents

st.set_page_config(page_title="EventPic", page_icon="📸")


@st.cache_resource
def finder():
    return FaceFinder()


@st.cache_resource
def store():
    return EventStore()


def event_link(code):
    parts = urlsplit(st.context.url or "http://localhost:8501/")
    return urlunsplit((parts.scheme, parts.netloc, parts.path or "/", urlencode({"event": code}), ""))


def as_zip(photos):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        for number, photo in enumerate(photos, 1):
            z.writestr(f"photo-{number:02d}.jpg", photo.jpeg)
    return out.getvalue()


def host_page():
    st.title("EventPic")
    st.write("Upload your event photos and share one QR code. Each guest takes a selfie and gets only the photos they are in.")

    with st.form("new-event"):
        name = st.text_input("Event name", max_chars=80, placeholder="College fest")
        files = st.file_uploader(f"Event photos (up to {MAX_PHOTOS})", type=["jpg", "jpeg", "png", "webp"],
                                 accept_multiple_files=True)
        allowed = st.checkbox("I have permission to share these photos.")
        go = st.form_submit_button("Create event", type="primary")

    if go:
        st.session_state.pop("event", None)
        if not files:
            st.error("Add at least one photo.")
        elif len(files) > MAX_PHOTOS:
            st.error(f"Add {MAX_PHOTOS} photos or fewer.")
        elif not allowed:
            st.error("Please confirm that you have permission to share these photos.")
        else:
            create_event(name, files)

    code = st.session_state.get("event")
    event = store().get(code) if code else None
    if event:
        show_event(event)

    st.caption("Photos stay in memory for up to 2 hours and are then removed. Selfies are not saved. "
               "This is a demo, so please do not upload private photos.")


def create_event(name, files):
    photos, skipped = [], []
    bar = st.progress(0.0, "Looking for faces...")
    for number, file in enumerate(files, 1):
        try:
            image = open_photo(file.getvalue())
            photos.append(Photo(to_jpeg(image), finder().faces(to_cv(image))))
        except BadPhoto:
            skipped.append(file.name)
        bar.progress(number / len(files), f"Photo {number} of {len(files)}")
    bar.empty()
    if skipped:
        st.warning("Could not read: " + ", ".join(skipped))
    if not photos:
        st.error("None of these files could be read as photos.")
        return
    try:
        st.session_state["event"] = store().add(name, photos).code
    except TooManyEvents as error:
        st.error(str(error))


def show_event(event):
    link = event_link(event.code)
    st.subheader(event.name)
    st.write(f"{len(event.photos)} photos, {sum(len(p.faces) for p in event.photos)} faces found.")
    qr = qr_png(link)
    left, right = st.columns([1, 1])
    left.image(qr, caption="Guests scan this")
    right.code(link, language=None, wrap_lines=True)
    right.link_button("Open the guest page", link)
    right.download_button("Download QR code", qr, "eventpic-qr.png", "image/png")
    if right.button("Delete this event now"):
        store().delete(event.code)
        st.session_state.pop("event", None)
        st.rerun()


def guest_page(code):
    event = store().get(code)
    if event is None:
        st.title("EventPic")
        st.error("This event has ended or the link is wrong. Ask the host for a new QR code.")
        return
    st.title(event.name)
    st.write("Take a selfie or choose one. You will see only the photos you are in.")
    camera, upload = st.tabs(["Take a selfie", "Choose a photo"])
    with camera:
        shot = st.camera_input("Selfie", label_visibility="collapsed")
    with upload:
        chosen = st.file_uploader("Your photo", type=["jpg", "jpeg", "png", "webp"])
    selfie = shot or chosen
    if selfie is None:
        return
    try:
        faces = finder().faces(to_cv(open_photo(selfie.getvalue())))
    except BadPhoto as error:
        st.error(str(error))
        return
    if not faces:
        st.warning("No face found. Try again in better light, looking at the camera.")
        return
    if len(faces) > 1:
        st.info("More than one face found, so the largest one is used.")
    mine = event.photos_of(faces[0])
    if not mine:
        st.info("No photos of you were found in this event.")
        return
    st.success(f"Found {len(mine)} photo{'s' if len(mine) != 1 else ''} of you.")
    st.download_button("Download all", as_zip(mine), "my-photos.zip", "application/zip", type="primary")
    for photo in mine:
        st.image(photo.jpeg)
    st.caption("Your selfie is used for this search only and is not saved. Face matching can make mistakes.")


code = st.query_params.get("event")
if code:
    guest_page(code)
else:
    host_page()
