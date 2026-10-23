// MapboxWebView
import { useMemo } from 'react';
import { StyleSheet } from 'react-native';
import { WebView } from 'react-native-webview';

import { MAP_CENTER, MapPoint, displayCoords } from './mapPoints';

const TOKEN = process.env.EXPO_PUBLIC_MAPBOX_TOKEN ?? '';

const GL_JS_VERSION = 'v3.9.1';

function buildHtml(points: MapPoint[], dark: boolean): string {
  const pointsJson = JSON.stringify(
    points.map((p) => {
      const c = displayCoords(p);
      return { id: p.id, title: p.title, lat: c.lat, lng: c.lng };
    }),
  );
  const styleId = dark ? 'mapbox://styles/mapbox/dark-v11' : 'mapbox://styles/mapbox/outdoors-v11';
  return `<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <link href="https://api.mapbox.com/mapbox-gl-js/${GL_JS_VERSION}/mapbox-gl.css" rel="stylesheet" />
  <script src="https://api.mapbox.com/mapbox-gl-js/${GL_JS_VERSION}/mapbox-gl.js"></script>
  <style>
    html, body, #map { margin: 0; padding: 0; width: 100%; height: 100%; }
    #map { background: ${dark ? '#0f1a10' : '#e8eee3'}; }
  </style>
</head>
<body>
  <div id="map"></div>
  <script>
    function reportError(msg) {
      try { window.ReactNativeWebView.postMessage('map-error: ' + msg); } catch (e) {}
    }
    window.onerror = function (message) { reportError(String(message)); };
    mapboxgl.accessToken = '${TOKEN}';
    const points = ${pointsJson};
    try {
      const map = new mapboxgl.Map({
        container: 'map',
        style: '${styleId}',
        center: [${MAP_CENTER.lng}, ${MAP_CENTER.lat}],
        zoom: 11.5,
        attributionControl: { compact: true },
      });
      map.on('error', function (e) {
        reportError((e && e.error && e.error.message) || 'unknown map error');
      });
      map.addControl(new mapboxgl.NavigationControl({ showCompass: false }), 'top-right');
      map.on('load', function () {
        var heatFeatures = points.map(function (p) {
          return { type: 'Feature', geometry: { type: 'Point', coordinates: [p.lng, p.lat] }, properties: {} };
        });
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
              0.2, 'rgba(151,191,4,0.25)',
              0.5, 'rgba(151,191,4,0.5)',
              0.8, 'rgba(3,64,1,0.6)',
              1, 'rgba(3,64,1,0.75)',
            ],
          },
        });
        points.forEach(function (p) {
          const el = document.createElement('div');
          el.style.cursor = 'pointer';
          el.innerHTML = '<svg width="30" height="40" viewBox="0 0 30 40" xmlns="http://www.w3.org/2000/svg">' +
            '<path d="M15 39C15 39 28 24.5 28 14A13 13 0 1 0 2 14C2 24.5 15 39 15 39Z" fill="#97BF04" stroke="#034001" stroke-width="2"/>' +
            '<circle cx="15" cy="14" r="5" fill="#034001"/></svg>';
          el.addEventListener('click', function () {
            window.ReactNativeWebView.postMessage(p.id);
          });
          new mapboxgl.Marker(el)
            .setLngLat([p.lng, p.lat])
            .setPopup(new mapboxgl.Popup({ offset: 24, closeButton: false }).setText(p.title))
            .addTo(map);
        });
      });
    } catch (err) {
      reportError(String(err));
    }
  </script>
</body>
</html>`;
}

interface MapboxWebViewProps {
  points: MapPoint[];
  dark: boolean;
  onMarkerPress?: (id: string) => void;
  onMapError?: (message: string) => void;
}

export function hasMapboxToken(): boolean {
  return TOKEN.length > 0;
}

export function MapboxWebView({ points, dark, onMarkerPress, onMapError }: MapboxWebViewProps) {
  const html = useMemo(() => buildHtml(points, dark), [points, dark]);

  return (
    <WebView
      originWhitelist={['*']}
      source={{ html }}
      style={StyleSheet.absoluteFill}
      onMessage={(e) => {
        const data = e.nativeEvent.data;
        if (data.startsWith('map-error:')) {
          console.warn('[MapboxWebView]', data);
          onMapError?.(data.slice('map-error:'.length).trim());
          return;
        }
        onMarkerPress?.(data);
      }}
      javaScriptEnabled
      domStorageEnabled={false}
      showsHorizontalScrollIndicator={false}
      showsVerticalScrollIndicator={false}
    />
  );
}
