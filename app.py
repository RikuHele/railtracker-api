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
            for index, row in enumerate(train["timeTableRows"]):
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
                        current_destination = destination

                        if train["commuterLineID"] in ("I", "P"):
                            remaining_rows = train["timeTableRows"][index + 1:]

                            for remaining_row in remaining_rows:
                                if remaining_row["stationShortCode"] == "LEN":
                                    current_destination = "Lentoasema"
                                    break

                        departures.append({
                            "line": train["commuterLineID"],
                            "time": local_time,
                            "formatted_time": formatted_time,
                            "track": row["commercialTrack"],
                            "status": status,
                            "destination": current_destination,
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

def fetch_train_locations():
    url = "https://rata.digitraffic.fi/api/v1/train-locations/latest"

    try:
        response = requests.get(url, timeout=10)
    except requests.exceptions.RequestException:
        raise RuntimeError("Virhe rajapintakyselyssä")
    
    if response.status_code != 200:
        raise RuntimeError("Virhe rajapintakyselyssä")
    
    data = response.json()
    
    return data

def get_train_locations(data, live_trains, stations):
    train_lookup = {}
    locations = []

    for train in live_trains:
        train_id = (train["departureDate"], train["trainNumber"])
        train_lookup[train_id] = train
        
    for train in data:
        train_id = (train["departureDate"], train["trainNumber"])
        train_info = train_lookup.get(train_id)

        if train_info == None:
            continue

        if train_info["trainCategory"] not in ("Commuter", "Long-distance"):
            continue

        if train_info["cancelled"]:
            continue

        origin = train_info["timeTableRows"][0]["stationShortCode"]
        destination = train_info["timeTableRows"][-1]["stationShortCode"]

        origin = get_station_name(stations, origin)
        destination = get_station_name(stations, destination)
        coordinates = train["location"]["coordinates"]
        longitude = coordinates[0]
        latitude = coordinates[1]

        locations.append({
            "train_number": train["trainNumber"],
            "departure_date": train["departureDate"],
            "latitude": latitude,
            "longitude": longitude,
            "speed": train["speed"],
            "timestamp": train["timestamp"],
            "origin": origin,
            "destination": destination,
            "train_type": train_info["trainType"],
            "train_category": train_info["trainCategory"],
            "commuter_line": train_info["commuterLineID"],
        })

    return locations

def fetch_live_trains():
    url = "https://rata.digitraffic.fi/api/v1/live-trains"

    try:
        response = requests.get(url, timeout=10)
    except requests.exceptions.RequestException:
        raise RuntimeError("Virhe rajapintakyselyssä")
    if response.status_code != 200:
        raise RuntimeError("Virhe rajapintakyselyssä")

    data = response.json()

    return data


        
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

@app.route("/api/trains")
def trains():
    try:
        data = fetch_train_locations()
        live_trains = fetch_live_trains()
        stations = fetch_stations()
        train_data = get_train_locations(data, live_trains, stations)
        
        return jsonify(train_data)
    
    except RuntimeError:
        return jsonify({"error": "Virhe rajapintakyselyssä"}), 502

if __name__ == "__main__":
    app.run(debug=True, port=5001)