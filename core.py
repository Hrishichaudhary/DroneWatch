import json, os, re, sqlite3

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
COLORS = "blue red white black silver grey green yellow".split()
KINDS = {"person": "person people man woman intruder", "vehicle": "truck car van bike motorcycle pickup",
         "animal": "dog cat cow", "hazard": "fire smoke"}
SCHEMA = ('{"description": str, "objects": [{"type": "person|vehicle|animal|hazard", '
          '"label": str, "color": str, "action": str}]}')

def ask(parts, as_json=False):
    import time
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    cfg = types.GenerateContentConfig(response_mime_type="application/json") if as_json else None
    error = None
    for attempt in range(2):
        for model in (MODEL, "gemini-3.5-flash", "gemini-3.8-flash"):
            try:
                return client.models.generate_content(model=model, contents=parts, config=cfg).text
            except Exception as e:
                error = e
        time.sleep(5 * (attempt + 1))
    raise error

def keyword_detect(text):
    """Offline detector for text frames. It does not understand negation."""
    t = text.lower()
    color = next((c for c in COLORS if re.search(rf"\b{c}\b", t)), "")
    found = []
    for kind, words in KINDS.items():
        for w in words.split():
            if re.search(rf"\b{w}\b", t):
                found.append({"type": kind, "label": "person" if kind == "person" else w,
                              "color": color if kind == "vehicle" else "", "action": t})
                break
    return found

def see_image(jpeg, known=()):
    from google.genai import types
    prompt = ("You are a property security analyst viewing a drone frame. Report only what is visible. "
              "Earlier frames logged these objects as color|label: " + (", ".join(known) or "none") +
              ". If you see the same object again, reuse its exact color and label. "
              "Return JSON: " + SCHEMA)
    return json.loads(ask([types.Part.from_bytes(data=jpeg, mime_type="image/jpeg"), prompt], True))

def minutes(hhmm):
    h, m = map(int, hhmm.split(":"))
    return h * 60 + m

def analyse(frames, low_battery=20):
    """frames: dicts with time, location, description, optional objects/altitude/battery (one day, in order)."""
    alerts, events, memory, raised = [], [], {}, set()
    def alert(key, level, f, msg, advice):
        if key not in raised:
            raised.add(key)
            alerts.append({"time": f["time"], "frame": f["frame"], "level": level, "alert": msg, "recommendation": advice})
    for i, f in enumerate(frames, 1):
        f["frame"] = i
        if "objects" not in f:
            f["objects"] = keyword_detect(f["description"])
        now, place = minutes(f["time"]), f["location"]
        night = now >= 22 * 60 or now < 5 * 60
        if f.get("battery", 100) < low_battery:
            alert("battery", "Medium", f, f"Drone battery low ({f['battery']}%)", "Return the drone to dock.")
        for o in f["objects"]:
            kind, label = o.get("type", ""), o.get("label", "").lower()
            colour = o.get("color", "").lower()
            if colour in ("none", "unknown", "n/a"):
                colour = ""
            name = label if colour in label else f"{colour} {label}".strip()
            # Heuristic identity: same colour + label. A person is also tied to a location.
            key = (name, place) if kind == "person" else (name,)
            m = memory.get(key)
            if not m or now - m["last"] > 10:
                m = memory[key] = {"first": now, "last": now, "hits": 0,
                                   "visits": (m["visits"] if m else 0) + 1}
            m["last"] = now
            m["hits"] += 1
            seen = f" (visit {m['visits']} today)" if m["visits"] > 1 else ""
            events.append({"frame": i, "action": o.get("action", ""), "time": f["time"], "location": place, "type": kind, "object": name,
                           "log": f"{name.capitalize()} spotted at {place}, {f['time']}{seen}."})
            visit = (key, m["visits"])
            if kind == "person" and night:
                alert(("night", visit), "High", f, f"Person at {place} at night",
                      "Turn on lights and verify on live feed.")
            if kind == "person" and m["hits"] >= 3:
                alert(("loiter", visit), "High", f, f"Person loitering at {place} for {now - m['first']} min",
                      "Send a guard to check.")
            if kind == "vehicle" and m["visits"] == 2:
                alert(("repeat", key), "Low", f, f"{name.capitalize()} returned a second time",
                      "Check it against expected visitors.")
            if kind == "hazard":
                alert(("hazard", label), "Critical", f, f"{label.capitalize()} detected at {place}",
                      "Call emergency services and keep people away.")
            if kind == "person" and re.search(r"climb|jump", o.get("action", "").lower()):
                alert(("climb", visit), "Critical", f, f"Person climbing at {place}",
                      "Treat as a break-in and call security.")
    return events, alerts

def build_index(frames, events):
    db = sqlite3.connect(":memory:", check_same_thread=False)
    db.execute("create table idx(frame int, time text, location text, type text, object text, description text)")
    desc = {f["frame"]: f["description"] for f in frames}
    db.executemany("insert into idx values(?,?,?,?,?,?)",
                   [(e["frame"], e["time"], e["location"], e["type"], e["object"], desc[e["frame"]]) for e in events])
    return db

def search(db, word="", start="00:00", end="23:59"):
    like = f"%{word.lower().strip()}%"
    cur = db.execute("select * from idx where (object like ? or type like ? or location like ?) "
                     "and time between ? and ? order by frame", (like, like, like, start, end))
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur]

def answer(question, events, alerts):
    context = json.dumps({"events": events, "alerts": alerts})
    return ask([f"Answer only from this data and cite frame numbers. If it is not there, say so.\n{context}\nQuestion: {question}"])
