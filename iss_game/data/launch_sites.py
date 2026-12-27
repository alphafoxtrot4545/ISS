"""Launch sites on the Chief Engineer's map, and the weather there. Each site a team owns gives it 1 launch a year."""

# id -> name, where it is, and its position (degrees of longitude and latitude)
LAUNCH_SITES = {
    "south_florida": {"name": "South Florida", "place": "Southern Florida", "lon": -80.5, "lat": 25.7},
    "canaveral": {"name": "Cape Canaveral", "place": "Florida's Space Coast", "lon": -80.6, "lat": 28.5},
    "brownsville": {"name": "Brownsville", "place": "Southern tip of Texas", "lon": -97.3, "lat": 26.0},
    "california": {"name": "Southern California", "place": "Pacific coast", "lon": -120.4, "lat": 34.7},
}
FIRST_SITE = "south_florida"        # every team starts with this one

# Every year each site gets one of these at random, the same for every team. "chance" is in %, and "risk" is added to the
# chance of losing any rocket launched from there that year.
WEATHER = [
    {"name": "Clear skies", "icon": "☀️", "chance": 40, "risk": 0},
    {"name": "Breezy", "icon": "⛅", "chance": 25, "risk": 5},
    {"name": "Strong winds", "icon": "💨", "chance": 15, "risk": 12},
    {"name": "Thunderstorms", "icon": "⛈️", "chance": 12, "risk": 22},
    {"name": "Hurricane-force storm", "icon": "🌀", "chance": 8, "risk": 33},
]
