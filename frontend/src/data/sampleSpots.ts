import type { SampleSpot } from "@/domain/spots";

export const SAMPLE_SPOTS: readonly SampleSpot[] = [
  {
    id: "sample-southbank-skatepark",
    name: "Southbank Skatepark",
    lat: 51.5065,
    lng: -0.116,
    type: "skatepark",
    source: "sample",
  },
  {
    id: "sample-under-bridge-ledge",
    name: "Under-Bridge Ledge",
    lat: 51.5074,
    lng: -0.1278,
    type: "street",
    source: "sample",
  },
  {
    id: "sample-bay-sixty-6",
    name: "Bay Sixty 6",
    lat: 51.519,
    lng: -0.211,
    type: "skatepark",
    source: "sample",
  },
];
