# Offline Skate Map PWA — Implementation Checklist

## Product scope

- Frontend-only implementation; no backend, accounts, or cloud sync.
- Persist user-created skate spots in the current browser/device using IndexedDB.
- Keep predefined sample spots separate and visually distinct; samples are read-only and never stored as user records.
- Support user spot creation, editing, and deletion.
- Make the app shell and saved spots usable offline. The CARTO basemap is allowed to be unavailable offline in the first release.
- When map tiles/styles are unavailable, users can still view and manage saved spots. They can add a spot using GPS or manually entered coordinates.
- Favorites, import/export, and offline map-tile downloads are deferred.
- Tell users that browser-local data is not encrypted or synced, and may be removed when browser/site data is cleared.

## Phase 0 — Baseline and working agreements

- [x] Run the existing frontend type-check and production build; record or fix baseline failures before feature work.
- [x] Confirm the frontend working directory and Node version meet the requirements in `frontend/package.json`.
- [x] Agree on the initial spot fields: stable ID, name, type, latitude, longitude, optional description, and source (`sample` or `user`).
- [x] Agree on canonical spot types and labels, replacing the current mismatch between sample values and form options.
- [x] Decide duplicate behavior for spots within the current 100 m radius: warning, confirmation, or blocking. Ensure UI/comments consistently state the chosen distance.
- [x] Inspect existing public icons for dimensions, appearance, and suitability as installable app icons.

### Phase 0 baseline results

- Node is `v23.7.0`, which satisfies the configured `^20.19.0 || >=22.12.0` requirement.
- The initial `npm run type-check` failed because TypeScript could not resolve a declaration for `./App.vue` imported by `src/main.ts`; adding a Vue SFC declaration in `frontend/env.d.ts` resolved it.
- `npm run build` now passes type-checking and production compilation. Vite still warns that the generated JavaScript bundle is larger than 500 kB after minification; consider code-splitting during UI refactoring.
- `public/skate-icon.png` is 200×200; `public/favicon.ico` contains one 32×32 icon. They are existing favicon assets, but should not be assumed to meet final PWA icon/maskable requirements without redesign or further asset validation.

### Confirmed product decisions

- User spot fields: required name, type, and location; optional description/notes. Coordinates may come from map click, GPS, or manual entry.
- Canonical types: Street, Skatepark, Flatland, and Hill (store normalized stable values, display these labels).
- Nearby spots within 100 m: warn the user but allow saving another spot after confirmation.
- Sample mappings: Southbank Skatepark → Skatepark; Under-Bridge Ledge → Street; Bay Sixty 6 → Skatepark.
- Use the existing skate icon as the starting point for app icon assets; verify and adapt it for PWA requirements.

## Phase 1 — Spot model, validation, and ownership

- [x] Add a typed spot model and canonical type definitions in a dedicated frontend module.
- [x] Represent sample and user spots distinctly, and define helpers for validating names and coordinates.
- [x] Move predefined sample spots into a dedicated seed/fixture module; keep them immutable and out of user persistence.
- [x] Normalize the sample spot types to the agreed type set.
- [x] Define stable ID generation for user spots (avoid relying on display names or timestamps alone).
- [x] Define and implement the duplicate-distance helper; warn and require confirmation, but allow saving, for spots within 100 m.
- [x] Remove or clearly disable the mock favorites UI/state so it does not imply persistence that is not implemented.
- [x] Convert affected Vue components/modules to TypeScript as needed and ensure the existing type-check still passes.

## Phase 2 — IndexedDB persistence and offline spot management

### Local repository

- [ ] Add a typed repository interface for listing, creating, updating, and deleting user spots.
- [ ] Implement the repository using IndexedDB, with a database name, object store, and explicit schema version.
- [ ] Add database upgrade handling so future schema changes can be applied safely.
- [ ] Keep repository operations asynchronous and isolate IndexedDB details from Vue components.
- [ ] Handle database open, read, write, and quota failures with actionable UI feedback.
- [ ] Do not persist predefined samples; combine them with repository records only for display.

### Application integration

- [ ] Load user spots when the application starts and expose loading/error state.
- [ ] Replace the in-memory-only save behavior with validated repository writes.
- [ ] Bind the spot type selector and ensure the submitted type is the selected type; include optional description/notes.
- [ ] Add edit behavior for user-created spots and persist updates.
- [ ] Add delete behavior for user-created spots and persist deletion; prevent edits/deletes of samples.
- [ ] Keep Vue state and map markers synchronized after create, update, and delete.
- [ ] Clear/initialize form fields consistently when opening, saving, cancelling, or editing.
- [ ] Ensure a user-created spot survives a full page reload.

### Offline access when the basemap is unavailable

- [ ] Add a spot list or equivalent view that does not depend on MapLibre rendering.
- [ ] Ensure the list and spot details remain accessible when the CARTO style fails or the browser is offline.
- [ ] Keep saved spots viewable, editable, and deletable without a basemap.
- [ ] Support adding a spot offline by obtaining GPS coordinates when permitted.
- [ ] Provide manual latitude/longitude entry when GPS is unavailable or permission is denied.
- [ ] Keep map-click coordinate selection as the convenient online add flow.
- [ ] Show loading, empty, offline, and storage-error states in the local spot UI.
- [ ] Display a clear note that spot data is stored only in this browser/device and can be cleared with site data.

