import { API_BASE } from '../base';
import { createApiClient } from '../client';
import { IdentificationAnalysis, SpeciesAnalysis, SpeciesPrediction } from '../../types/app';
import { getOfflineSpeciesDetails } from './speciesCatalog';

// Dùng chung client có interceptor JWT (và tự refresh khi 401)
const client = createApiClient(API_BASE);
client.defaults.timeout = 45_000;

interface ApiSpecies {
  speciesKey?: string;
  name?: string;
  scientificName?: string;
  localName?: string;
  color?: string;
  colorHex?: string | null;
  habitat?: string;
  distribution?: string;
  warning?: string;
  description?: string;
  conservationStatus?: string;
  imageUrl?: string | null;
}

interface ApiPrediction {
  speciesKey?: string;
  species_key?: string;
  similarity?: number;
  species?: ApiSpecies | null;
}

interface ApiResponse {
  scanId?: string;
  scan_id?: string;
  imageUrl?: string | null;
  image_url?: string | null;
  matched?: boolean;
  confidence?: number;
  speciesKey?: string | null;
  species_key?: string | null;
  species?: ApiSpecies | null;
  predictions?: ApiPrediction[];
}

function resolveCatalogImageUrl(rawUrl?: string | null): string | null {
  if (!rawUrl) return null;
  if (/^https?:\/\//i.test(rawUrl)) return rawUrl;
  return `${API_BASE}${rawUrl.startsWith('/') ? '' : '/'}${rawUrl}`;
}

function normalizeSpecies(value: ApiSpecies | null | undefined, key: string): SpeciesAnalysis | null {
  const local = getOfflineSpeciesDetails(key);
  if (!value) return local;
  return {
    speciesKey: value.speciesKey ?? local?.speciesKey ?? key,
    name: value.name ?? local?.name ?? key,
    scientificName: value.scientificName || local?.scientificName || '',
    localName: value.localName || local?.localName || '',
    color: value.color || local?.color || '',
    colorHex: value.colorHex ?? local?.colorHex ?? null,
    habitat: value.habitat || local?.habitat || '',
    distribution: value.distribution || local?.distribution || '',
    warning: value.warning || local?.warning || '',
    description: value.description || local?.description || '',
    conservationStatus: value.conservationStatus || local?.conservationStatus || '',
    imageUrl: resolveCatalogImageUrl(value.imageUrl) ?? local?.imageUrl ?? null,
  };
}

export async function identifySpeciesOnline(imageBase64: string): Promise<IdentificationAnalysis> {
  if (!imageBase64) throw new Error('No image data is available for analysis.');
  const { data } = await client.post<ApiResponse>('/identify/base64', {
    image_base64: imageBase64,
  });
  const speciesKey = data.speciesKey ?? data.species_key ?? null;
  const predictions: SpeciesPrediction[] = (data.predictions ?? []).map((item) => {
    const key = item.speciesKey ?? item.species_key ?? '';
    return {
      speciesKey: key,
      similarity: Number(item.similarity ?? 0),
      species: normalizeSpecies(item.species, key),
    };
  });
  const topSpecies = speciesKey
    ? normalizeSpecies(data.species, speciesKey)
    : predictions[0]?.species ?? null;

  return {
    scanId: data.scanId ?? data.scan_id,
    imageUrl: resolveCatalogImageUrl(data.imageUrl ?? data.image_url),
    matched: Boolean(data.matched),
    confidence: Number(data.confidence ?? 0),
    speciesKey: speciesKey ?? predictions[0]?.speciesKey ?? null,
    species: topSpecies,
    predictions,
    mode: 'online',
  };
}
