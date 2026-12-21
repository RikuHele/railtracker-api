async function fetchStations() {
    const response = await fetch("/api/stations");

    if (!response.ok) {
        throw new Error("Asemien hakeminen epäonnistui");
    }

    const data = await response.json();
    return data;
}

async function init() {
    const stations = await fetchStations();
    const stationInput = document.querySelector("#station-input");
    const stationResults = document.querySelector("#station-results");
    const selectedStation = document.querySelector("#selected-station");
    let refreshInterval = null;
    let selectionId = 0;

    stationInput.addEventListener("input", function() {
        const query = stationInput.value.toLowerCase().trim();
        
        if (query === "") {
            stationResults.innerHTML = "";
            return;
        }
        
        const filtered = stations.filter(station => station.name.toLowerCase().includes(query));

        stationResults.innerHTML = "";

        for (const station of filtered) {
            const button = document.createElement("button");
            button.textContent = station.name;
            button.classList.add("station-result");

            button.addEventListener("click", async function() {
                selectionId += 1;
                const currentSelectionId = selectionId;
                stationInput.value = station.name;
                selectedStation.textContent = station.name;

                stationResults.innerHTML = "";

                if (refreshInterval !== null) {
                    clearInterval(refreshInterval);
                    refreshInterval = null;
                }

                try {
                    updateLiveStatus("connecting");
                    displayLoading();

                    const departures = await fetchDepartures(station.code);

                    if (currentSelectionId !== selectionId) {
                        return;
                    }

                    displayDepartures(departures);
                    updateTimestamp();
                    updateLiveStatus("live");

                }   catch (error) {

                    if (currentSelectionId !== selectionId) {
                        return;
                    }

                    displayError(error.message);
                    updateLiveStatus("offline");
                }

                let isRefreshing = false;

                refreshInterval = setInterval(async function() {

                    if (isRefreshing) {
                        return;
                    }

                    isRefreshing = true;

                    try {
                        const departures = await fetchDepartures(station.code);

                        if (currentSelectionId !== selectionId) {
                            return;
                        }

                        displayDepartures(departures);
                        updateTimestamp();
                        updateLiveStatus("live");
                    } catch (error) {

                        if (currentSelectionId !== selectionId) {
                            return;
                        }

                        console.error(error.message);
                        updateLiveStatus("offline");

                    } finally {
                        isRefreshing = false;
                    }
                }, 30000);

            });

            stationResults.appendChild(button);

        }
    });
}

async function fetchDepartures(stationCode) {
    const response = await fetch(`/api/departures/${stationCode}`);

    if (!response.ok) {
        throw new Error("Junalähtöjen hakeminen epäonnistui");
    }

    const data = await response.json();
    return data;
}

function displayDepartures(departures) {
    const departureResults = document.querySelector("#departure-results");

    departureResults.innerHTML = "";

    if (departures.length === 0) {
        const message = document.createElement("p");
        message.classList.add("empty-state");
        message.textContent = "Ei tulevia lähijunalähtöjä"
        departureResults.appendChild(message)
        return
    }

    for (const departure of departures) {
        const card = document.createElement("div");
        card.classList.add("departure-card");

        const line = document.createElement("div");
        line.classList.add("train-line");
        line.textContent = departure.line;
        card.appendChild(line);

        const info = document.createElement("div");
        info.classList.add("train-info");

        const destination = document.createElement("p");
        destination.classList.add("train-destination");
        destination.textContent = departure.destination;

        const track = document.createElement("p");
        track.classList.add("train-track");
        track.textContent = `Raide ${departure.track}`;

        info.appendChild(destination);
        info.appendChild(track);
        card.appendChild(info);

        const departureInfo = document.createElement("div");
        departureInfo.classList.add("train-departure");

        const time = document.createElement("p");
        time.classList.add("train-time");
        time.textContent = departure.formatted_time;

        const status = document.createElement("p");
        status.classList.add("train-status");
        status.textContent = departure.status

        if (departure.status === "Ajallaan") {
            status.classList.add("on-time");
        }

        else if (departure.status.startsWith("Myöhässä")) {
            status.classList.add("delayed");
        }

        departureInfo.appendChild(time);
        departureInfo.appendChild(status);
        card.appendChild(departureInfo);
        
        departureResults.appendChild(card);
    }
}

function displayError(message) {
    const departureResults = document.querySelector("#departure-results");
    departureResults.textContent = "";

    const errorMessage = document.createElement("p");
    errorMessage.classList.add("error-state");
    errorMessage.textContent = message;

    departureResults.appendChild(errorMessage);
}

function displayLoading() {
    const lastUpdated = document.querySelector("#last-updated");
    lastUpdated.textContent = "";

    const departureResults = document.querySelector("#departure-results");
    departureResults.textContent = "";

    const loading = document.createElement("div");
    loading.classList.add("loading-state");

    const spinner = document.createElement("div");
    spinner.classList.add("loading-spinner");

    const message = document.createElement("p");
    message.textContent = "Haetaan junalähtöjä...";

    loading.appendChild(spinner);
    loading.appendChild(message);
    departureResults.appendChild(loading);
}

function updateTimestamp () {
    const timestamp = document.querySelector("#last-updated");
    const now = new Date();
    const formattedTime = now.toLocaleTimeString("fi-FI");

    timestamp.textContent = `Päivitetty klo ${formattedTime}`
}

function updateLiveStatus(status) {
    const liveStatus = document.querySelector("#live-status");
    const liveText = document.querySelector("#live-text")

    liveStatus.classList.remove("connecting", "offline");

    if (status !== "live") {
        liveStatus.classList.add(status);
    }

    if (status === "live") {
        liveText.textContent = "Live";
    }

    else if (status === "connecting") {
        liveText.textContent = "Connecting";
    }

    else if (status === "offline") {
        liveText.textContent = "Offline";
    }
}

init().catch(function(error) {
    displayError(error.message);
    updateLiveStatus("offline");
});