<template>
    <div class="map-wrap">
        <div ref="mapContainer" class="map"></div>

        <div v-if="selectedSpot" class="spot-card">
            <div class="spot-header">
                <h3>🛹 {{ selectedSpot.name }}</h3>

            </div>

              <p><strong>Type:</strong> {{ SPOT_TYPE_LABELS[selectedSpot.type] }}</p>
            <button class="directions-btn" @click="showDirectionsToast">🧭 Directions</button>
              <button
                v-if="pendingSpotCoords"
                class="add-nearby-btn"
                @click="continueAddingSpot"
              >
                Add a new spot at my selected location
              </button>
            <button class="close-btn" @click="selectedSpot = null">Close Details</button>
        </div>

            <div v-if="pendingSpotCoords && !selectedSpot" class="add-spot-form">
            <h3>Save spot?</h3>
            <p class="coords-display">Lat: {{ pendingSpotCoords.lat.toFixed(4) }}, Lng: {{ pendingSpotCoords.lng.toFixed(4) }}</p>
            
            <label>Name</label>
            <input type="text" placeholder="e.g., Marble 3-Stair" v-model="pendingSpotName" />

            <label>Type</label>
            <select v-model="pendingSpotType">
                <option value="street">Street Spot</option>
                <option value="skatepark">Skatepark</option>
                <option value="flatland">Flatland</option>
                <option value="hill">Hill</option>
            </select>

            <div class="form-actions">
                <button class="save-btn" @click="mockSaveSpot">Save</button>
                <button class="cancel-btn" @click="cancelAddSpot">Cancel</button>
            </div>
        </div>

        <div v-if="toast.visible" class="toast" :class="toast.type" role="status" aria-live="polite">
          <span>{{ toast.message }}</span>
          <button
            v-if="toast.actionSpot"
            class="toast-action"
            @click="openNearbySpotDetails"
          >
            {{ toast.actionSpot.name }}
          </button>
        </div>
    </div>
</template>

<script setup lang="ts">
import { ref, shallowRef, onMounted, onUnmounted } from "vue";
import maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import { SAMPLE_SPOTS } from "@/data/sampleSpots";
import {
  calculateDistanceKm,
  createUserSpotId,
  findNearbySpot as findNearby,
  NEARBY_RADIUS_KM,
  NEARBY_SUGGESTION_RADIUS_KM,
  SPOT_DETAILS_RADIUS_KM,
  SPOT_TYPE_LABELS,
  validateSpotDraft,
  type Spot,
  type SpotType,
  type UserSpot,
} from "@/domain/spots";

// DOM element reference
const mapContainer = ref<HTMLElement | null>(null);
const mapInstance = shallowRef<InstanceType<typeof maplibregl.Map> | null>(null);
const selectedSpot = ref<Spot | null>(null);

// new spot reference
const pendingSpotCoords = ref<{ lng: number; lat: number } | null>(null);
const pendingSpotName = ref("");
const pendingSpotType = ref<SpotType>("street");
let previewMarker: InstanceType<typeof maplibregl.Marker> | null = null;

// Toast notification state
const toast = ref({
    visible: false,
    message: '',
  type: 'info',
  actionSpot: null as Spot | null,
});
let toastTimeout: ReturnType<typeof setTimeout> | undefined;

// Function to show toast notification
const showToast = (message: string, type = 'info', duration = 3000) => {
  if (toastTimeout) clearTimeout(toastTimeout);
  toast.value = { visible: true, message, type, actionSpot: null };
  toastTimeout = setTimeout(() => {
        toast.value.visible = false;
    }, duration);
};

const showNearbySpotToast = (spot: Spot, distanceMeters: number) => {
  if (toastTimeout) clearTimeout(toastTimeout);
  toast.value = {
    visible: true,
    message: `Existing spot ${distanceMeters} m away. View its details:`,
    type: 'info',
    actionSpot: spot,
  };
  toastTimeout = setTimeout(() => {
    toast.value.visible = false;
  }, 7000);
};

