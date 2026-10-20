// Map — placeholder tĩnh theo thiết kế (API map thật sẽ thay Image sau)
import { useMemo } from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { Image } from 'react-native';

import { getSpeciesById, speciesImages } from '../../api/mock/mockData';
import { AppScreen } from '../../components/app/AppScreen';
import { PillTabs } from '../../components/app/PillTabs';
import { useTheme } from '../../theme/useTheme';
import { radius, shadows, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';

const AREA_TABS = [
  { key: 'all', label: 'All Areas' },
  { key: 'time', label: 'Time' },
];

export function MapPlaceholder() {
  const colors = useTheme().colors;
  const styles = useMemo(
    () =>
      StyleSheet.create({
        root: {
          marginTop: spacing.sm,
        },
        filters: {
          marginBottom: spacing.md,
        },
        mapWrap: {
          borderRadius: radius.xl,
          overflow: 'hidden',
          backgroundColor: colors.skeleton,
          height: 420,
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
      }),
    [colors],
  );

  const species = getSpeciesById('lotus');

  return (
    <View style={styles.root}>
      <View style={styles.filters}>
        <PillTabs items={AREA_TABS} value="all" onChange={() => {}} />
      </View>

      <View style={styles.mapWrap}>
        {/* TODO(map-api): thay Image này bằng bản đồ thật (react-native-maps) khi backend sẵn sàng */}
        <Image source={speciesImages.mapBg} style={styles.map} resizeMode="cover" />
      </View>

      <View style={styles.bottomCard}>
        <Image source={species.image} style={styles.thumb} resizeMode="cover" />
        <View style={styles.cardTexts}>
          <Text style={styles.cardName}>{species.common}</Text>
          <Text style={styles.cardSub}>Tao Dan Park - 2 sightings</Text>
        </View>
        <Text style={styles.chevron}>›</Text>
      </View>
    </View>
  );
}

export default function Map({ title = 'Map' }: { title?: string }) {
  return (
    <AppScreen title={title}>
      <MapPlaceholder />
    </AppScreen>
  );
}
