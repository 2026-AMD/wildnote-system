// IdentificationResult
import { Feather } from '@expo/vector-icons';
import { useMemo } from 'react';
import { Image, StyleSheet, Text, View } from 'react-native';

import { getSpeciesById, speciesImages } from '../../api/mock/mockData';
import { AppScreen } from '../../components/app/AppScreen';
import { SectionTitle } from '../../components/app/SectionTitle';
import { Button } from '../../components/common/Button';
import { useIsDesktop } from '../../hooks/useIsDesktop';
import { ScanStackScreenProps } from '../../navigation/types';
import { useCitizenStore } from '../../store/citizenStore';
import { useSavedItemsStore } from '../../store/savedItemsStore';
import { useTheme } from '../../theme/useTheme';
import { radius, spacing } from '../../theme/layout';
import { fontFamilies, typography } from '../../theme/typography';
import { formatObservationDate } from '../../utils/dates';

export default function IdentificationResult({
  navigation,
}: ScanStackScreenProps<'IdentificationResult'>) {
  const addJournalEntry = useCitizenStore((s) => s.addJournalEntry);
  const pickedPhotoUri = useCitizenStore((s) => s.pickedPhotoUri);
  const savedScans = useSavedItemsStore((s) => s.savedScans);
  const toggleSaveScan = useSavedItemsStore((s) => s.toggleSaveScan);

  const colors = useTheme().colors;
  const isDesktop = useIsDesktop();
  const styles = useMemo(
    () =>
      StyleSheet.create({
        imageWrap: {
          borderRadius: radius.xl,
          overflow: 'hidden',
          marginTop: spacing.sm,
        },
        image: {
          width: '100%',
          aspectRatio: 4 / 3,
          backgroundColor: colors.skeleton,
        },
        confidence: {
          position: 'absolute',
          left: spacing.md,
          bottom: spacing.md,
          flexDirection: 'row',
          alignItems: 'center',
          gap: 5,
          backgroundColor: 'rgba(255,255,255,0.88)',
          borderRadius: radius.pill,
          paddingHorizontal: spacing.md,
          paddingVertical: 6,
        },
        confidenceText: {
          fontFamily: fontFamilies.bodySemi,
          fontSize: 12,
          color: colors.textPrimary,
        },
        name: {
          marginTop: spacing.lg,
          fontFamily: fontFamilies.heading,
          fontSize: 28,
          color: colors.textPrimary,
        },
        scientific: {
          marginTop: 2,
          fontFamily: fontFamilies.body,
          fontSize: 13,
          color: colors.textSecondary,
        },
        tags: {
          flexDirection: 'row',
          gap: spacing.sm,
          marginTop: spacing.md,
        },
        tag: {
          paddingHorizontal: spacing.md,
          paddingVertical: 6,
          borderRadius: radius.pill,
          backgroundColor: colors.skeleton,
        },
        tagDark: {
          backgroundColor: colors.primary,
        },
        tagText: {
          fontFamily: fontFamilies.bodyMedium,
          fontSize: 12,
          color: colors.textSecondary,
        },
        tagTextDark: {
          color: '#FFFFFF',
        },
        quickFacts: {
          marginTop: spacing.xl,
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
        btn: {
          marginTop: spacing.md,
        },
      }),
    [colors, isDesktop],
  );

  const species = getSpeciesById('lotus');
  const saved = !!savedScans[species.id];

  const photoSource = pickedPhotoUri
    ? { uri: pickedPhotoUri }
    : speciesImages.lotusBig;

  const saveToJournal = () => {
    const now = new Date();
    addJournalEntry({
      id: `jr-${Date.now()}`,
      speciesId: species.id,
      date: formatObservationDate(now),
      createdAt: now.toISOString(),
      location: species.locationText,
      notes: 'Found near the pond, many flowers in bloom.',
      photos: pickedPhotoUri
        ? [{ uri: pickedPhotoUri }, speciesImages.lotusJournal]
        : [speciesImages.lotusJournal, speciesImages.lotus],
    });
    navigation.replace('ObservationSaved', { journal: true });
  };

  const leftBlock = (
    <>
      <View style={styles.imageWrap}>
        <Image source={photoSource} style={styles.image} resizeMode="cover" />
        <View style={styles.confidence}>
          <Feather name="check-circle" size={13} color={colors.primary} />
          <Text style={styles.confidenceText}>95% confidence</Text>
        </View>
      </View>

      <Text style={styles.name}>{species.common}</Text>
      <Text style={styles.scientific}>{species.scientific}</Text>

      <View style={styles.tags}>
        {species.tags.map((tag, i) => (
          <View key={tag} style={[styles.tag, i === 0 && styles.tagDark]}>
            <Text style={[styles.tagText, i === 0 && styles.tagTextDark]}>
              {tag}
            </Text>
          </View>
        ))}
      </View>

      <SectionTitle small style={styles.quickFacts}>
        Quick Facts
      </SectionTitle>
      <Text style={[typography.subtitle, { color: colors.textSecondary }]}>{species.quickFacts}</Text>
    </>
  );

  const actionsBlock = (
    <>
      <Button
        label="Confirm Species"
        onPress={() => navigation.navigate('SaveObservation', {})}
        style={styles.btn}
      />
      <Button
        label="Try another photo"
        variant="outline"
        onPress={() => navigation.navigate('Camera')}
        style={styles.btn}
      />
      <Button
        label="Save to Journal"
        variant="outline"
        icon="book"
        onPress={saveToJournal}
        style={styles.btn}
      />
      <Button
        label={saved ? 'Saved' : 'Save result'}
        variant="outline"
        icon="bookmark"
        onPress={() =>
          toggleSaveScan({
            speciesId: species.id,
            common: species.common,
            scientific: species.scientific,
            confidence: 95,
            imageUri: pickedPhotoUri,
            savedAt: new Date().toISOString(),
          })
        }
        style={styles.btn}
      />
    </>
  );

  if (isDesktop) {
    return (
      <AppScreen title="Identification Result">
        <View style={styles.columns}>
          <View style={styles.leftCol}>{leftBlock}</View>
          <View style={styles.actionsCard}>{actionsBlock}</View>
        </View>
      </AppScreen>
    );
  }

  return (
    <AppScreen title="Identification Result">
      {leftBlock}
      {actionsBlock}
    </AppScreen>
  );
}