const openNearbySpotDetails = () => {
  if (!toast.value.actionSpot) return;
  selectedSpot.value = toast.value.actionSpot;
  toast.value.visible = false;
};

const continueAddingSpot = () => {
  selectedSpot.value = null;
};

const showSpotDetails = (spot: Spot) => {
  if (toastTimeout) clearTimeout(toastTimeout);
  selectedSpot.value = spot;
  pendingSpotCoords.value = null;
  pendingSpotName.value = "";
  pendingSpotType.value = "street";
  if (previewMarker) {
    previewMarker.remove();
    previewMarker = null;
  }
  toast.value.visible = false;
};

// Show toast for directions feature (coming soon)
const showDirectionsToast = () => {
    showToast('In-app navigation coming soon!', 'info');
};

// Temporary in-memory list; user spots move to IndexedDB in Phase 2.
const mockSpots = ref<Spot[]>([...SAMPLE_SPOTS]);

const findNearbySpot = (lat: number, lng: number, radiusKm = NEARBY_RADIUS_KM) =>
  findNearby(mockSpots.value, lat, lng, radiusKm);

// function to cancel adding new spot - clear pending marker and reset state
const cancelAddSpot = () => {
  pendingSpotCoords.value = null;
  pendingSpotName.value = "";
  pendingSpotType.value = "street";
    if (previewMarker) {
        previewMarker.remove();
        previewMarker = null;
    }
}

// mock function save spot
// TODO: replace with API call -> saveNewSpot(pendingSpotCoords.value, formData)
const mockSaveSpot = () => {
  if (!pendingSpotCoords.value) return;

  const draft = {
    name: pendingSpotName.value,
    type: pendingSpotType.value,
    lat: pendingSpotCoords.value.lat,
    lng: pendingSpotCoords.value.lng,
  };
  const validationErrors = validateSpotDraft(draft);
  if (validationErrors.length > 0) {
    showToast(validationErrors[0] ?? "Please check the spot details.", "info");
    return;
  }

  const nearbySpot = findNearbySpot(draft.lat, draft.lng);
  if (nearbySpot && !window.confirm(
    `“${nearbySpot.name}” is within ${Math.round(NEARBY_RADIUS_KM * 1000)} m. Save another spot here?`,
  )) {
    return;
  }

  const newSpot: UserSpot = {
    id: createUserSpotId(),
    ...draft,
    name: draft.name.trim(),
    description: "",
    source: "user",
  };

    mockSpots.value.push(newSpot);

  const el = document.createElement('div');
    el.className = "custom-marker";
    el.innerHTML = "📍";
    el.style.fontSize = '24px';
    el.style.cursor = "pointer";
    el.addEventListener('click', (event) => {
      event.stopPropagation();
        showSpotDetails(newSpot);
    });

    if (mapInstance.value) {
      new maplibregl.Marker({ element: el })
        .setLngLat([newSpot.lng, newSpot.lat])
        .addTo(mapInstance.value);
    }

    cancelAddSpot();
}

