// Browser-only work: photos, device location, previews and form requests.
const page = document.body.dataset.page;
const MAX_PHOTO_SIZE = 5 * 1024 * 1024;
const LOCATION_LIFETIME = 10 * 60 * 1000;

async function sendJSON(url, values) {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(values),
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || "The request failed. Please try again.");
  return result;
}

function showError(element, message) {
  element.textContent = message;
  element.hidden = !message;
}

// A nickname and avatar create a guest profile remembered by this browser.
if (page === "welcome") {
  const form = document.querySelector("#profile-form");
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      const result = await sendJSON("/api/profile", {
        nickname: document.querySelector("#nickname").value,
        avatar: form.querySelector("input[name=avatar]:checked").value,
      });
      window.location.assign(result.next);
    } catch (error) {
      showError(document.querySelector("#profile-error"), error.message);
      button.disabled = false;
    }
  });
}

// Leaflet draws the device marker. There is no marker-drag or map-click editor.
let map;
let marker;
let accuracyCircle;
function showMap(location) {
  const container = document.querySelector("#map");
  if (typeof L === "undefined") {
    container.textContent = "The map could not load. Coordinates are shown below. Check your internet connection.";
    return;
  }
  const point = [location.latitude, location.longitude];
  if (!map) {
    map = L.map(container).setView(point, 17);
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    }).addTo(map);
    marker = L.marker(point, { draggable: false }).addTo(map);
    accuracyCircle = L.circle(point, { radius: location.accuracy, color: "#6756d6" }).addTo(map);
  } else {
    marker.setLatLng(point);
    accuracyCircle.setLatLng(point).setRadius(location.accuracy);
    map.setView(point, 17);
  }
}

