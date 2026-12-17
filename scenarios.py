# (time, location, description, altitude_m, battery_pct)
SCENARIOS = {
    "Midnight intruder": [
        ("00:01", "main gate", "man standing near the gate", 30, 90),
        ("00:03", "main gate", "man still waiting at the gate", 30, 88),
        ("00:06", "main gate", "man looking through the gate", 30, 85),
        ("00:08", "east fence", "person climbing the fence", 25, 83)],
    "Repeat truck": [
        ("09:00", "garage", "blue truck parked at garage", 40, 95),
        ("09:30", "driveway", "empty driveway", 40, 80),
        ("12:00", "garage", "blue truck arrives at garage", 40, 60)],
    "Normal day (false alarm check)": [
        ("10:00", "main gate", "woman walking past the gate", 35, 92),
        ("10:20", "garden", "dog running in garden", 35, 80),
        ("14:00", "driveway", "white car leaving driveway", 35, 55)],
    "Emergency": [
        ("15:00", "warehouse", "smoke rising from the warehouse roof", 50, 40),
        ("15:02", "warehouse", "fire visible at warehouse, red van nearby", 50, 18)],
}