onMounted(() => {
  if (!mapContainer.value) return;

    // Initialize the MapLibre Map
  const map = new maplibregl.Map({
        container: mapContainer.value,
        style: 'https://basemaps.cartocdn.com/gl/positron-gl-style/style.json', // CartoDB positron style
        center: [-0.1278, 51.5074], // [lng, lat] Defaulting to London area
        zoom: 12,
    });
    mapInstance.value = map;

    // Add standard navigation controls (zoom/rotate buttons)
    map.addControl(
        new maplibregl.NavigationControl(),
        "top-right",
    );
    // Add Geolocation control to track and center on the user's phone GPS
    map.addControl(
    new maplibregl.GeolocateControl({
        positionOptions: {
        enableHighAccuracy: true
        },
        trackUserLocation: true,
        showUserLocation: true
    }),
    'top-right'
    );

    // Loop through mock spots and drop HTML markers on the canvas
    mockSpots.value.forEach((spot) => {
        // Create a custom HTML element for the marker wrapper
        const el = document.createElement("div");
        el.className = "custom-marker";
        el.innerHTML = "📍";
        el.style.fontSize = "24px";
        el.style.cursor = "pointer";

        // Listen to clicks on the marker to update Vue state
        el.addEventListener("click", (event) => {
          event.stopPropagation();
          showSpotDetails(spot);
        });

        // Instantiate and anchor the marker to the map instance
        new maplibregl.Marker({ element: el })
            .setLngLat([spot.lng, spot.lat])
          .addTo(map);
    });

    // Capture long presses / clicks on the empty map to register new coordinates
    map.on("click", (e) => {
      if (toastTimeout) clearTimeout(toastTimeout);
      toast.value.visible = false;
      toast.value.actionSpot = null;
        console.log(
            `Map clicked at: Lng: ${e.lngLat.lng}, Lat: ${e.lngLat.lat}`,
        );

        const { lng, lat } = e.lngLat;
        
        // Check for nearby existing spot
        const nearbySpot = findNearbySpot(lat, lng, NEARBY_SUGGESTION_RADIUS_KM);
        const distanceKm = nearbySpot
            ? calculateDistanceKm(lat, lng, nearbySpot.lat, nearbySpot.lng)
            : Infinity;

        if (previewMarker) {
            previewMarker.remove();
            previewMarker = null;
        }

        if (nearbySpot && distanceKm <= SPOT_DETAILS_RADIUS_KM) {
            showSpotDetails(nearbySpot);
            return;
        }

        selectedSpot.value = null;
        pendingSpotCoords.value = { lng, lat };
        pendingSpotName.value = "";
        pendingSpotType.value = "street";
        previewMarker = new maplibregl.Marker({ color: '#f4757d' })
            .setLngLat([lng, lat])
            .addTo(map);

        if (nearbySpot && distanceKm <= NEARBY_SUGGESTION_RADIUS_KM) {
            showNearbySpotToast(nearbySpot, Math.round(distanceKm * 1000));
        }
    });
});

// Clean up map resources on component unmount to prevent memory leaks
onUnmounted(() => {
  if (toastTimeout) clearTimeout(toastTimeout);
    if (mapInstance.value) {
        mapInstance.value.remove();
    }
});
</script>

<style scoped>
@import url('https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700&display=swap');

:root {
  box-sizing: border-box;
}

*, *::before, *::after {
  box-sizing: inherit;
}

.map-wrap {
    position: relative;
    width: 100vw;
    height: 100vh;
    font-family: 'Roboto', 'Helvetica Neue', Arial, sans-serif;
    color: #1f2937;
}

.map {
    position: absolute;
    width: 100%;
    height: 100%;
}

/* UI Overlay Card Styling */
.spot-card {
    position: absolute;
    bottom: 20px;
    left: 50%;
    transform: translateX(-50%);
    background: white;
    padding: 18px;
    border-radius: 16px;
    box-shadow: 0 6px 24px rgba(0, 0, 0, 0.18);
    z-index: 10;
    width: min(94vw, 360px);
    max-width: 360px;
    color: #1f2937;
    box-sizing: border-box;
    display: flex;
    flex-direction: column;
    gap: 12px;
}

.spot-card h3 {
    margin: 0;
    font-size: 1.1rem;
    line-height: 1.25;
    flex: 1;
    min-width: 0;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}

.spot-card button {
    padding: 10px 12px;
    background: #2563eb;
    color: white;
    border: none;
    border-radius: 10px;
    cursor: pointer;
    transition: background-color 0.2s ease;
    font-weight: 600;
    box-sizing: border-box;
}

.spot-card button:hover {
    background: #1d4ed8;
}

.add-spot-form {
  font-family: inherit;
  position: absolute;
  top: 20px;
  left: 50%;
  transform: translateX(-50%);
  background: white;
  padding: 20px;
  border-radius: 16px;
  box-shadow: 0 6px 24px rgba(0,0,0,0.15);
  z-index: 10;
  width: min(94vw, 360px);
  max-height: 85vh;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 12px;
  box-sizing: border-box;
}

.spot-header {
  display: flex;
  align-items: center;
  gap: 10px;
  box-sizing: border-box;
}

