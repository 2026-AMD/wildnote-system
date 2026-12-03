// SaveObservation
import { Feather } from '@expo/vector-icons';
import { useEffect, useMemo, useState } from 'react';
import { Image, StyleSheet, Text, TextInput, View } from 'react-native';

import { API_BASE } from '../../api/base';
import { getSpeciesById, speciesImages } from '../../api/mock/mockData';
import {
  createObservationApi,
  imageUriToBase64,
  updateObservationNotesApi,
} from '../../api/mock/mockApi';
import { AppScreen } from '../../components/app/AppScreen';
import { SectionTitle } from '../../components/app/SectionTitle';
import { Button } from '../../components/common/Button';
import { useIsDesktop } from '../../hooks/useIsDesktop';
import { ScanStackScreenProps } from '../../navigation/types';
import { useCitizenStore } from '../../store/citizenStore';
import { useTheme } from '../../theme/useTheme';
import { radius, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';
import { formatObservationDate } from '../../utils/dates';

export default function SaveObservation({
  navigation,
  route,
}: ScanStackScreenProps<'SaveObservation'>) {
  const addObservation = useCitizenStore((s) => s.addObservation);
  const addJournalEntry = useCitizenStore((s) => s.addJournalEntry);
  const journal = useCitizenStore((s) => s.journal);
  const pendingScan = useCitizenStore((s) => s.pendingScan);
  const pickedPhotoUri = useCitizenStore((s) => s.pickedPhotoUri);
  const pickedPhotoBase64 = useCitizenStore((s) => s.pickedPhotoBase64);
  const identification = useCitizenStore((s) => s.identification);

  const fromJournal = !!route.params?.fromJournal;
  const editingEntry = useMemo(
    () =>
      fromJournal
        ? (journal.find((j) => j.id === route.params?.entryId) ?? journal[0] ?? null)
        : null,
    [fromJournal, journal, route.params?.entryId],
  );

  const colors = useTheme().colors;
  const isDesktop = useIsDesktop();
  const styles = useMemo(
    () =>
      StyleSheet.create({
        speciesRow: {
          flexDirection: 'row',
          alignItems: 'center',
          gap: spacing.md,
          marginTop: spacing.sm,
        },
        thumb: {
          width: 48,
          height: 48,
          borderRadius: radius.md,
          backgroundColor: colors.skeleton,
        },
        speciesName: {
          fontFamily: fontFamilies.headingSemi,
          fontSize: 22,
          color: colors.textPrimary,
        },
        scientific: {
          fontFamily: fontFamilies.body,
          fontSize: 12,
          color: colors.textSecondary,
        },
        mapWrap: {
          marginTop: spacing.lg,
          borderRadius: radius.xl,
          overflow: 'hidden',
          height: isDesktop ? 300 : 230,
          backgroundColor: colors.skeleton,
        },
        map: {
          width: '100%',
          height: '100%',
        },
        locateBtn: {
          position: 'absolute',
          right: spacing.md,
          bottom: spacing.md,
          width: 40,
          height: 40,
          borderRadius: 20,
          backgroundColor: '#FFFFFF',
          borderWidth: 1,
          borderColor: colors.border,
          alignItems: 'center',
          justifyContent: 'center',
        },
        columns: {
          flexDirection: 'row',
          gap: spacing.xxl,
          alignItems: 'flex-start',
        },
        leftCol: {
          flex: 1,
        },
        rightCol: {
          width: 400,
        },
        fieldLabel: {
          marginTop: spacing.lg,
        },
        metaRow: {
          flexDirection: 'row',
          alignItems: 'center',
          gap: spacing.sm,
        },
        metaText: {
          fontFamily: fontFamilies.body,
          fontSize: 14,
          color: colors.textPrimary,
        },
        notesBox: {
          marginTop: spacing.xs,
          backgroundColor: colors.surface,
          borderWidth: 1,
          borderColor: colors.border,
          borderRadius: radius.lg,
          padding: spacing.md,
          minHeight: 64,
        },
        notesText: {
          fontFamily: fontFamilies.body,
          fontSize: 14,
          color: colors.textPrimary,
        },
        save: {
          marginTop: spacing.xl,
        },
        cancel: {
          marginTop: spacing.sm,
        },
      }),
    [colors, isDesktop],
  );

  const matchedKey =
    editingEntry?.speciesId ||
    identification?.speciesKey ||
    identification?.species?.speciesKey ||
    'sunflower';
  const species = getSpeciesById(matchedKey);
  const displayName =
    editingEntry?.speciesName || identification?.species?.name || species.common;

  const defaultNotes =
    editingEntry?.notes ||
    identification?.species?.description ||
    'Found near the pond, many flowers in bloom.';
  const [notes, setNotes] = useState(defaultNotes);

  useEffect(() => {
    setNotes(
      editingEntry?.notes ||
        identification?.species?.description ||
        'Found near the pond, many flowers in bloom.',
    );
  }, [editingEntry?.id, editingEntry?.notes, identification?.species?.description]);

  const nowText = editingEntry?.date || formatObservationDate(new Date());
  const locationDisplay =
    editingEntry?.location ||
    identification?.species?.distribution ||
    species.locationText ||
    'Tao Dan Park, District 1';
  const thumbSource = editingEntry?.photos?.[0]
    ? editingEntry.photos[0]
    : pickedPhotoUri
      ? { uri: pickedPhotoUri }
      : (pendingScan?.image ?? species.image);

  const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

  const save = async () => {
    const notesText =
      notes.trim() ||
      identification?.species?.description ||
      `Recorded observation of ${displayName}.`;

    if (fromJournal && editingEntry) {
      addJournalEntry({
        ...editingEntry,
        notes: notesText,
      });
      if (UUID_RE.test(editingEntry.id)) {
        await updateObservationNotesApi(editingEntry.id, notesText);
      }
      navigation.goBack();
      return;
    }

    const now = new Date();
    const photoItem = pickedPhotoUri
      ? ({ uri: pickedPhotoUri } as any)
      : (pendingScan?.image ?? species.image);

    let imageBase64 = pickedPhotoBase64;
    if (!imageBase64 && pickedPhotoUri) {
      try {
        imageBase64 = await imageUriToBase64(pickedPhotoUri);
      } catch {
        imageBase64 = null;
      }
    }
    const scanId =
      identification?.scanId && UUID_RE.test(identification.scanId)
        ? identification.scanId
        : undefined;

    const apiObs = await createObservationApi({
      species_key: matchedKey,
      latitude: 10.7741,
      longitude: 106.6978,
      notes: notesText,
      visibility: 'public',
      scan_id: scanId,
      image_base64: imageBase64,
    });

    const savedPhoto = apiObs?.image_url
      ? ({
          uri: apiObs.image_url.startsWith('http')
            ? apiObs.image_url
            : `${API_BASE}${apiObs.image_url}`,
        } as any)
      : identification?.imageUrl
        ? ({ uri: identification.imageUrl } as any)
        : photoItem;
    const savedId = apiObs?.id ?? `obs-${Date.now()}`;

    addObservation({
      id: savedId,
      speciesId: species.id,
      date: formatObservationDate(now),
      location: locationDisplay,
      status: 'success',
      image: savedPhoto,
    });
    addJournalEntry({
      id: savedId,
      speciesId: species.id,
      speciesName: displayName,
      date: formatObservationDate(now),
      createdAt: now.toISOString(),
      location: locationDisplay,
      notes: notesText,
      photos: [savedPhoto],
    });
    navigation.replace('ObservationSaved', { journal: false });
  };

  const leftBlock = (
    <>
      <View style={styles.speciesRow}>
        <Image source={thumbSource} style={styles.thumb} resizeMode="cover" />
        <View style={{ flex: 1 }}>
          <Text style={styles.speciesName} numberOfLines={1}>{displayName}</Text>
          <Text style={styles.scientific} numberOfLines={1}>{species.scientific}</Text>
        </View>
      </View>

      <View style={styles.mapWrap}>
        <Image source={speciesImages.mapBg} style={styles.map} resizeMode="cover" />
        <View style={styles.locateBtn}>
          <Feather name="navigation" size={16} color={colors.primary} />
        </View>
      </View>
    </>
  );

  const formBlock = (
    <>
      <SectionTitle small style={styles.fieldLabel}>
        Date &amp; Time
      </SectionTitle>
      <View style={styles.metaRow}>
        <Feather name="clock" size={15} color={colors.textSecondary} />
        <Text style={styles.metaText}>{nowText}</Text>
      </View>

      <SectionTitle small style={styles.fieldLabel}>
        Location
      </SectionTitle>
      <View style={styles.metaRow}>
        <Feather name="map-pin" size={15} color={colors.textSecondary} />
        <Text style={styles.metaText}>{locationDisplay}</Text>
      </View>

      <SectionTitle small style={styles.fieldLabel}>
        Notes
      </SectionTitle>
      <TextInput
        style={[styles.notesBox, styles.notesText]}
        value={notes}
        onChangeText={setNotes}
        multiline
        placeholder="Add your field notes about this observation..."
        placeholderTextColor={colors.textMuted}
        textAlignVertical="top"
      />

      <Button label="Save" icon="check" onPress={save} style={styles.save} />
      <Button
        label="Cancel"
        variant="outline"
        onPress={() => navigation.goBack()}
        style={styles.cancel}
      />
    </>
  );

  if (isDesktop) {
    return (
      <AppScreen title="Save observation">
        <View style={styles.columns}>
          <View style={styles.leftCol}>{leftBlock}</View>
          <View style={styles.rightCol}>{formBlock}</View>
        </View>
      </AppScreen>
    );
  }

  return (
    <AppScreen title="Save observation">
      {leftBlock}
      {formBlock}
    </AppScreen>
  );
}