if (page === "report") {
  const form = document.querySelector("#report-form");
  const errorBox = document.querySelector("#report-error");
  const reviewButton = document.querySelector("#review-button");
  const saveButton = document.querySelector("#save-report");
  const status = document.querySelector("#location-status");
  const coordinates = document.querySelector("#coordinates");
  const photos = { main: null, close: null };
  const versions = { main: 0, close: 0 };
  let location = null;
  let locating = false;
  let saving = false;

  function updateReady() {
    reviewButton.disabled = !photos.main || !location || locating || saving;
  }

  function connectPhoto(kind) {
    const input = document.querySelector(`#${kind}-photo`);
    input.addEventListener("change", () => {
      const version = ++versions[kind];
      const file = input.files[0];
      photos[kind] = null;
      document.querySelector(`#${kind}-preview-box`).hidden = true;
      updateReady();
      showError(errorBox, "");
      if (!file) return;
      if (!["image/jpeg", "image/png", "image/webp"].includes(file.type) || file.size > MAX_PHOTO_SIZE) {
        input.value = "";
        showError(errorBox, "Choose a JPEG, PNG or WebP photo no larger than 5 MB.");
        return;
      }
      const reader = new FileReader();
      reader.onload = () => {
        if (version !== versions[kind]) return;
        photos[kind] = reader.result;
        document.querySelector(`#${kind}-preview`).src = reader.result;
        document.querySelector(`#${kind}-preview-box`).hidden = false;
        updateReady();
      };
      reader.onerror = () => showError(errorBox, "The photo could not be read. Please choose it again.");
      reader.readAsDataURL(file);
    });
  }
  connectPhoto("main");
  connectPhoto("close");
  document.querySelector("#replace-main").addEventListener("click", () => document.querySelector("#main-photo").click());
  document.querySelector("#remove-close").addEventListener("click", () => {
    versions.close++;
    photos.close = null;
    document.querySelector("#close-photo").value = "";
    document.querySelector("#close-preview-box").hidden = true;
  });

  function captureLocation() {
    location = null;
    locating = true;
    coordinates.textContent = "Waiting for a new device reading.";
    status.textContent = "Requesting your location… Allow access in your browser.";
    document.querySelector("#refresh-location").disabled = true;
    updateReady();
    function failed(error) {
      locating = false;
      const reasons = { 1: "Location permission was denied. Allow it in browser settings and refresh location.",
        2: "Your device could not find its position. Try again in a safe place with better reception.",
        3: "The location request timed out. Please try Refresh Location." };
      status.textContent = reasons[error.code] || "Location is unavailable in this browser. Use a supported browser over HTTPS or localhost.";
      document.querySelector("#refresh-location").disabled = false;
      updateReady();
    }
    if (!navigator.geolocation || !window.isSecureContext) {
      failed({ code: 0 });
      return;
    }
    navigator.geolocation.getCurrentPosition((position) => {
      const values = position.coords;
      if (![values.latitude, values.longitude, values.accuracy, position.timestamp].every(Number.isFinite) || values.accuracy <= 0) {
        failed({ code: 2 });
        return;
      }
      location = { latitude: values.latitude, longitude: values.longitude,
        accuracy: values.accuracy, captured_at: position.timestamp };
      locating = false;
      status.textContent = `Location captured · estimated accuracy ±${Math.round(location.accuracy)} m`;
      coordinates.textContent = `${location.latitude.toFixed(6)}, ${location.longitude.toFixed(6)} · ${new Date(location.captured_at).toLocaleTimeString()}`;
      document.querySelector("#refresh-location").disabled = false;
      showMap(location);
      updateReady();
    }, failed, { enableHighAccuracy: true, maximumAge: 0, timeout: 20000 });
  }
  document.querySelector("#refresh-location").addEventListener("click", captureLocation);
  captureLocation();

  function locationIsFresh() {
    if (!location || Date.now() - location.captured_at > LOCATION_LIFETIME) {
      showError(errorBox, "Refresh your device location before continuing.");
      return false;
    }
    return true;
  }

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    if (!form.reportValidity() || !photos.main || !locationIsFresh()) return;
    showError(errorBox, "");
    const review = document.querySelector("#review-content");
    review.replaceChildren();
    for (const kind of ["main", "close"]) {
      if (!photos[kind]) continue;
      const image = document.createElement("img");
      image.src = photos[kind];
      image.alt = kind === "main" ? "Main photo for review" : "Close-up for review";
      image.className = "review-photo";
      review.append(image);
    }
    const details = [
      `Condition: ${document.querySelector("#condition").value}`,
      `Notes: ${document.querySelector("#notes").value || "No notes added."}`,
      `Reporter location: ${location.latitude.toFixed(6)}, ${location.longitude.toFixed(6)}`,
      `Estimated accuracy: ±${Math.round(location.accuracy)} m · captured ${new Date(location.captured_at).toLocaleTimeString()}`,
      "Saving this report earns 10 XP, regardless of condition.",
    ];
    for (const detail of details) {
      const paragraph = document.createElement("p");
      paragraph.textContent = detail;
      review.append(paragraph);
    }
    document.querySelector("#edit-panel").hidden = true;
    document.querySelector("#review-panel").hidden = false;
    reviewButton.hidden = true;
    window.scrollTo({ top: 0, behavior: "smooth" });
  });

  document.querySelector("#back-to-edit").addEventListener("click", () => {
    document.querySelector("#edit-panel").hidden = false;
    document.querySelector("#review-panel").hidden = true;
    reviewButton.hidden = false;
    if (map) map.invalidateSize();
  });

  saveButton.addEventListener("click", async () => {
    if (saving || !locationIsFresh()) return;
    saving = true;
    saveButton.disabled = true;
    saveButton.textContent = "Saving…";
    document.querySelector("#back-to-edit").disabled = true;
    try {
      const result = await sendJSON("/api/report", {
        request_id: form.dataset.requestId,
        condition: document.querySelector("#condition").value,
        notes: document.querySelector("#notes").value,
        main_photo: photos.main,
        close_photo: photos.close,
        ...location,
      });
      window.location.assign(result.next);
    } catch (error) {
      showError(errorBox, error.message);
      saving = false;
      saveButton.disabled = false;
      saveButton.textContent = "Save report +10 XP";
      document.querySelector("#back-to-edit").disabled = false;
    }
  });
}

if (page === "detail") {
  const element = document.querySelector("#map");
  showMap({ latitude: Number(element.dataset.lat), longitude: Number(element.dataset.lon),
    accuracy: Number(element.dataset.accuracy) });
  document.querySelector("#saved-location-time").textContent = `Captured ${new Date(Number(element.dataset.captured)).toLocaleString()}`;
}
