// JournalDetail — chi tiết 1 entry nhật ký, khớp thiết kế
import { Feather } from '@expo/vector-icons';
import { useMemo } from 'react';
import { Alert, Image, StyleSheet, Text, View } from 'react-native';

import { getSpeciesById } from '../../api/mock/mockData';
import { AppScreen } from '../../components/app/AppScreen';
import { EmptyState } from '../../components/app/EmptyState';
import { SectionTitle } from '../../components/app/SectionTitle';
import { Button } from '../../components/common/Button';
import { JournalStackScreenProps } from '../../navigation/types';
import { useCitizenStore } from '../../store/citizenStore';
import { useTheme } from '../../theme/useTheme';
import { radius, spacing } from '../../theme/layout';
import { fontFamilies, typography } from '../../theme/typography';

export default function JournalDetail({
  navigation,
  route,
}: JournalStackScreenProps<'JournalDetail'>) {
  const journal = useCitizenStore((s) => s.journal);
  const removeJournalEntry = useCitizenStore((s) => s.removeJournalEntry);

  const colors = useTheme().colors;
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
      }),
    [colors],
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
  const species = getSpeciesById(entry.speciesId);

  const confirmDelete = () => {
    Alert.alert('Delete entry?', `${species.common} will be removed.`, [
      { text: 'Cancel', style: 'cancel' },
      {
        text: 'Delete',
        style: 'destructive',
        onPress: () => {
          removeJournalEntry(entry.id);
          navigation.goBack();
        },
      },
    ]);
  };

  return (
    <AppScreen title="Journal Detail">
      <Image source={entry.photos[0]} style={styles.hero} resizeMode="cover" />

      <Text style={styles.name}>{species.common}</Text>
      <Text style={styles.scientific}>{species.scientific}</Text>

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
        <Text style={typography.subtitle}>{entry.notes}</Text>
      </View>

      <View style={styles.photoStrip}>
        {entry.photos.map((p, i) => (
          <Image key={i} source={p} style={styles.photo} resizeMode="cover" />
        ))}
      </View>

      <View style={styles.actions}>
        <Button
          label="Edit"
          variant="outline"
          icon="edit"
          onPress={() =>
            navigation.navigate('Scan', {
              screen: 'SaveObservation',
              params: { fromJournal: true },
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
    </AppScreen>
  );
}
