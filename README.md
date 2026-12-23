# EventPic

Scan a QR code, take a selfie, and get only the event photos you are in.

**Try it online:** https://imran-eventpic.streamlit.app/ (it may take a minute to wake up)

1. The host uploads the event photos and gets a QR code.
2. A guest scans it and takes a selfie.
3. EventPic shows the photos that guest is in, ready to download.

## Run it

```
pip install -r requirements.txt
streamlit run app.py
```

The first start downloads the 39 MB face matching model from OpenCV and checks it.

Open http://localhost:8501. To test the QR code with a phone, the app has to be online.

## How it works

- **YuNet** (OpenCV) finds every face in each photo.
- **SFace** (OpenCV) turns each face into 128 numbers. Two photos of the same person give similar numbers.
- The selfie is compared with every face. A similarity of 0.363 or more counts as a match, which is the value OpenCV publishes for this model.
- The QR code holds a link with a long random code, so the link cannot be guessed.

| File | What it does |
|---|---|
| `app.py` | The host page and the guest page |
| `eventpic/faces.py` | Finds and compares faces |
| `eventpic/download.py` | Gets the face matching model |
| `eventpic/images.py` | Reads photos, makes QR codes |
| `eventpic/store.py` | Keeps events in memory and removes them after 2 hours |

## Privacy and limits

- Photos stay in memory for up to 2 hours, then they are removed. The host can delete an event at any time. Selfies are not saved.
- Hidden photo data, such as GPS location, is removed.
- Someone who holds up a photo of another guest could see that guest's photos. There is no check that a selfie is live.
- Face matching makes mistakes, more often with small, dark or turned faces. Accuracy has not been measured on a large set of photos.
- This is a demo: 40 photos per event, 10 events at a time.

## Tests

```
pip install pytest
pytest
```

## Credits

I first made EventPic as a college project. This version was rebuilt in 2026 with help from Claude Code.

Models from the [OpenCV Zoo](https://github.com/opencv/opencv_zoo): YuNet by Shiqi Yu (MIT) and SFace (Apache 2.0). Copies of both licences are in `models/`.
