// MapboxDOM
import { useEffect, useMemo, useRef } from 'react';

import { useTheme } from '../../theme/useTheme';
import { getMapTheme } from './mapTheme';
import { MAP_CENTER, MapPoint, displayCoords } from './mapPoints';

const TOKEN = process.env.EXPO_PUBLIC_MAPBOX_TOKEN ?? '';
const GL_JS_VERSION = 'v3.9.1';

let scriptPromise: Promise<void> | null = null;

function loadMapboxGl(): Promise<void> {
  if (!scriptPromise) {
    scriptPromise = new Promise<void>((resolve, reject) => {
      if (window.mapboxgl) {
        resolve();
        return;
      }
      const link = document.createElement('link');
      link.href = `https://api.mapbox.com/mapbox-gl-js/${GL_JS_VERSION}/mapbox-gl.css`;
      link.rel = 'stylesheet';
      document.head.appendChild(link);
      const script = document.createElement('script');
      script.src = `https://api.mapbox.com/mapbox-gl-js/${GL_JS_VERSION}/mapbox-gl.js`;
      script.onload = () => resolve();
      script.onerror = () => reject(new Error('Cannot load mapbox-gl'));
      document.head.appendChild(script);
    });
  }
  return scriptPromise;
}

declare global {
  interface Window {
    mapboxgl?: any;
  }
}

interface MapboxDOMProps {
  points: MapPoint[];
  dark: boolean;
  onMarkerPress?: (id: string) => void;
}

export function MapboxDOM({ points, dark, onMarkerPress }: MapboxDOMProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const cbRef = useRef(onMarkerPress);
  cbRef.current = onMarkerPress;
  const { family } = useTheme();
  const mapTheme = useMemo(() => getMapTheme(family, dark), [family, dark]);

  useEffect(() => {
    if (!TOKEN || !containerRef.current) return;
    let disposed = false;
    let map: any = null;

    loadMapboxGl()
      .then(() => {
        if (disposed || !containerRef.current || !window.mapboxgl) return;
        const mapboxgl = window.mapboxgl;
        mapboxgl.accessToken = TOKEN;
        map = new mapboxgl.Map({
          container: containerRef.current,
          style: dark
            ? 'mapbox://styles/mapbox/dark-v11'
            : 'mapbox://styles/mapbox/outdoors-v11',
          center: [MAP_CENTER.lng, MAP_CENTER.lat],
          zoom: 11.5,
          attributionControl: { compact: true },
        });
        map.on('error', (e: any) => console.warn('[MapboxDOM]', e?.error?.message ?? e));
        map.addControl(new mapboxgl.NavigationControl({ showCompass: false }), 'top-right');
        map.on('load', () => {
          const heatFeatures = points.map((p) => ({
            type: 'Feature',
            geometry: { type: 'Point', coordinates: [p.lng, p.lat] },
            properties: {},
          }));
          map.addSource('obs-heat', {
            type: 'geojson',
            data: { type: 'FeatureCollection', features: heatFeatures },
          });
          map.addLayer({
            id: 'obs-heat',
            type: 'heatmap',
            source: 'obs-heat',
            paint: {
              'heatmap-weight': 1,
              'heatmap-intensity': 0.55,
              'heatmap-radius': 36,
              'heatmap-opacity': 0.55,
              'heatmap-color': [
                'interpolate', ['linear'], ['heatmap-density'],
                0, 'rgba(0,0,0,0)',
                0.2, `rgba(${mapTheme.heatLowRgb},0.25)`,
                0.5, `rgba(${mapTheme.heatLowRgb},0.5)`,
                0.8, `rgba(${mapTheme.heatHighRgb},0.6)`,
                1, `rgba(${mapTheme.heatHighRgb},0.75)`,
              ],
            },
          });
          points.forEach((p) => {
            const c = displayCoords(p);
            const el = document.createElement('div');
            el.style.cursor = 'pointer';
            el.innerHTML =
              '<svg width="30" height="40" viewBox="0 0 30 40" xmlns="http://www.w3.org/2000/svg">' +
              `<path d="M15 39C15 39 28 24.5 28 14A13 13 0 1 0 2 14C2 24.5 15 39 15 39Z" fill="${mapTheme.pinFill}" stroke="${mapTheme.pinStroke}" stroke-width="2"/>` +
              `<circle cx="15" cy="14" r="5" fill="${mapTheme.pinStroke}"/></svg>`;
            el.addEventListener('click', () => cbRef.current?.(p.id));
            new mapboxgl.Marker(el)
              .setLngLat([c.lng, c.lat])
              .setPopup(new mapboxgl.Popup({ offset: 24, closeButton: false }).setText(p.title))
              .addTo(map);
          });
        });
      })
      .catch((err) => console.warn('[MapboxDOM]', err));

    return () => {
      disposed = true;
      map?.remove();
    };
  }, [points, dark, family, mapTheme]);

  return <div ref={containerRef} style={{ flex: 1, width: '100%', height: '100%' }} />;
}
