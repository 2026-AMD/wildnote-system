import speciesData from '../../../assets/data/species_data.json';
import { SpeciesAnalysis } from '../../types/app';
import { getSpeciesById } from '../mock/mockData';

interface SpeciesRecord {
  species_id?: string;
  ten_loai?: string;
  scientific_name?: string;
  color?: string;
  habitat?: string;
  location?: string;
  warning?: string;
  description?: string;
}

const catalog = speciesData as Record<string, SpeciesRecord>;

/** Local catalog for offline species facts and enriching online predictions. */
export function getOfflineSpeciesDetails(speciesKey: string): SpeciesAnalysis | null {
  if (!speciesKey) return null;
  const record = catalog[speciesKey];
  const fallback = getSpeciesById(speciesKey);
  if (!record && !fallback) return null;

  const rawTitle = record?.ten_loai ?? fallback?.common ?? speciesKey;

  return {
    speciesKey: record?.species_id ?? speciesKey,
    name: rawTitle,
    scientificName: record?.scientific_name || fallback?.scientific || '',
    localName: '',
    color: record?.color ?? fallback?.quickFacts ?? '',
    habitat: record?.habitat ?? '',
    distribution: record?.location ?? fallback?.locationText ?? 'Vietnam',
    warning: record?.warning ?? fallback?.warning ?? '',
    description: record?.description ?? fallback?.overview ?? '',
  };
}

export function getOfflineSpeciesCount(): number {
  return Object.keys(catalog).length;
}
