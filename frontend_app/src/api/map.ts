import { API_BASE } from './base';
import { createApiClient } from './client';
import type { MapPoint } from '../features/map/mapPoints';
import { mapPoints } from '../features/map/mapPoints';

const client = createApiClient(API_BASE);

interface MapObservation {
  latitude: number;
  longitude: number;
  observed_on: string | null;
  species_key: string;
  common_name: string | null;
}

export async function fetchMapPoints(): Promise<MapPoint[]> {
  if (process.env.EXPO_PUBLIC_USE_MOCK === '1') return mapPoints;

  const { data } = await client.get<{ points: MapObservation[] }>('/species/map/points', {
    params: { limit: 2000 },
  });
  return data.points
    .filter((point) => Number.isFinite(point.latitude) && Number.isFinite(point.longitude))
    .map((point, index) => ({
      id: `${point.species_key}-${index}`,
      title: point.common_name || point.species_key,
      subtitle: point.observed_on
        ? `Observed ${new Date(point.observed_on.replace(' ', 'T')).toLocaleDateString()}`
        : 'Observation date unknown',
      speciesId: point.species_key,
      lat: point.latitude,
      lng: point.longitude,
      observedAt: point.observed_on?.replace(' ', 'T') ?? null,
    }));
}
