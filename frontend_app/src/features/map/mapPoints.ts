// mapPoints
export interface MapPoint {
  id: string;
  title: string;
  subtitle: string;
  speciesId: string;
  lat: number;
  lng: number;
  observedAt?: string | null;
  sensitive?: boolean;
}

export const MAP_CENTER = { lat: 10.7769, lng: 106.7009 };

export const mapPoints: MapPoint[] = [
  {
    id: 'tao-dan',
    title: 'Tao Dan Park',
    subtitle: 'Lotus - 2 sightings',
    speciesId: 'lotus',
    lat: 10.7741,
    lng: 106.6978,
    observedAt: new Date(Date.now() - 2 * 86400000).toISOString(),
  },
  {
    id: 'botanic',
    title: 'Saigon Botanic Garden',
    subtitle: 'Orchid - 3 sightings',
    speciesId: 'orchid',
    lat: 10.7845,
    lng: 106.701,
    observedAt: new Date(Date.now() - 5 * 86400000).toISOString(),
  },
  {
    id: 'thao-dien',
    title: 'Thao Dien Green',
    subtitle: 'Fern - 2 sightings',
    speciesId: 'fern',
    lat: 10.802,
    lng: 106.734,
    observedAt: new Date(Date.now() - 18 * 86400000).toISOString(),
    sensitive: true,
  },
  {
    id: 'van-thanh',
    title: 'Van Thanh Park',
    subtitle: 'Bamboo - 1 sighting',
    speciesId: 'bamboo',
    lat: 10.8015,
    lng: 106.742,
    observedAt: new Date(Date.now() - 45 * 86400000).toISOString(),
  },
  {
    id: 'cong-hoa',
    title: 'Cong Hoa Garden',
    subtitle: 'Sunflower - 1 sighting',
    speciesId: 'sunflower',
    lat: 10.803,
    lng: 106.664,
    observedAt: new Date(Date.now() - 80 * 86400000).toISOString(),
  },
];

function fuzz(lat: number, lng: number): { lat: number; lng: number } {
  return { lat: lat + 0.009, lng: lng - 0.011 };
}

export function displayCoords(point: MapPoint): { lat: number; lng: number } {
  return point.sensitive ? fuzz(point.lat, point.lng) : { lat: point.lat, lng: point.lng };
}
