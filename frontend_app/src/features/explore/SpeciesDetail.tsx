// SpeciesDetail — chi tiết loài (Overview/Color/Warning/Location), khớp thiết kế
import { useMemo } from 'react';
import { Image, StyleSheet, Text, View } from 'react-native';

import { getSpeciesById } from '../../api/mock/mockData';
import { AppScreen } from '../../components/app/AppScreen';
import { SectionTitle } from '../../components/app/SectionTitle';
import { Button } from '../../components/common/Button';
import { ExploreStackScreenProps } from '../../navigation/types';
import { useCitizenStore } from '../../store/citizenStore';
import { useTheme } from '../../theme/useTheme';
import { radius, spacing } from '../../theme/layout';
import { fontFamilies, typography } from '../../theme/typography';
import { formatObservationDate } from '../../utils/dates';

export default function SpeciesDetail({
  navigation,
  route,
}: ExploreStackScreenProps<'SpeciesDetail'>) {
  const species = getSpeciesById(route.params?.speciesId ?? 'sunflower');
  const addJournalEntry = useCitizenStore((s) => s.addJournalEntry);

  const colors = useTheme().colors;
  const styles = useMemo(() => StyleSheet.create({
    heroWrap: {
      marginTop: spacing.sm,
      borderRadius: radius.xl,
      overflow: 'hidden',
      backgroundColor: colors.skeleton,
      height: 210,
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
      borderColor: 'rgba(0,0,0,0.06)',
    },
    addBtn: {
      marginTop: spacing.xxl,
    },
  }), [colors]);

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

  return (
    <AppScreen title="Detail">
      <View style={styles.heroWrap}>
        <Image
          source={species.image}
          style={styles.hero}
          resizeMode="cover"
        />
      </View>
      <Text style={styles.heroName}>{species.common}</Text>
      <Text style={styles.scientific}>{species.scientific}</Text>

      <SectionTitle small style={styles.label}>
        Overview
      </SectionTitle>
      <Text style={typography.subtitle}>{species.overview}</Text>

      <SectionTitle small style={styles.label}>
        Color
      </SectionTitle>
      <View style={styles.swatches}>
        {species.colorSwatches.map((c, i) => (
          <View key={`${c}-${i}`} style={[styles.swatch, { backgroundColor: c }]} />
        ))}
      </View>

      {species.warning ? (
        <>
          <SectionTitle small style={styles.label}>
            ⚠ Warning
          </SectionTitle>
          <Text style={typography.subtitle}>{species.warning}</Text>
        </>
      ) : null}

      <SectionTitle small style={styles.label}>
        Location
      </SectionTitle>
      <Text style={typography.subtitle}>{species.locationText}</Text>

      <Button
        label="Add to Journal"
        icon="plus"
        onPress={addToJournal}
        style={styles.addBtn}
      />
    </AppScreen>
  );
}