.spot-header h3 {
  margin: 0;
  font-size: 1rem;
}

.close-btn {
  width: 100%;
  padding: 10px 12px;
  background: #0d2854;
  color: white;
  border: none;
  border-radius: 10px;
  cursor: pointer;
  font-weight: 700;
  transition: background-color 0.2s ease;
  box-sizing: border-box;
}
.close-btn:hover {
  background: #2563eb;
}

.add-nearby-btn {
  width: 100%;
  padding: 10px 12px;
  background: #e0f2fe;
  color: #075985;
  border: 1px solid #7dd3fc;
  border-radius: 10px;
  cursor: pointer;
  font-weight: 700;
  box-sizing: border-box;
}

.add-nearby-btn:hover {
  background: #bae6fd;
}

.directions-btn {
  width: 100%;
  padding: 10px 12px;
  background: #06b6d4;
  color: white;
  border: none;
  border-radius: 10px;
  cursor: pointer;
  font-weight: 600;
  transition: background-color 0.2s ease;
  box-sizing: border-box;
}

.directions-btn:hover {
  background: #0891b2;
}

.coords-display {
  font-size: 0.9rem;
  color: #555;
  margin: 0 0 8px 0;
}

input, select {
  padding: 12px 10px;
  border: 1px solid #d1d5db;
  border-radius: 12px;
  font: inherit;
  outline: none;
  width: 100%;
  box-sizing: border-box;
}

input:focus,
select:focus {
  border-color: #60a5fa;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.14);
}

.form-actions {
  display: flex;
  gap: 10px;
  margin-top: 8px;
}

.save-btn {
  flex: 2;
  background: #22c55e;
  color: white;
  border: none;
  padding: 12px 14px;
  border-radius: 10px;
  cursor: pointer;
  font-weight: 700;
  box-sizing: border-box;
  transition: background-color 0.2s ease;
}

.save-btn:hover {
  background: #16a34a;
}

.cancel-btn {
  flex: 1;
  background: #f1f5f9;
  color: #334155;
  border: none;
  padding: 12px 14px;
  border-radius: 10px;
  cursor: pointer;
  box-sizing: border-box;
  transition: background-color 0.2s ease;
}

.cancel-btn:hover {
  background: #e2e8f0;
}

/* Toast notification */
.toast {
  position: fixed;
  bottom: 24px;
  left: 50%;
  transform: translateX(-50%);
  padding: 14px 20px;
  border-radius: 12px;
  background: #1f2937;
  color: white;
  font-size: 0.95rem;
  font-weight: 500;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.25);
  z-index: 20;
  max-width: 90vw;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  animation: slideUp 0.3s ease;
}

.toast-action {
  padding: 4px 2px;
  border: 0;
  background: transparent;
  color: inherit;
  font: inherit;
  font-weight: 700;
  text-decoration: underline;
  text-underline-offset: 3px;
  cursor: pointer;
}

.toast-action:focus-visible {
  outline: 2px solid currentColor;
  outline-offset: 3px;
  border-radius: 3px;
}

@keyframes slideUp {
  from {
    opacity: 0;
    transform: translateX(-50%) translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateX(-50%) translateY(0);
  }
}

.toast.info {
  background: #3b82f6;
  color: white;
}

@media (max-width: 500px) {
  .spot-card,
  .add-spot-form {
    width: calc(100vw - 24px);
    left: 50%;
    transform: translateX(-50%);
    padding: 14px;
    border-radius: 12px;
  }

  .spot-card {
    bottom: 12px;
    gap: 10px;
  }

  .add-spot-form {
    top: 12px;
    max-height: calc(100vh - 24px);
    max-height: 90vh;
  }

  .spot-header {
    gap: 8px;
  }

  .spot-header h3 {
    font-size: 0.95rem;
  }

  .spot-card button,
  .add-nearby-btn,
  .close-btn,
  .save-btn,
  .cancel-btn {
    padding: 10px 12px;
  }

  input, select {
    padding: 10px 8px;
    font-size: 16px;
  }
}
</style>
