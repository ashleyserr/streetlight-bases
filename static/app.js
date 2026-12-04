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
    L.tileLayer(MAP_CONFIG.tileUrl, {
      maxZoom: MAP_CONFIG.maxZoom,
      attribution: MAP_CONFIG.attribution,
    }).addTo(map);
  }
  if (!marker) {
    marker = L.marker(point, { draggable: false }).addTo(map).bindPopup("Your captured device position");
    accuracyCircle = L.circle(point, { radius: location.accuracy, color: "#17685b" }).addTo(map);
  } else {
    marker.setLatLng(point);
    accuracyCircle.setLatLng(point).setRadius(location.accuracy);
  }
  map.invalidateSize();
  map.fitBounds(accuracyCircle.getBounds(), { padding: [35, 35], maxZoom: 17 });
  marker.openPopup();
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
  const pendingPhotos = new Set();
  const confirmLocation = document.querySelector("#confirm-location");

  const confirmation = document.querySelector("#location-confirmation");
  const mapWaiting = document.querySelector("#map-waiting");
  const findAddress = document.querySelector("#find-address");
  const addressStatus = document.querySelector("#address-status");
  const editAddress = document.querySelector("#edit-address");
  const addressEditor = document.querySelector("#address-editor");
  let addressEdited = false;
  let addressEditing = false;
  let addressResult = null;
  let addressLoading = false;
  let addressVersion = 0;
  let location = null;
  let locationConfirmed = false;
  let locating = false;
  let saving = false;

  function updateReady() {
    reviewButton.disabled = !photos.main || pendingPhotos.size > 0 || !location || !locationConfirmed || locating || addressLoading || saving;
    confirmLocation.disabled = !location || locating || addressLoading || locationConfirmed || saving;
  }

  function storeCameraPhoto(kind, file) {
      const version = ++versions[kind];
      photos[kind] = null;
      document.querySelector(`#${kind}-preview-box`).hidden = true;
      updateReady();
      showError(errorBox, "");
      if (!file) return;
      if (!["image/jpeg", "image/png", "image/webp"].includes(file.type) || file.size > MAX_PHOTO_SIZE) {
        showError(errorBox, "This photo is too large. Retake it at a lower resolution (maximum 5 MB).");
        return;
      }
      pendingPhotos.add(kind);
      updateReady();
      const reader = new FileReader();
      reader.onload = () => {
        if (version !== versions[kind]) return;
        pendingPhotos.delete(kind);
        photos[kind] = reader.result;
        document.querySelector(`#${kind}-preview`).src = reader.result;
        document.querySelector(`#${kind}-preview-box`).hidden = false;
        updateReady();
      };
      reader.onerror = () => {
        if (version !== versions[kind]) return;
        pendingPhotos.delete(kind);
        updateReady();
        showError(errorBox, "The photo could not be read. Please retake it.");
      };
      reader.readAsDataURL(file);
  }

  const guideButton = document.querySelector("#toggle-condition-guide");
  const conditionGuide = document.querySelector("#condition-guide");
  guideButton.addEventListener("click", () => {
    conditionGuide.hidden = !conditionGuide.hidden;
    guideButton.setAttribute("aria-expanded", String(!conditionGuide.hidden));
    guideButton.textContent = conditionGuide.hidden ? "View condition photos" : "Hide condition photos";
  });

  // A camera photo becomes an ordinary File and uses the existing preview checks.
  const cameraPanel = document.querySelector("#camera-panel");
  const video = document.querySelector("#camera-video");
  const cameraError = document.querySelector("#camera-error");
  const takePhoto = document.querySelector("#take-photo");
  const openCamera = document.querySelector("#open-camera");
  const cameraTarget = document.querySelector("#camera-target");
  const shotPanel = document.querySelector("#camera-choices");
  const shotList = document.querySelector("#shot-list");
  const selectedShot = document.querySelector("#selected-shot");
  const anotherShot = document.querySelector("#another-shot");
  const shots = [];
  let selectedIndex = -1;
  const MAX_SHOTS = 6;

  function showShots() {
    shotPanel.hidden = shots.length === 0;
    cameraTarget.disabled = shots.length > 0 || Boolean(cameraStream);
    shotList.replaceChildren();
    if (!shots.length) {
      selectedShot.removeAttribute("src");
      return;
    }
    selectedShot.src = shots[selectedIndex].url;
    shots.forEach((shot, index) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "shot-choice";
      button.setAttribute("aria-label", `Select photo ${index + 1}`);
      button.setAttribute("aria-pressed", String(index === selectedIndex));
      const thumbnail = document.createElement("img");
      thumbnail.src = shot.url;
      thumbnail.alt = `Camera photo ${index + 1}`;
      button.append(thumbnail);
      button.addEventListener("click", () => {
        selectedIndex = index;
        showShots();
        shotList.children[index].focus();
      });
      shotList.append(button);
    });
    const purpose = cameraTarget.value === "close" ? "damage close-up" : "main photo";
    document.querySelector("#shot-status").textContent = `For ${purpose}: photo ${selectedIndex + 1} selected · ${shots.length} of ${MAX_SHOTS} shots`;
    anotherShot.disabled = shots.length >= MAX_SHOTS;
  }

  function clearShots() {
    shots.forEach(shot => URL.revokeObjectURL(shot.url));
    shots.length = 0;
    selectedIndex = -1;
    showShots();
  }

  function addShot(file) {
    if (shots.length >= MAX_SHOTS) {
      showError(cameraError, "You have 6 shots. Choose one, or retake a selected shot.");
      return;
    }
    if (!["image/jpeg", "image/png", "image/webp"].includes(file.type) || file.size > MAX_PHOTO_SIZE) {
      showError(cameraError, "Choose a JPEG, PNG or WebP photo no larger than 5 MB.");
      return;
    }
    shots.push({ file, url: URL.createObjectURL(file) });
    selectedIndex = shots.length - 1;
    showError(cameraError, "");
    showShots();
    document.querySelector("#use-shot").focus();
  }

  const cameraFacing = document.querySelector("#camera-facing");
  cameraFacing.addEventListener("change", () => {
    if (!cameraPanel.hidden) startCamera();
  });
  let cameraStream = null;
  let cameraVersion = 0;

  function stopCamera() {
    cameraVersion++;
    if (cameraStream) cameraStream.getTracks().forEach(track => track.stop());
    cameraStream = null;
    video.srcObject = null;
    cameraPanel.hidden = true;
    takePhoto.disabled = true;
    openCamera.disabled = false;
    cameraTarget.disabled = shots.length > 0;
  }

  async function startCamera() {
    stopCamera();
    const version = cameraVersion;
    if (shots.length >= MAX_SHOTS) {
      showError(cameraError, "You have 6 shots. Choose one, or retake a selected shot.");
      return;
    }
    showError(cameraError, "");
    if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia) {
      showError(cameraError, "Camera access requires HTTPS or localhost. Open the secure app link in Safari or Chrome on a device with a camera.");
      return;
    }
    openCamera.disabled = true;
    cameraTarget.disabled = true;
    cameraPanel.hidden = false;
    document.querySelector("#camera-status").textContent = "Starting camera… Allow access in your browser.";
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: cameraFacing.value } }, audio: false,
      });
      // Permission may finish after the user has already cancelled.
      if (version !== cameraVersion) {
        stream.getTracks().forEach(track => track.stop());
        return;
      }
      cameraStream = stream;
      video.srcObject = stream;
      await video.play();
      if (version !== cameraVersion) return;
      const facing = stream.getVideoTracks()[0].getSettings().facingMode;
      const cameraName = facing === "user" ? "Front camera" : facing === "environment" ? "Back camera" : "Device camera";
      const requested = cameraFacing.value === "user" ? "front" : "back";
      document.querySelector("#camera-status").textContent = `${cameraName} open · ${requested} requested. Frame the streetlight and base safely. Your device may provide only one camera.`;
      takePhoto.disabled = false;
    } catch (error) {
      if (version !== cameraVersion) return;
      stopCamera();
      const message = error.name === "NotAllowedError"
        ? "Camera permission was denied. Allow camera access in browser settings, then try again."
        : "Your camera could not open. Close other apps using it, check your device camera and try again.";
      showError(cameraError, message);
    }
  }
  openCamera.addEventListener("click", startCamera);

  takePhoto.addEventListener("click", () => {
    if (!video.videoWidth || !video.videoHeight) {
      showError(cameraError, "The camera is not ready yet. Please try again.");
      return;
    }
    takePhoto.disabled = true;
    const canvas = document.createElement("canvas");
    const scale = Math.min(1, 2048 / Math.max(video.videoWidth, video.videoHeight));
    canvas.width = Math.round(video.videoWidth * scale);
    canvas.height = Math.round(video.videoHeight * scale);
    canvas.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);
    const version = cameraVersion;
    canvas.toBlob(blob => {
      if (version !== cameraVersion) return;
      if (!blob) {
        showError(cameraError, "Could not take the photo. Please try again.");
        takePhoto.disabled = false;
        return;
      }
      addShot(new File([blob], "streetlight-camera.jpg", { type: "image/jpeg" }));
      showError(cameraError, "");
      stopCamera();
    }, "image/jpeg", 0.88);
  });

  document.querySelector("#close-camera").addEventListener("click", stopCamera);
  document.querySelector("#use-shot").addEventListener("click", () => {
    if (!shots[selectedIndex]) return;
    const kind = cameraTarget.value;
    storeCameraPhoto(kind, shots[selectedIndex].file);
    stopCamera();
    clearShots();
    document.querySelector(kind === "main" ? "#replace-main" : "#capture-close").focus();
  });
  anotherShot.addEventListener("click", () => openCamera.click());
  document.querySelector("#retake-shot").addEventListener("click", () => {
    if (!shots[selectedIndex]) return;
    stopCamera();
    URL.revokeObjectURL(shots[selectedIndex].url);
    shots.splice(selectedIndex, 1);
    selectedIndex = shots.length - 1;
    showShots();
    openCamera.click();
  });
  document.querySelector("#discard-shots").addEventListener("click", () => {
    stopCamera();
    clearShots();
    showError(cameraError, "");
    openCamera.focus();
  });
  window.addEventListener("pagehide", () => { stopCamera(); clearShots(); });
  function captureFor(kind) {
    if (shots.length) {
      showError(cameraError, "Use or discard your current camera shots before switching photo type.");
      shotPanel.scrollIntoView({ block: "center" });
      return;
    }
    stopCamera();
    cameraTarget.value = kind;
    openCamera.scrollIntoView({ block: "center" });
    startCamera();
  }
  document.querySelector("#replace-main").addEventListener("click", () => captureFor("main"));
  document.querySelector("#capture-close").addEventListener("click", () => captureFor("close"));
  document.querySelector("#remove-close").addEventListener("click", () => {
    versions.close++;
    pendingPhotos.delete("close");
    photos.close = null;
    document.querySelector("#close-preview-box").hidden = true;
    updateReady();
  });

  // Capture one device reading; confirmation never edits the coordinates.
  function captureLocation() {
    location = null;
    locationConfirmed = false;
    addressVersion++;
    addressResult = null;
    addressLoading = false;
    findAddress.disabled = true;
    findAddress.hidden = true;
    addressStatus.textContent = "Capture your device position first.";
    document.querySelector("#address-result").hidden = true;
    locating = true;
    confirmLocation.disabled = true;
    confirmLocation.textContent = "Confirm Your Location";
    editAddress.disabled = true;
    addressEditor.hidden = true;
    addressEditing = false;
    addressEdited = false;
    confirmation.textContent = "Waiting for a fresh location. Confirm the new reading before continuing.";
    confirmation.classList.remove("confirmed");
    coordinates.textContent = "Waiting for a new device reading.";
    status.textContent = "Finding your current position… Allow location access in your browser.";
    mapWaiting.hidden = false;
    mapWaiting.textContent = "Finding your device position…";
    // Remove the old marker so a failed refresh cannot look like a new reading.
    if (marker) { marker.remove(); accuracyCircle.remove(); marker = null; accuracyCircle = null; }
    document.querySelector("#refresh-location").disabled = true;
    showError(errorBox, "");
    updateReady();
    function failed(error) {
      locating = false;
      const reasons = { 1: "Location permission was denied. Allow it in browser settings, then press Refresh Location.",
        2: "Your device could not find its position. Try Refresh Location from a safe place with better reception.",
        3: "The location request timed out. Please try Refresh Location." };
      status.textContent = reasons[error.code] || "Location is unavailable. Open the app over HTTPS or localhost in a supported browser.";
      mapWaiting.textContent = "No current position available. Allow location access and try again.";
      document.querySelector("#refresh-location").disabled = false;
      updateReady();
    }
    if (!navigator.geolocation || !window.isSecureContext) { failed({ code: 0 }); return; }
    navigator.geolocation.getCurrentPosition((position) => {
      const values = position.coords;
      if (![values.latitude, values.longitude, values.accuracy, position.timestamp].every(Number.isFinite) || values.accuracy <= 0) {
        failed({ code: 2 }); return;
      }
      location = { latitude: values.latitude, longitude: values.longitude,
        accuracy: values.accuracy, captured_at: position.timestamp };
      locating = false;
      status.textContent = `Position found · device precision about ${Math.round(location.accuracy)} metres. A smaller number means a more precise reading.`;
      coordinates.textContent = `Latitude ${location.latitude.toFixed(6)} · Longitude ${location.longitude.toFixed(6)} · captured ${new Date(location.captured_at).toLocaleTimeString()}`;
      confirmation.textContent = "Check the address and map marker, edit the address if needed, then press Confirm Your Location.";
      document.querySelector("#refresh-location").disabled = false;
      confirmLocation.disabled = false;
      editAddress.disabled = false;
      findAddress.disabled = false;
      addressStatus.textContent = "Finding the street, city, state and postal code…";
      mapWaiting.hidden = true;
      showMap(location);
      lookupAddress();
      updateReady();
    }, failed, { enableHighAccuracy: true, maximumAge: 0, timeout: 20000 });
  }
  document.querySelector("#refresh-location").addEventListener("click", captureLocation);
  confirmLocation.addEventListener("click", () => {
    if (!location || locating || addressLoading) return;
    if (Date.now() - location.captured_at > LOCATION_LIFETIME) {
      captureLocation();
      return;
    }
    if (addressEditing) {
      const fields = readEditedAddress();
      if (!fields.street && !fields.city) {
        showError(errorBox, "Enter at least a street or city, or refresh the device position to discard the edit.");
        return;
      }
      addressResult = { ...(addressResult || {}), ...fields, label: formatAddress(fields) };
      addressEdited = true;
      addressEditing = false;
      addressEditor.hidden = true;
      renderAddress();
    }
    locationConfirmed = true;
    addressStatus.textContent = addressResult ? "Address confirmed for this report." : "No address available. Device position confirmed.";
    confirmLocation.disabled = true;
    confirmLocation.textContent = "Location Confirmed ✓";
    confirmation.textContent = "Confirmed for review. Refresh your position if you move.";
    confirmation.classList.add("confirmed");
    showError(errorBox, "");
    updateReady();
  });
  function formatAddress(values) {
    return [values.street, values.city, [values.state, values.postcode].filter(Boolean).join(" ")].filter(Boolean).join(", ") || values.label || "Address unavailable";
  }

  function renderAddress() {
    document.querySelector("#address-label").textContent = formatAddress(addressResult);
    const list = document.querySelector("#address-fields");
    list.replaceChildren();
    for (const [key, label] of [["street", "Street"], ["city", "City / town"], ["state", "State / region"], ["postcode", "ZIP / postal code"]]) {
      const row = document.createElement("div");
      const term = document.createElement("dt");
      const value = document.createElement("dd");
      term.textContent = label;
      value.textContent = addressResult[key] || "Not available";
      row.append(term, value);
      list.append(row);
    }
    document.querySelector("#address-origin").textContent = addressEdited ? "Address corrected by reporter; device coordinates unchanged." : "Nearby address suggested by OpenStreetMap. Please check it.";
    document.querySelector("#address-result").hidden = false;
    if (marker) {
      const popup = document.createElement("p");
      popup.textContent = formatAddress(addressResult);
      marker.setPopupContent(popup).openPopup();
    }
  }

  function readEditedAddress() {
    return Object.fromEntries(["street", "city", "state", "postcode"].map(key => [key, document.querySelector(`#edit-${key}`).value.trim()]));
  }

  editAddress.addEventListener("click", () => {
    // An explicit edit supersedes an in-flight provider response.
    addressVersion++;
    addressLoading = false;
    addressEditing = true;
    locationConfirmed = false;
    addressEditor.hidden = false;
    for (const key of ["street", "city", "state", "postcode"]) {
      document.querySelector(`#edit-${key}`).value = addressResult?.[key] || "";
    }
    confirmLocation.textContent = "Confirm Your Location";
    confirmation.textContent = "Edit the address text, then confirm again. The device position stays unchanged.";
    confirmation.classList.remove("confirmed");
    findAddress.hidden = true;
    addressStatus.textContent = "Editing address. Your correction will be labeled as reporter-provided.";
    updateReady();
    document.querySelector("#edit-street").focus();
  });

  async function lookupAddress() {
    if (!location || locating || addressLoading) return;
    if (Date.now() - location.captured_at > LOCATION_LIFETIME) {
      addressStatus.textContent = "This reading expired. Refresh Location before looking up its address.";
      return;
    }
    const version = ++addressVersion;
    addressLoading = true;
    findAddress.disabled = true;
    findAddress.hidden = true;
    locationConfirmed = false;
    confirmLocation.textContent = "Confirm Your Location";
    confirmation.classList.remove("confirmed");
    addressStatus.textContent = "Looking up the nearby address…";
    updateReady();
    try {
      const result = await sendJSON("/api/address", location);
      if (version !== addressVersion) return;
      addressResult = result;
      addressResult.label = formatAddress(result);
      renderAddress();
      addressStatus.textContent = "Address found. Check it below, edit if needed, then confirm your location.";
    } catch (error) {
      if (version !== addressVersion) return;
      addressStatus.textContent = `${error.message} You can still save confirmed coordinates without an address.`;
    } finally {
      if (version === addressVersion) {
        addressLoading = false;
        findAddress.disabled = false;
        findAddress.hidden = Boolean(addressResult);
        updateReady();
      }
    }
  }
  findAddress.addEventListener("click", lookupAddress);
  captureLocation();

  function locationIsFresh() {
    if (!location || !locationConfirmed || Date.now() - location.captured_at > LOCATION_LIFETIME) {
      locationConfirmed = false;
      updateReady();
      confirmation.textContent = "A fresh, confirmed location is required. Refresh the device position and press Confirm Your Location.";
      confirmation.classList.remove("confirmed");
      showError(errorBox, "Refresh and confirm your device location before continuing.");
      return false;
    }
    return true;
  }

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    if (addressLoading || !form.reportValidity() || !photos.main || !locationIsFresh()) return;
    stopCamera();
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
      `Condition: ${form.querySelector("input[name=condition]:checked").value}`,
      `Notes: ${document.querySelector("#notes").value || "No notes added."}`,
      `Report address: ${addressResult ? formatAddress(addressResult) : "Address unavailable. Confirmed device coordinates will be saved."}`,
      `Address source: ${addressEdited ? "Reporter-corrected address" : addressResult ? "OpenStreetMap nearby address" : "No address available"}`,
      `Device coordinates: ${location.latitude.toFixed(6)}, ${location.longitude.toFixed(6)}`,
      `Device precision: about ${Math.round(location.accuracy)} metres (smaller means more precise)`,
      `Location captured: ${new Date(location.captured_at).toLocaleString()}`,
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
        condition: form.querySelector("input[name=condition]:checked").value,
        notes: document.querySelector("#notes").value,
        main_photo: photos.main,
        close_photo: photos.close,
        address_lookup_id: addressResult ? addressResult.lookup_id : null,
        address_correction: addressEdited ? { street: addressResult.street, city: addressResult.city, state: addressResult.state, postcode: addressResult.postcode } : null,
        location_confirmed: locationConfirmed,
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
  if (marker) {
    const popup = document.createElement("p");
    popup.textContent = document.querySelector(".address-label").textContent;
    marker.setPopupContent(popup);
  }
  document.querySelector("#saved-location-time").textContent = `Captured ${new Date(Number(element.dataset.captured)).toLocaleString()}`;
}
