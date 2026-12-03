// JournalDetail
import { Feather } from '@expo/vector-icons';
import { useMemo } from 'react';
import { Alert, Image, Platform, StyleSheet, Text, View } from 'react-native';

import { deleteObservationApi } from '../../api/mock/mockApi';
import { getSpeciesById } from '../../api/mock/mockData';
import { AppScreen } from '../../components/app/AppScreen';
import { EmptyState } from '../../components/app/EmptyState';
import { SectionTitle } from '../../components/app/SectionTitle';
import { Button } from '../../components/common/Button';
import { useIsDesktop } from '../../hooks/useIsDesktop';
import { JournalStackScreenProps } from '../../navigation/types';
import { useCitizenStore } from '../../store/citizenStore';
import { useTheme } from '../../theme/useTheme';
import { radius, spacing } from '../../theme/layout';
import { fontFamilies, useTypography } from '../../theme/typography';

export default function JournalDetail({
  navigation,
  route,
}: JournalStackScreenProps<'JournalDetail'>) {
  const journal = useCitizenStore((s) => s.journal);
  const removeJournalEntry = useCitizenStore((s) => s.removeJournalEntry);

  const colors = useTheme().colors;
  const typography = useTypography();
  const isDesktop = useIsDesktop();
  const styles = useMemo(
    () =>
      StyleSheet.create({
        hero: {
          width: '100%',
          aspectRatio: 376 / 241,
          borderRadius: radius.xl,
          marginTop: spacing.sm,
          backgroundColor: colors.skeleton,
        },
        name: {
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
        metaRow: {
          flexDirection: 'row',
          alignItems: 'center',
          gap: spacing.sm,
          marginTop: spacing.sm,
        },
        metaText: {
          fontFamily: fontFamilies.body,
          fontSize: 13,
          color: colors.textPrimary,
        },
        notesLabel: {
          marginTop: spacing.xl,
        },
        notesCard: {
          backgroundColor: colors.surface,
          borderRadius: radius.lg,
          borderWidth: 1,
          borderColor: colors.border,
          padding: spacing.md,
        },
        photoStrip: {
          flexDirection: 'row',
          gap: spacing.sm,
          marginTop: spacing.md,
          flexWrap: 'wrap',
        },
        photo: {
          width: 64,
          height: 64,
          borderRadius: radius.md,
          backgroundColor: colors.skeleton,
        },
        actions: {
          flexDirection: 'row',
          gap: spacing.md,
          marginTop: spacing.xl,
        },
        actionBtn: {
          flex: 1,
        },
        columns: {
          flexDirection: 'row',
          gap: spacing.xxl,
          alignItems: 'flex-start',
        },
        leftCol: {
          flex: 1.5,
        },
        rightCol: {
          width: 400,
        },
      }),
    [colors, isDesktop],
  );

  const entry = journal.find((j) => j.id === route.params?.entryId) ?? journal[0];
  if (!entry) {
    return (
      <AppScreen title="Journal Detail">
        <EmptyState
          icon="book"
          title="Entry not found"
          message="This observation may have been deleted."
          actionLabel="Go back"
          onAction={() => navigation.goBack()}
        />
      </AppScreen>
    );
  }
  const species = entry.speciesId ? getSpeciesById(entry.speciesId) : null;
  const speciesName = entry.speciesName ?? species?.common ?? 'Unknown species';

  const confirmDelete = () => {
    const uuidRe = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
    const performDelete = () => {
      removeJournalEntry(entry.id);
      if (uuidRe.test(entry.id)) {
        void deleteObservationApi(entry.id);
      }
      navigation.goBack();
    };
    if (Platform.OS === 'web' && typeof window !== 'undefined') {
      if (window.confirm(`Delete "${speciesName}" from your journal?`)) {
        performDelete();
      }
      return;
    }
    Alert.alert('Delete entry?', `${speciesName} will be removed.`, [
      { text: 'Cancel', style: 'cancel' },
      {
        text: 'Delete',
        style: 'destructive',
        onPress: performDelete,
      },
    ]);
  };

  const leftBlock = (
    <>
      <Image source={entry.photos[0]} style={styles.hero} resizeMode="cover" />

      <View style={styles.photoStrip}>
        {entry.photos.map((p, i) => (
          <Image key={i} source={p} style={styles.photo} resizeMode="cover" />
        ))}
      </View>
    </>
  );

  const rightBlock = (
    <>
      <Text style={styles.name}>{speciesName}</Text>
      {species ? <Text style={styles.scientific}>{species.scientific}</Text> : null}

      <View style={styles.metaRow}>
        <Feather name="clock" size={15} color={colors.textSecondary} />
        <Text style={styles.metaText}>{entry.date}</Text>
      </View>
      <View style={styles.metaRow}>
        <Feather name="map-pin" size={15} color={colors.textSecondary} />
        <Text style={styles.metaText}>{entry.location}</Text>
      </View>

      <SectionTitle small style={styles.notesLabel}>
        Field Notes
      </SectionTitle>
      <View style={styles.notesCard}>
        <Text style={[typography.subtitle, { color: colors.textSecondary }]}>{entry.notes}</Text>
      </View>

      <View style={styles.actions}>
        <Button
          label="Edit"
          variant="outline"
          icon="edit"
          onPress={() =>
            navigation.navigate('Scan', {
              screen: 'SaveObservation',
              params: { fromJournal: true, entryId: entry.id },
            } as never)
          }
          style={styles.actionBtn}
        />
        <Button
          label="Delete"
          variant="outline"
          icon="trash-2"
          onPress={confirmDelete}
          style={styles.actionBtn}
        />
      </View>
    </>
  );

  if (isDesktop) {
    return (
      <AppScreen title="Journal Detail">
        <View style={styles.columns}>
          <View style={styles.leftCol}>{leftBlock}</View>
          <View style={styles.rightCol}>{rightBlock}</View>
        </View>
      </AppScreen>
    );
  }

  return (
    <AppScreen title="Journal Detail">
      {leftBlock}
      {rightBlock}
    </AppScreen>
  );
}
