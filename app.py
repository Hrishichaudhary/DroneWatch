import json, os, tempfile
import pandas as pd
import streamlit as st
import core
from scenarios import SCENARIOS

st.set_page_config(page_title="Drone Security Analyst", page_icon="🛸", layout="wide")
try:
    os.environ.setdefault("GEMINI_API_KEY", st.secrets["GEMINI_API_KEY"])
except Exception:
    pass
has_key = bool(os.getenv("GEMINI_API_KEY"))
st.title("Drone security analyst")

def video_frames(file, start, place, every, limit):
    import cv2
    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp:
        tmp.write(file.getvalue())
    cap = cv2.VideoCapture(tmp.name)
    step = max(1, int((cap.get(cv2.CAP_PROP_FPS) or 25) * every))
    frames, n, bar = [], 0, st.progress(0.0)
    while len(frames) < limit:
        cap.set(cv2.CAP_PROP_POS_FRAMES, n * step)
        ok, img = cap.read()
        if not ok:
            break
        jpg = cv2.imencode(".jpg", img)[1].tobytes()
        t = core.minutes(start) + int(n * every // 60)
        known = sorted({f"{o.get('color', '')}|{o.get('label', '')}" for f in frames for o in f["objects"]})
        frames.append({**core.see_image(jpg, known), "time": f"{t // 60 % 24:02d}:{t % 60:02d}",
                       "location": place, "image": jpg})
        n += 1
        bar.progress(n / limit)
    cap.release()
    os.unlink(tmp.name)
    return frames

@st.cache_data(show_spinner=False)
def ai_summary(data):
    return core.ask([f"Summarise this drone footage in one sentence:\n{data}"])

with st.sidebar:
    source = st.radio("Input", ["Simulated scenario", "Type your own", "Upload video"])
    frames = None
    if source == "Simulated scenario":
        name = st.selectbox("Scenario", list(SCENARIOS))
        frames = [dict(zip(("time", "location", "description", "altitude", "battery"), r)) for r in SCENARIOS[name]]
    elif source == "Type your own":
        raw = st.text_area("One frame per line: HH:MM | location | description",
                           "00:01 | main gate | man standing near gate")
        try:
            frames = []
            for line in raw.strip().splitlines():
                t, p, d = [x.strip() for x in line.split("|", 2)]
                core.minutes(t)
                frames.append({"time": t.zfill(5), "location": p, "description": d})
        except ValueError:
            st.error("Use the format HH:MM | location | description")
            frames = None
    elif not has_key:
        st.warning("Add GEMINI_API_KEY in the app secrets to analyse video.")
    else:
        file = st.file_uploader("Video", type=["mp4", "mov"])
        start = st.text_input("Start time (simulated telemetry)", "23:50")
        place = st.text_input("Location", "main gate")
        every = st.slider("Seconds between frames", 1, 60, 5)
        if file and st.button("Analyse video"):
            try:
                st.session_state.video = video_frames(file, start, place, every, 10)
            except Exception as e:
                st.error(f"Analysis failed: {e}. Check the API key and quota, then retry.")
        frames = st.session_state.get("video")

if not frames:
    st.info("Choose an input in the sidebar to start.")
    st.stop()

events, alerts = core.analyse(frames)
db = core.build_index(frames, events)

a, b, c = st.columns(3)
a.metric("Frames", len(frames))
b.metric("Objects logged", len(events))
c.metric("Alerts", len(alerts))
counts = pd.Series([e["object"] for e in events]).value_counts()
summary = (f"{len(frames)} frames showing " + ", ".join(counts.index) if len(counts) else "nothing detected") + f"; {len(alerts)} alert(s)."
if has_key:
    try:
        summary = ai_summary(json.dumps([f["description"] for f in frames] + [a["alert"] for a in alerts]))
    except Exception:
        pass
st.write("Summary: " + summary)

t1, t2, t3, t4 = st.tabs(["Alerts", "Logs", "Search frames", "Ask the agent"])
with t1:
    if not alerts:
        st.success("No alerts.")
    for x in alerts:
        box = st.error if x["level"] in ("High", "Critical") else st.warning
        box(f"**{x['level']}**, {x['time']}, frame {x['frame']}: {x['alert']}. {x['recommendation']}")
with t2:
    for e in events:
        st.write(e["log"])
with t3:
    word = st.text_input("Object, type or location", placeholder="truck")
    s, e = st.slider("Time range (minutes of day)", 0, 1439, (0, 1439))
    rows = core.search(db, word, f"{s // 60:02d}:{s % 60:02d}", f"{e // 60:02d}:{e % 60:02d}")
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    for f in frames:
        if "image" in f and f["frame"] in {r["frame"] for r in rows}:
            st.image(f["image"], caption=f"Frame {f['frame']}: {f['description']}", width=420)
with t4:
    if not has_key:
        st.info("Add GEMINI_API_KEY to enable questions.")
    else:
        q = st.text_input("Question", placeholder="What objects were in the video?")
        if q:
            try:
                st.write(core.answer(q, events, alerts))
            except Exception as ex:
                st.error(f"Could not answer: {ex}")