// MapScreen
import { useEffect, useMemo, useState } from 'react';
import { Image, Platform, StyleSheet, Text, View } from 'react-native';

import { getSpeciesById, speciesImages } from '../../api/mock/mockData';
import { fetchMapPoints } from '../../api/map';
import { AppScreen } from '../../components/app/AppScreen';
import { PillTabs } from '../../components/app/PillTabs';
import { useIsDesktop } from '../../hooks/useIsDesktop';
import { useTheme } from '../../theme/useTheme';
import { radius, shadows, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';
import { hasMapboxToken, MapboxWebView } from './MapboxWebView';
import { MapboxDOM } from './MapboxDOM';
import type { MapPoint } from './mapPoints';

const AREA_TABS = [
  { key: 'all', label: 'All Areas' },
  { key: 'time', label: 'Time' },
];
const TIME_TABS = [
  { key: '7', label: '7 days' },
  { key: '30', label: '30 days' },
  { key: '90', label: '90 days' },
];

function MapBody() {
  const { colors, mode } = useTheme();
  const [points, setPoints] = useState<MapPoint[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState('all');
  const [days, setDays] = useState('7');
  const [loadingPoints, setLoadingPoints] = useState(true);
  const [mapError, setMapError] = useState<string | null>(null);
  useEffect(() => {
    let cancelled = false;
    void fetchMapPoints()
      .then((rows) => {
        if (!cancelled) setPoints(rows);
      })
      .catch(() => {
        if (!cancelled) setMapError('Could not load observations. Please try again later.');
      })
      .finally(() => {
        if (!cancelled) setLoadingPoints(false);
      });
    return () => { cancelled = true; };
  }, []);
  const visiblePoints = useMemo(() => {
    if (activeTab === 'all') return points;
    const cutoff = Date.now() - Number(days) * 86400000;
    return points.filter((point) => {
      const observedAt = point.observedAt ? Date.parse(point.observedAt) : NaN;
      return Number.isFinite(observedAt) && observedAt >= cutoff && observedAt <= Date.now();
    });
  }, [activeTab, days, points]);
  const selected = visiblePoints.find((point) => point.id === selectedId) ?? visiblePoints[0];
  const species = selected ? getSpeciesById(selected.speciesId) : null;
  const hasToken = hasMapboxToken();
  const isDesktop = useIsDesktop();

  const styles = useMemo(
    () =>
      StyleSheet.create({
        root: {
          marginTop: spacing.sm,
        },
        filters: {
          marginBottom: spacing.md,
        },
        sideBySide: {
          flexDirection: 'row',
          gap: spacing.lg,
          alignItems: 'flex-start',
        },
        sideCol: {
          width: 300,
        },
        mainCol: {
          flex: 1,
        },
        mapWrap: {
          borderRadius: radius.xl,
          overflow: 'hidden',
          backgroundColor: colors.skeleton,
          height: isDesktop ? 540 : 420,
        },
        map: {
          width: '100%',
          height: '100%',
        },
        bottomCard: {
          flexDirection: 'row',
          alignItems: 'center',
          gap: spacing.md,
          backgroundColor: colors.surface,
          borderRadius: radius.xl,
          borderWidth: 1,
          borderColor: colors.border,
          padding: spacing.md,
          marginTop: spacing.md,
          ...shadows.card,
        },
        thumb: {
          width: 48,
          height: 48,
          borderRadius: radius.md,
          backgroundColor: colors.skeleton,
        },
        cardTexts: {
          flex: 1,
        },
        cardName: {
          fontFamily: fontFamilies.headingSemi,
          fontSize: 16,
          color: colors.textPrimary,
        },
        cardSub: {
          marginTop: 2,
          fontFamily: fontFamilies.body,
          fontSize: 12,
          color: colors.textSecondary,
        },
        chevron: {
          fontSize: 24,
          color: colors.textMuted,
        },
        mapError: {
          marginTop: spacing.sm,
          fontFamily: fontFamilies.body,
          fontSize: 11,
          color: colors.error,
        },
        fuzzed: {
          marginTop: 2,
          fontFamily: fontFamilies.body,
          fontSize: 10,
          color: colors.textMuted,
          fontStyle: 'italic',
        },
      }),
    [colors, isDesktop],
  );

  const filtersBlock = (
    <View style={styles.filters}>
      <PillTabs items={AREA_TABS} value={activeTab} onChange={setActiveTab} />
      {activeTab === 'time' ? <PillTabs items={TIME_TABS} value={days} onChange={setDays} /> : null}
      <Text style={styles.fuzzed}>
        {loadingPoints ? 'Loading observations…' : `${visiblePoints.length} observations shown`}
      </Text>
    </View>
  );

  const mapBlock = (
    <View style={styles.mapWrap}>
      {hasToken ? (
        Platform.OS === 'web' ? (
          <MapboxDOM
            points={visiblePoints}
            dark={mode === 'dark'}
            onMarkerPress={setSelectedId}
          />
        ) : (
          <MapboxWebView
            points={visiblePoints}
            dark={mode === 'dark'}
            onMarkerPress={(id) => {
              setMapError(null);
              setSelectedId(id);
            }}
            onMapError={setMapError}
          />
        )
      ) : (
        <Image source={speciesImages.mapBg} style={styles.map} resizeMode="cover" />
      )}
    </View>
  );

  const errorBlock = mapError ? (
    <Text style={styles.mapError}>Map error: {mapError}</Text>
  ) : null;

  const cardBlock = selected && species ? (
    <View style={styles.bottomCard}>
      <Image source={species.image} style={styles.thumb} resizeMode="cover" />
      <View style={styles.cardTexts}>
        <Text style={styles.cardName}>{selected.title}</Text>
        <Text style={styles.cardSub}>{selected.subtitle}</Text>
        {selected.sensitive ? (
          <Text style={styles.fuzzed}>Sensitive species — location approximated</Text>
        ) : null}
      </View>
      <Text style={styles.chevron}>›</Text>
    </View>
  ) : loadingPoints ? null : (
    <Text style={styles.fuzzed}>No observations match this time range.</Text>
  );

  if (isDesktop) {
    return (
      <View style={styles.root}>
        <View style={styles.sideBySide}>
          <View style={styles.sideCol}>
            {filtersBlock}
            {cardBlock}
          </View>
          <View style={styles.mainCol}>
            {mapBlock}
            {errorBlock}
          </View>
        </View>
      </View>
    );
  }

  return (
    <View style={styles.root}>
      {filtersBlock}
      {mapBlock}
      {errorBlock}
      {cardBlock}
    </View>
  );
}

export default function Map({ title = 'Map' }: { title?: string }) {
  return (
    <AppScreen title={title}>
      <MapBody />
    </AppScreen>
  );
}