## Phase 3 — Map/UI refactor and mobile-first redesign

### Component boundaries

- [ ] Refactor the current `Map.vue` responsibilities into focused map rendering, spot data/state, and UI components/modules.
- [ ] Keep the map component responsible for MapLibre creation, controls, click events, marker rendering, and cleanup.
- [ ] Keep persistence and spot operations in the repository/domain layer, not in MapLibre event handlers.
- [ ] Add focused UI components for the spot list, spot details, add/edit form, and app status as appropriate.
- [ ] Let the root app coordinate map/list visibility and shared online/offline state without introducing a router or global state library unless needed.

### Interface and accessibility

- [ ] Create visually distinct markers/labels for predefined samples and personal spots.
- [ ] Redesign spot details as a mobile-friendly panel or bottom sheet with clear close/edit/delete actions.
- [ ] Simplify map controls and remove overlays that compete with the map.
- [ ] Define a consistent set of colors, spacing, typography, shadows, and button states.
- [ ] Improve touch target sizes and account for mobile safe areas and viewport behavior.
- [ ] Ensure only the intended panel (details, add, or edit) is open at a time.
- [ ] Use semantic forms, explicitly associated labels, validation messages, and submit behavior.
- [ ] Provide keyboard navigation, visible focus states, accessible button names, and non-color-only sample/personal distinctions.
- [ ] Remove the Google Fonts runtime import or bundle a suitably licensed font so the app UI does not require a font network request.
- [ ] Keep the current DOM marker approach initially; defer GeoJSON layers/clustering until scale or filtering requires them.
- [ ] Add a MapLibre style/load error presentation with a clear path to the local spot list.

## Phase 4 — PWA installability and app-shell offline behavior

### PWA configuration and assets

- [ ] Check compatibility of the chosen Vite PWA/Workbox integration with the project's Vite version before installing/configuring it.
- [ ] Add the PWA tooling as a frontend dependency and configure it in `vite.config.ts`.
- [ ] Create a web app manifest with app name, short name, start URL, standalone display mode, and theme/background colors.
- [ ] Create/verify installable icon sizes and maskable icon support; use suitable project-owned assets.
- [ ] Update `index.html` with language, description, theme color, and manifest metadata.
- [ ] Register the service worker in the intended production flow and ensure development behavior is appropriate.

### Caching and offline status

- [ ] Precache the built app shell and required local static assets.
- [ ] Define cache naming/versioning and update behavior to prevent stale app assets from persisting indefinitely.
- [ ] Add online/offline status messaging; use it as a connectivity hint, not as proof that the basemap loaded.
- [ ] Add an update-available notice and a deliberate way to activate a new app version.
- [ ] Confirm a first online visit installs the service worker and a subsequent cold offline launch serves the app shell.
- [ ] Ensure IndexedDB-backed spots load and remain manageable offline after a cold launch.
- [ ] State explicitly that CARTO basemap styles/tiles may be unavailable offline.
- [ ] Do not broadly cache third-party map tiles or implement offline region downloads in this release.
- [ ] Confirm deployment uses HTTPS, as required for service workers and mobile geolocation outside localhost.

## Phase 5 — Tests, verification, and release readiness

### Automated checks

- [ ] Add a test runner and Vue-friendly test utilities compatible with the current Vite/Vue stack.
- [ ] Test spot name/type/coordinate validation and stable ID creation.
- [ ] Test predefined/user separation and that predefined spots cannot be modified or deleted.
- [ ] Test repository create, list, update, and delete behavior.
- [ ] Test persistence across reload/repository re-open.
- [ ] Test database schema upgrade behavior.
- [ ] Test duplicate detection and the selected warning/blocking policy.
- [ ] Test UI behavior for loading, empty, validation, storage failure, offline, and map-style failure states.
- [ ] Run frontend type-check and production build; resolve introduced errors.

### Manual device/browser checks

- [ ] Install and launch on iOS Safari and Android Chrome.
- [ ] Verify app shell launch after the app has been opened online once and the device is then offline.
- [ ] Verify saved spots load offline and remain viewable/editable/deletable.
- [ ] Verify offline add by GPS, GPS permission denied, unavailable GPS, and manual coordinate entry.
- [ ] Verify online map-click add flow and marker/details synchronization after create, edit, and delete.
- [ ] Verify map style/tile failure messaging and access to the spot list.
- [ ] Verify service-worker update messaging and that updated assets take effect.
- [ ] Check responsive layout, mobile safe areas, touch targets, keyboard navigation, and screen-reader labels.
- [ ] Check browser storage failure/quota behavior and the local-only data disclosure.

## Deferred / explicitly out of scope

- [ ] Backend integration, user accounts, cloud storage, or cross-device sync.
- [ ] Offline map tile caching, downloadable regions, or a self-hosted basemap.
- [ ] Favorites, import/export, sharing, routing/directions, advanced search/filtering, and clustering.
