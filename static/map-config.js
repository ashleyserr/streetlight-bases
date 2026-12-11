// Change the tile URL, attribution and zoom together when changing providers.
// Public OSM tiles require policy compliance; they are not an unlimited service.
const MAP_CONFIG = Object.freeze({
  tileUrl: "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
  maxZoom: 19,
  attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
});
