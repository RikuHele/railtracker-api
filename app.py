import requests
from datetime import datetime
from zoneinfo import ZoneInfo
from flask import Flask, jsonify, render_template

app = Flask(__name__)

def fetch_stations():
    url = "https://rata.digitraffic.fi/api/v1/metadata/stations"

    try:
        response = requests.get(url, timeout=10)
    except requests.exceptions.RequestException:
        raise RuntimeError("Virhe rajapintakyselyssä")

    if response.status_code != 200:
        raise RuntimeError("Virhe rajapintakyselyssä")

    data = response.json()

    return data

def fetch_trains(station):
    url = f"https://rata.digitraffic.fi/api/v1/live-trains/station/{station}?departing_trains=50"

    try:
        response = requests.get(url, timeout=10)
    except requests.exceptions.RequestException:
        raise RuntimeError("Virhe rajapintakyselyssä")
    
    if response.status_code != 200:
        raise RuntimeError("Virhe rajapintakyselyssä")
    
    data = response.json()

    return data

def get_departures(data, station, stations):
    now = datetime.now(ZoneInfo("Europe/Helsinki"))
    departures = []

    for train in data:
        if train["trainCategory"] == "Commuter" and not train["cancelled"]:
            destination = (train["timeTableRows"][-1]["stationShortCode"])
            destination = get_station_name(stations, destination)
            for row in train["timeTableRows"]:
                if (row["stationShortCode"] == station 
                    and row["type"] == "DEPARTURE" 
                    and not row["cancelled"] 
                    and row["trainStopping"] 
                    and row["commercialStop"]
                    and not row.get("actualTime")
                    ):
                    departure_time = row.get("liveEstimateTime", row["scheduledTime"])
                    parsed_time = datetime.fromisoformat(departure_time)
                    local_time = parsed_time.astimezone(ZoneInfo("Europe/Helsinki"))
                    formatted_time = local_time.strftime("%H:%M")
                    delay = row.get("differenceInMinutes")

                    if delay is None:
                        status = "Ei ennustetta"

                    elif delay < 0:
                        status = f"Etuajassa {abs(delay)} min"

                    elif delay > 0:
                        status = f"Myöhässä {delay} min"

                    else:
                        status = "Ajallaan"

                    if local_time >= now:
                        departures.append({
                            "line": train["commuterLineID"],
                            "time": local_time,
                            "formatted_time": formatted_time,
                            "track": row["commercialTrack"],
                            "status": status,
                            "destination": destination,
                        })

    departures.sort(key=lambda departure: departure["time"])

    return departures

def display_departures(departures):
    if not departures:
        print("Ei tulevia lähijunalähtöjä")
    else:
        for i in departures[:10]:
            print(f"{i["line"]} {i["destination"]} {i["formatted_time"]} Raide: {i["track"]} | {i["status"]}")

def find_station(stations, name):
    for station in stations:
        if station["passengerTraffic"] and station["stationName"].lower().removesuffix(" asema") == name.strip().lower().removesuffix(" asema"):
            return station["stationShortCode"]

    return None

def get_station_name(stations, code):
    for station in stations:
        if station["stationShortCode"] == code:
            return station["stationName"].removesuffix(" asema")

    return code
        
# stations = fetch_stations()
# name = input("\nAnna aseman nimi:\n")
# station = find_station(stations, name)

# if station is None:
#     print("\nAsemaa ei löytynyt.")
# else:
#     data = fetch_trains(station)
#     departures = get_departures(data, station, stations)
#     display_departures(departures)

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/api/test")
def test():
    return jsonify({
        "status": "ok",
        "message": "RailTracker API toimii"
    })

@app.route("/api/stations")
def stations():
    try:
        station_data = fetch_stations()    
        filtered_stations = []
        
        for station in station_data:
            if station["passengerTraffic"]:
                filtered_stations.append({
                    "name": station["stationName"],
                    "code": station["stationShortCode"],
                    "latitude": station["latitude"],
                    "longitude": station["longitude"],
                    })

        return jsonify(filtered_stations)

    except RuntimeError:
        return jsonify({"error": "Virhe rajapintakyselyssä"}), 502

@app.route("/api/departures/<station>")
def departures(station):
    try:
        stations = fetch_stations()
        data = fetch_trains(station)
        departure_data = get_departures(data, station, stations)

        return jsonify(departure_data)
    
    except RuntimeError:
        return jsonify({"error": "Virhe rajapintakyselyssä"}), 502

if __name__ == "__main__":
    app.run(debug=True, port=5001)