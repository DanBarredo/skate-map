export const SPOT_TYPES = ["street", "skatepark", "flatland", "hill"] as const;

export type SpotType = (typeof SPOT_TYPES)[number];
export type SpotSource = "sample" | "user";

interface SpotFields {
  readonly id: string;
  readonly name: string;
  readonly type: SpotType;
  readonly lat: number;
  readonly lng: number;
  readonly description?: string;
}

export interface SampleSpot extends SpotFields {
  readonly source: "sample";
}

export interface UserSpot extends SpotFields {
  readonly source: "user";
  readonly description: string;
}

export type Spot = SampleSpot | UserSpot;

export interface SpotDraft {
  name: string;
  type: SpotType;
  lat: number;
  lng: number;
  description?: string;
}

export const SPOT_TYPE_LABELS: Record<SpotType, string> = {
  street: "Street",
  skatepark: "Skatepark",
  flatland: "Flatland",
  hill: "Hill",
};

export const NEARBY_RADIUS_KM = 0.1;
export const SPOT_DETAILS_RADIUS_KM = 0.5;
export const NEARBY_SUGGESTION_RADIUS_KM = 1;

export function isSpotType(value: unknown): value is SpotType {
  return typeof value === "string" && SPOT_TYPES.some((type) => type === value);
}

export function validateSpotDraft(draft: SpotDraft): string[] {
  const errors: string[] = [];

  if (!draft.name.trim()) {
    errors.push("Enter a name for this spot.");
  }

  if (!isSpotType(draft.type)) {
    errors.push("Choose a valid spot type.");
  }

  if (!Number.isFinite(draft.lat) || draft.lat < -90 || draft.lat > 90) {
    errors.push("Latitude must be between -90 and 90.");
  }

  if (!Number.isFinite(draft.lng) || draft.lng < -180 || draft.lng > 180) {
    errors.push("Longitude must be between -180 and 180.");
  }

  return errors;
}

export function createUserSpotId(): string {
  return globalThis.crypto.randomUUID();
}

export function calculateDistanceKm(
  lat1: number,
  lng1: number,
  lat2: number,
  lng2: number,
): number {
  const earthRadiusKm = 6371;
  const toRadians = (degrees: number) => (degrees * Math.PI) / 180;
  const deltaLat = toRadians(lat2 - lat1);
  const deltaLng = toRadians(lng2 - lng1);
  const a =
    Math.sin(deltaLat / 2) ** 2 +
    Math.cos(toRadians(lat1)) *
      Math.cos(toRadians(lat2)) *
      Math.sin(deltaLng / 2) ** 2;

  return earthRadiusKm * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

export function findNearbySpot<T extends Pick<Spot, "lat" | "lng">>(
  spots: readonly T[],
  lat: number,
  lng: number,
  radiusKm = NEARBY_RADIUS_KM,
): T | undefined {
  let nearestSpot: T | undefined;
  let nearestDistance = radiusKm;

  for (const spot of spots) {
    const distance = calculateDistanceKm(lat, lng, spot.lat, spot.lng);
    if (distance <= nearestDistance) {
      nearestSpot = spot;
      nearestDistance = distance;
    }
  }

  return nearestSpot;
}
