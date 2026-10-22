// MapboxWebView
import { MapPoint } from './mapPoints';

const TOKEN = process.env.EXPO_PUBLIC_MAPBOX_TOKEN ?? '';

export function hasMapboxToken(): boolean {
  return TOKEN.length > 0;
}

interface MapboxWebViewProps {
  points: MapPoint[];
  dark: boolean;
  onMarkerPress?: (id: string) => void;
  onMapError?: (message: string) => void;
}

export function MapboxWebView(_props: MapboxWebViewProps) {
  return null;
}
