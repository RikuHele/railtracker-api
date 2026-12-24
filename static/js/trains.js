

const trainMarkers = {};
let isRefreshingTrains = false;

async function fetchTrainLocations() {
    const response = await fetch("/api/trains");

    if (!response.ok) {
        throw new Error("Sijaintien hakeminen epäonnistui");
    }

    const data = await response.json();
    return data;
}

function displayTrains(trains) {
    const activeTrainIds = new Set();

    for (const train of trains) {
        const trainId = `${train.departure_date}-${train.train_number}`;
        activeTrainIds.add(trainId);

        if (trainMarkers[trainId]) {
            trainMarkers[trainId].setLatLng([train.latitude, train.longitude]);
            trainMarkers[trainId].setPopupContent(getTrainPopup(train));

        } else {
            const marker = L.marker([train.latitude, train.longitude], { icon: createTrainIcon(train) }).addTo(map).bindPopup(getTrainPopup(train));

            trainMarkers[trainId] = marker;
        }
    }

    for (const trainId of Object.keys(trainMarkers)) {
        if (!activeTrainIds.has(trainId)) {
            trainMarkers[trainId].remove()
            delete trainMarkers[trainId];
        }
    }
}

async function refreshTrainLocations() {

    if (isRefreshingTrains) {
        return
    }

    isRefreshingTrains = true;

    try {

        const trains = await fetchTrainLocations();
        displayTrains(trains)

    } catch (error) {

        console.error(error.message)

    } finally {

        isRefreshingTrains = false;

    }
}

function startTrainTracking() {
    refreshTrainLocations();
    setInterval(refreshTrainLocations, 10000);
}

function getTrainLabel(train) {
    if (train.train_category === "Commuter") {
        return train.commuter_line
    } else {
        return `${train.train_type} ${train.train_number}`;
    }
}

function createTrainIcon(train) {
    const label = getTrainLabel(train);
    const isCommuter = train.train_category === "Commuter";

    return L.divIcon({
        html: label,
        className: isCommuter ? "train-marker commuter" : "train-marker long-distance",
        iconSize: isCommuter ? [32, 32] : [64, 32],
        iconAnchor: isCommuter ? [16, 16] : [32, 16],
    })
}

function getTrainPopup(train) {
    const label = getTrainLabel(train);
    const category = train.train_category === "Commuter" ? "Lähijuna" : "Kaukojuna";

    const popup = document.createElement("div");
    popup.classList.add("train-popup");

    const header = document.createElement("div");
    header.classList.add("train-popup-header");

    const badge = document.createElement("span");
    badge.classList.add("train-popup-badge");
    badge.classList.add(train.train_category === "Commuter" ? "commuter" : "long-distance"); badge.textContent = label
    header.appendChild(badge);

    const categoryText = document.createElement("span");
    categoryText.classList.add("train-popup-category");
    categoryText.textContent = category;
    header.appendChild(categoryText);

    popup.appendChild(header);

    const originLabel = document.createElement("p");
    originLabel.classList.add("train-popup-label");
    originLabel.textContent = "Lähtöasema";
    popup.appendChild(originLabel);

    const origin = document.createElement("p");
    origin.classList.add("train-popup-station");
    origin.textContent = train.origin;
    popup.appendChild(origin);

    const arrow = document.createElement("div");
    arrow.classList.add("train-popup-arrow");
    arrow.textContent = "↓"
    popup.appendChild(arrow);

    const destinationLabel = document.createElement("p");
    destinationLabel.classList.add("train-popup-label");
    destinationLabel.textContent = "Määränpää";
    popup.appendChild(destinationLabel);

    const destination = document.createElement("p");
    destination.classList.add("train-popup-station");
    destination.textContent = train.destination;
    popup.appendChild(destination);

    const speedLabel = document.createElement("p");
    speedLabel.classList.add("train-popup-label");
    speedLabel.textContent = "Nopeus";
    popup.appendChild(speedLabel);

    const speed = document.createElement("p");
    speed.classList.add("train-popup-speed");
    speed.textContent = `${train.speed} km/h`;
    popup.appendChild(speed);

    return popup
}