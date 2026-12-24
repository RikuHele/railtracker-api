let map;
const stationMarkers = {};
let previousMarker = null;

const stationIcon = L.divIcon({
    className: "station-marker",
    html: "🚆",
    iconSize: [32, 32],
    iconAnchor: [16, 16],
});

const selectedStationIcon = L.divIcon({
    className: "station-marker selected",
    html: "🚆",
    iconSize: [40, 40],
    iconAnchor: [20, 20],
});

function initMap() {
    map = L.map("map").setView([60.1699, 24.9384], 11);
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
        minZoom: 6,
        maxZoom: 19,
    }).addTo(map);
}

function displayStations(stations, onStationSelect) {
    for (const station of stations) {
        const marker = L.marker([station.latitude, station.longitude], { icon: stationIcon }).addTo(map).bindPopup(station.name);
        stationMarkers[station.code] = marker

        marker.on("click", function () {
            onStationSelect(station);
        })
    }
}

function focusStation(station) {
    map.flyTo([station.latitude, station.longitude], 14);

    if (previousMarker !== null) {
        previousMarker.setIcon(stationIcon);
    }

    const marker = stationMarkers[station.code]
    marker.setIcon(selectedStationIcon)
    previousMarker = marker
}