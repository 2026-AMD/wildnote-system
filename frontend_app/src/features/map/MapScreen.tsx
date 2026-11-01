// MapScreen
import { useMemo, useState } from 'react';
import { Image, Platform, StyleSheet, Text, View } from 'react-native';

import { getSpeciesById, speciesImages } from '../../api/mock/mockData';
import { AppScreen } from '../../components/app/AppScreen';
import { PillTabs } from '../../components/app/PillTabs';
import { useIsDesktop } from '../../hooks/useIsDesktop';
import { useTheme } from '../../theme/useTheme';
import { radius, shadows, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';
import { hasMapboxToken, MapboxWebView } from './MapboxWebView';
import { MapboxDOM } from './MapboxDOM';
import { mapPoints } from './mapPoints';

const AREA_TABS = [
  { key: 'all', label: 'All Areas' },
  { key: 'time', label: 'Time' },
];

function MapBody() {
  const { colors, mode } = useTheme();
  const [selectedId, setSelectedId] = useState(mapPoints[0].id);
  const [mapError, setMapError] = useState<string | null>(null);
  const selected = mapPoints.find((p) => p.id === selectedId) ?? mapPoints[0];
  const species = getSpeciesById(selected.speciesId);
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
      <PillTabs items={AREA_TABS} value="all" onChange={() => {}} />
    </View>
  );

  const mapBlock = (
    <View style={styles.mapWrap}>
      {hasToken ? (
        Platform.OS === 'web' ? (
          <MapboxDOM
            points={mapPoints}
            dark={mode === 'dark'}
            onMarkerPress={setSelectedId}
          />
        ) : (
          <MapboxWebView
            points={mapPoints}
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

  const cardBlock = (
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
