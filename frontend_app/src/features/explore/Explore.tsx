// Explore
import { Feather, MaterialCommunityIcons } from '@expo/vector-icons';
import { useEffect, useMemo, useState } from 'react';
import { ActivityIndicator, Pressable, StyleSheet, Text, View } from 'react-native';

import { fetchSpeciesList } from '../../api/mock/mockApi';
import { AppScreen } from '../../components/app/AppScreen';
import { EmptyState } from '../../components/app/EmptyState';
import { ErrorState } from '../../components/app/ErrorState';
import { PillTabs } from '../../components/app/PillTabs';
import { SearchBar } from '../../components/app/SearchBar';
import { SpeciesCard } from '../../components/app/SpeciesCard';
import { useIsDesktop } from '../../hooks/useIsDesktop';
import { ExploreStackScreenProps } from '../../navigation/types';
import { useCitizenStore } from '../../store/citizenStore';
import { useTheme } from '../../theme/useTheme';
import { spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';
import { PlantGroup, Species } from '../../types/app';

const GROUP_TABS = [
  { key: 'all', label: 'All' },
  { key: 'animals', label: 'Animals' },
  { key: 'trees', label: 'Trees' },
  { key: 'flowers', label: 'Flowers' },
  { key: 'herbs', label: 'Herbs' },
];

export default function Explore({
  navigation,
}: ExploreStackScreenProps<'ExploreMain'>) {
  const scanPlantType = useCitizenStore((s) => s.scanPlantType);
  const [tab, setTab] = useState<string>(
    ['animals', 'trees', 'flowers', 'herbs'].includes(scanPlantType) ? scanPlantType : 'all',
  );
  const [query, setQuery] = useState('');
  const [list, setList] = useState<Species[] | null>(null);
  const [error, setError] = useState(false);
  const [retryTick, setRetryTick] = useState(0);
  const isDesktop = useIsDesktop();

  useEffect(() => {
    if (['animals', 'trees', 'flowers', 'herbs'].includes(scanPlantType)) {
      setTab(scanPlantType);
    } else if ((scanPlantType as string) === 'animal') {
      setTab('animals');
    }
  }, [scanPlantType]);

  useEffect(() => {
    let alive = true;
    setList(null);
    setError(false);
    fetchSpeciesList()
      .then((data) => {
        if (alive) setList(data);
      })
      .catch(() => {
        if (alive) setError(true);
      });
    return () => {
      alive = false;
    };
  }, [retryTick]);

  const colors = useTheme().colors;
  const styles = useMemo(() => StyleSheet.create({
    topRow: {
      flexDirection: 'row',
      alignItems: 'center',
      justifyContent: 'space-between',
      marginTop: spacing.sm,
      marginBottom: spacing.md,
    },
    brandRow: {
      flexDirection: 'row',
      alignItems: 'center',
      gap: 6,
    },
    brand: {
      fontFamily: fontFamilies.headingSemi,
      fontSize: 22,
      color: colors.textPrimary,
    },
    topIcons: {
      flexDirection: 'row',
      gap: spacing.lg,
      alignItems: 'center',
    },
    tabs: {
      marginTop: spacing.md,
      marginBottom: spacing.md,
    },
    searchRow: {
      flexDirection: 'row',
      alignItems: 'center',
      gap: spacing.md,
      marginTop: spacing.sm,
      marginBottom: spacing.sm,
    },
    searchFill: {
      flex: 1,
    },
    grid: {
      flexDirection: 'row',
      flexWrap: 'wrap',
      gap: spacing.md,
    },
    stateBox: {
      paddingVertical: spacing.huge,
      alignItems: 'center',
      justifyContent: 'center',
    },
    cell: {
      width: isDesktop ? '31.6%' : '47.6%',
    },
  }), [colors, isDesktop]);

  const visible = (list ?? []).filter((s) => {
    const groupOk = tab === 'all' || s.group === (tab as PlantGroup);
    const q = query.trim().toLowerCase();
    const queryOk =
      !q ||
      s.common.toLowerCase().includes(q) ||
      s.scientific.toLowerCase().includes(q) ||
      (s.overview ? s.overview.toLowerCase().includes(q) : false) ||
      (s.tags ? s.tags.some((t) => t.toLowerCase().includes(q)) : false);
    return groupOk && queryOk;
  }).filter((species, index, items) =>
    items.findIndex((candidate) => candidate.id === species.id) === index,
  );

  return (
    <AppScreen showBack={false} showBell={false}>
      {isDesktop ? (
        <View style={styles.searchRow}>
          <View style={styles.searchFill}>
            <SearchBar
              value={query}
              onChangeText={setQuery}
              editable
              placeholder="Search plants, species, or features..."
            />
          </View>
          <View style={styles.topIcons}>
            <Pressable hitSlop={10} onPress={() => navigation.navigate('Filter')}>
              <Feather name="sliders" size={20} color={colors.textPrimary} />
            </Pressable>
            <Pressable hitSlop={10}>
              <Feather name="bell" size={20} color={colors.textPrimary} />
            </Pressable>
          </View>
        </View>
      ) : (
        <>
          <View style={styles.topRow}>
            <View style={styles.brandRow}>
              <MaterialCommunityIcons name="leaf" size={20} color={colors.primary} />
              <Text style={styles.brand}>Wildnote</Text>
            </View>
            <View style={styles.topIcons}>
              <Pressable hitSlop={10} onPress={() => navigation.navigate('Filter')}>
                <Feather name="sliders" size={20} color={colors.textPrimary} />
              </Pressable>
              <Pressable hitSlop={10}>
                <Feather name="bell" size={20} color={colors.textPrimary} />
              </Pressable>
            </View>
          </View>

          <SearchBar
            value={query}
            onChangeText={setQuery}
            editable
            placeholder="Search plants, species, or features..."
          />
        </>
      )}

      <View style={styles.tabs}>
        <PillTabs items={GROUP_TABS} value={tab} onChange={setTab} />
      </View>

      {error ? (
        <ErrorState onRetry={() => setRetryTick((t) => t + 1)} />
      ) : list == null ? (
        <View style={styles.stateBox}>
          <ActivityIndicator color={colors.primary} />
        </View>
      ) : visible.length === 0 ? (
        <EmptyState
          icon="search"
          title="No species found"
          message="Try a different search or category."
          actionLabel="Clear filters"
          onAction={() => {
            setQuery('');
            setTab('all');
          }}
        />
      ) : (
        <View style={styles.grid}>
          {visible.map((s) => (
            <View key={s.id} style={styles.cell}>
              <SpeciesCard
                species={s}
                onPress={() =>
                  navigation.navigate('SpeciesDetail', { speciesId: s.id, species: s })
                }
              />
            </View>
          ))}
        </View>
      )}
    </AppScreen>
  );
}
