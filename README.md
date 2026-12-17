# Drone Security Analyst Agent

A prototype that analyses drone video or text frames with simulated telemetry, logs what it sees, raises alerts and answers questions.

## Features

- Frame descriptions from video using Gemini
- Alerts for people at night, loitering, climbing, fire or smoke, repeat vehicle visits and low battery
- Frame index searchable by object, location and time
- Follow-up questions about the analysed footage
- Built-in test scenarios that work without an API key

## How it works

```
Video or text frames + telemetry
  -> Detection (Gemini for video, keywords for text)
  -> Memory of repeat sightings
  -> Rule-based alerts and recommendations
  -> SQLite index
  -> Streamlit dashboard
```

## Run locally

```
pip install -r requirements.txt
streamlit run app.py
```

For video analysis and questions, add this to `.streamlit/secrets.toml` (never commit this file):

```
GEMINI_API_KEY = "your-key"
```

## Tests

```
pip install pytest
python -m pytest
```

## Limitations

- Objects are matched by colour and label, so similar vehicles can merge and the same one can be named differently between runs.
- The text keyword detector does not understand negation.
- Video analysis samples at most 10 frames.
- Video time and location are entered by the user.
- The index is kept in memory and is not saved between sessions.

## AI assistance

The first version of the code, tests and this README was written with Claude, then tested and revised using real video results.
