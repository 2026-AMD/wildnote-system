// SpeciesDetail
import { useEffect, useMemo, useState } from 'react';
import { Image, Linking, Pressable, StyleSheet, Text, View } from 'react-native';

import { getSpeciesById } from '../../api/mock/mockData';
import { fetchSpeciesDetail } from '../../api/mock/mockApi';
import { AppScreen } from '../../components/app/AppScreen';
import { ErrorState } from '../../components/app/ErrorState';
import { SectionTitle } from '../../components/app/SectionTitle';
import { Button } from '../../components/common/Button';
import { useIsDesktop } from '../../hooks/useIsDesktop';
import { ExploreStackScreenProps } from '../../navigation/types';
import { useCitizenStore } from '../../store/citizenStore';
import { useTheme } from '../../theme/useTheme';
import { radius, spacing } from '../../theme/layout';
import { fontFamilies, useTypography } from '../../theme/typography';
import { Species } from '../../types/app';
import { formatObservationDate } from '../../utils/dates';

export default function SpeciesDetail({
  navigation,
  route,
}: ExploreStackScreenProps<'SpeciesDetail'>) {
  const speciesId = route.params?.speciesId ?? 'sunflower';
  const initialSpecies = route.params?.species ?? getSpeciesById(speciesId);
  const [species, setSpecies] = useState<Species>(initialSpecies);
  const [detailError, setDetailError] = useState(false);
  const [retryTick, setRetryTick] = useState(0);
  const addJournalEntry = useCitizenStore((s) => s.addJournalEntry);

  useEffect(() => {
    let alive = true;
    setDetailError(false);
    if (route.params?.species) {
      setSpecies(route.params.species);
    }
    fetchSpeciesDetail(speciesId)
      .then((data) => {
        if (alive && data) setSpecies(data);
      })
      .catch(() => {
        if (alive) setDetailError(true);
      });
    return () => {
      alive = false;
    };
  }, [speciesId, route.params?.species, retryTick]);

  const colors = useTheme().colors;
  const typography = useTypography();
  const isDesktop = useIsDesktop();
  const styles = useMemo(() => StyleSheet.create({
    heroWrap: {
      marginTop: spacing.sm,
      borderRadius: radius.xl,
      overflow: 'hidden',
      backgroundColor: colors.skeleton,
      height: isDesktop ? 300 : 210,
    },
    hero: {
      width: '100%',
      height: '100%',
    },
    heroName: {
      marginTop: spacing.lg,
      fontFamily: fontFamilies.heading,
      fontSize: 30,
      color: colors.textPrimary,
    },
    scientific: {
      marginTop: 2,
      fontFamily: fontFamilies.body,
      fontSize: 13,
      color: colors.textSecondary,
    },
    label: {
      marginTop: spacing.xl,
      marginBottom: spacing.sm,
    },
    swatches: {
      flexDirection: 'row',
      gap: spacing.sm,
    },
    swatch: {
      width: 28,
      height: 28,
      borderRadius: 14,
      borderWidth: 1,
      borderColor: colors.border,
    },
    columns: {
      flexDirection: 'row',
      gap: spacing.xxl,
      alignItems: 'flex-start',
    },
    leftCol: {
      flex: 1,
    },
    actionsCard: {
      width: 400,
      backgroundColor: colors.surface,
      borderRadius: radius.xl,
      borderWidth: 1,
      borderColor: colors.border,
      padding: spacing.lg,
      marginTop: spacing.sm,
    },
    addBtn: {
      marginTop: isDesktop ? 0 : spacing.xxl,
    },
  }), [colors, isDesktop]);

  if (detailError) {
    return (
      <AppScreen title="Detail">
        <ErrorState
          message="Couldn't load this species from the catalogue. Check your connection and try again."
          onRetry={() => setRetryTick((tick) => tick + 1)}
        />
      </AppScreen>
    );
  }

  const addToJournal = () => {
    const now = new Date();
    addJournalEntry({
      id: `jr-${Date.now()}`,
      speciesId: species.id,
      date: formatObservationDate(now),
      createdAt: now.toISOString(),
      location: species.locationText,
      notes: `Added from species detail: ${species.common}.`,
      photos: [species.image as number],
    });
    navigation.goBack();
  };

  const leftBlock = (
    <>
      <View style={styles.heroWrap}>
        <Image source={species.image} style={styles.hero} resizeMode="cover" />
      </View>
      {species.imageCredit ? (
        <Pressable
          disabled={!species.imageSourceUrl}
          onPress={() => species.imageSourceUrl && void Linking.openURL(species.imageSourceUrl)}
        >
          <Text style={[typography.caption, { color: colors.textSecondary, marginTop: spacing.xs }]}>
            Photo: {species.imageCredit}{species.imageSourceUrl ? ' · Wikimedia source' : ''}
          </Text>
        </Pressable>
      ) : null}
      <Text style={styles.heroName}>{species.common}</Text>
      <Text style={styles.scientific}>{species.scientific}</Text>

      <SectionTitle small style={styles.label}>
        Overview
      </SectionTitle>
      <Text style={[typography.subtitle, { color: colors.textSecondary }]}>{species.overview}</Text>

      <SectionTitle small style={styles.label}>
        Color
      </SectionTitle>
      <View style={styles.swatches}>
        {species.colorSwatches.length > 0 ? (
          species.colorSwatches.map((c, i) => (
            <View key={`${c}-${i}`} style={[styles.swatch, { backgroundColor: c }]} />
          ))
        ) : (
          <Text style={[typography.subtitle, { color: colors.textSecondary }]}>
            No display color has been set in the catalogue yet.
          </Text>
        )}
      </View>

      <SectionTitle small style={styles.label}>
        Habitat
      </SectionTitle>
      <Text style={[typography.subtitle, { color: colors.textSecondary }]}>
        {species.habitat || 'No habitat information has been set in the catalogue yet.'}
      </Text>

      {species.warning ? (
        <>
          <SectionTitle small style={styles.label}>
            ⚠ Warning
          </SectionTitle>
          <Text style={[typography.subtitle, { color: colors.textSecondary }]}>{species.warning}</Text>
        </>
      ) : null}

      <SectionTitle small style={styles.label}>
        Location
      </SectionTitle>
      <Text style={[typography.subtitle, { color: colors.textSecondary }]}>{species.locationText}</Text>
    </>
  );

  const actionBlock = (
    <Button
      label="Add to Journal"
      icon="plus"
      onPress={addToJournal}
      style={styles.addBtn}
    />
  );

  if (isDesktop) {
    return (
      <AppScreen title="Detail">
        <View style={styles.columns}>
          <View style={styles.leftCol}>{leftBlock}</View>
          <View style={styles.actionsCard}>{actionBlock}</View>
        </View>
      </AppScreen>
    );
  }

  return (
    <AppScreen title="Detail">
      {leftBlock}
      {actionBlock}
    </AppScreen>
  );
}
