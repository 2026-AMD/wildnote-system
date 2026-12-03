// IdentificationResult — Hiển thị kết quả AI Scan (Online & Offline) đồng bộ đầy đủ với Species Catalog
import { Feather } from '@expo/vector-icons';
import { useEffect, useMemo, useState } from 'react';
import { Image, Pressable, StyleSheet, Text, View } from 'react-native';

import { fetchSpeciesDetail } from '../../api/mock/mockApi';
import { getSpeciesById } from '../../api/mock/mockData';
import { AppScreen } from '../../components/app/AppScreen';
import { SectionTitle } from '../../components/app/SectionTitle';
import { Button } from '../../components/common/Button';
import { useIsDesktop } from '../../hooks/useIsDesktop';
import { ScanStackScreenProps } from '../../navigation/types';
import { useCitizenStore } from '../../store/citizenStore';
import { useSavedItemsStore } from '../../store/savedItemsStore';
import { useTheme } from '../../theme/useTheme';
import { radius, spacing } from '../../theme/layout';
import { fontFamilies, useTypography } from '../../theme/typography';
import { Species } from '../../types/app';
import { formatObservationDate } from '../../utils/dates';

export default function IdentificationResult({
  navigation,
}: ScanStackScreenProps<'IdentificationResult'>) {
  const addJournalEntry = useCitizenStore((s) => s.addJournalEntry);
  const pickedPhotoUri = useCitizenStore((s) => s.pickedPhotoUri);
  const identification = useCitizenStore((s) => s.identification);
  const setIdentification = useCitizenStore((s) => s.setIdentification);
  const lastCompletedChallenge = useCitizenStore((s) => s.lastCompletedChallenge);
  const setLastCompletedChallenge = useCitizenStore((s) => s.setLastCompletedChallenge);
  const savedScans = useSavedItemsStore((s) => s.savedScans);
  const toggleSaveScan = useSavedItemsStore((s) => s.toggleSaveScan);

  useEffect(() => {
    return () => {
      setLastCompletedChallenge(null);
    };
  }, [setLastCompletedChallenge]);

  const [selectedCandidateIdx, setSelectedCandidateIdx] = useState(0);
  const [catalogSpecies, setCatalogSpecies] = useState<Species | null>(null);

  const predictions = identification?.predictions ?? [];
  const activePrediction = predictions[selectedCandidateIdx] ?? null;
  const detail =
    (selectedCandidateIdx === 0 ? identification?.species : activePrediction?.species) ??
    activePrediction?.species ??
    identification?.species ??
    null;

  const speciesId = detail?.speciesKey || activePrediction?.speciesKey || identification?.speciesKey || '';

  // Đồng bộ trực tiếp với Species Catalog (PostgreSQL / Admin) để lấy ảnh tham chiếu & thông tin mới nhất
  useEffect(() => {
    let alive = true;
    if (!speciesId) {
      setCatalogSpecies(null);
      return;
    }
    setCatalogSpecies(getSpeciesById(speciesId));
    fetchSpeciesDetail(speciesId)
      .then((liveData) => {
        if (alive && liveData) {
          setCatalogSpecies(liveData);
        }
      })
      .catch(() => {
        // Khi offline vẫn giữ dữ liệu từ getSpeciesById(speciesId) & species_data.json
      });
    return () => {
      alive = false;
    };
  }, [speciesId]);

  const colors = useTheme().colors;
  const typography = useTypography();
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
          backgroundColor: 'rgba(255,255,255,0.92)',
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
          fontFamily: fontFamilies.bodyMedium,
          fontSize: 14,
          fontStyle: 'italic',
          color: colors.textSecondary,
        },
        speciesKeyText: {
          marginTop: 2,
          fontFamily: fontFamilies.body,
          fontSize: 12,
          color: colors.textMuted,
        },
        tags: {
          flexDirection: 'row',
          flexWrap: 'wrap',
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
        catalogRefCard: {
          marginTop: spacing.lg,
          padding: spacing.md,
          borderRadius: radius.lg,
          backgroundColor: colors.surface,
          borderWidth: 1,
          borderColor: colors.border,
          flexDirection: 'row',
          alignItems: 'center',
          gap: spacing.md,
        },
        catalogThumb: {
          width: 68,
          height: 68,
          borderRadius: radius.md,
          backgroundColor: colors.skeleton,
        },
        catalogInfoCol: {
          flex: 1,
        },
        catalogBadge: {
          fontFamily: fontFamilies.bodySemi,
          fontSize: 11,
          color: colors.primary,
          textTransform: 'uppercase',
          letterSpacing: 0.6,
        },
        catalogTitle: {
          fontFamily: fontFamilies.bodySemi,
          fontSize: 15,
          color: colors.textPrimary,
          marginTop: 2,
        },
        catalogSub: {
          fontFamily: fontFamilies.body,
          fontSize: 12,
          color: colors.textSecondary,
          marginTop: 2,
        },
        infoCard: {
          marginTop: spacing.lg,
          padding: spacing.lg,
          borderRadius: radius.lg,
          backgroundColor: colors.surface,
          borderWidth: 1,
          borderColor: colors.border,
          gap: spacing.md,
        },
        infoRow: {
          gap: 4,
        },
        infoLabel: {
          fontFamily: fontFamilies.bodySemi,
          fontSize: 12,
          color: colors.textPrimary,
          textTransform: 'uppercase',
          letterSpacing: 0.5,
        },
        warningBox: {
          marginTop: spacing.md,
          padding: spacing.md,
          borderRadius: radius.md,
          backgroundColor: colors.errorBg,
          flexDirection: 'row',
          alignItems: 'flex-start',
          gap: spacing.sm,
        },
        candidatesWrap: {
          marginTop: spacing.xl,
          gap: spacing.sm,
        },
        candidateItem: {
          flexDirection: 'row',
          alignItems: 'center',
          justifyContent: 'space-between',
          paddingVertical: spacing.sm,
          paddingHorizontal: spacing.md,
          borderRadius: radius.md,
          borderWidth: 1,
          borderColor: colors.border,
          backgroundColor: colors.surface,
        },
        candidateItemActive: {
          borderColor: colors.primary,
          backgroundColor: colors.primaryLight,
        },
        candidateName: {
          fontFamily: fontFamilies.bodyMedium,
          fontSize: 14,
          color: colors.textPrimary,
          flex: 1,
        },
        candidateScore: {
          fontFamily: fontFamilies.bodySemi,
          fontSize: 13,
          color: colors.primary,
          marginLeft: spacing.sm,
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

  const fallbackSpecies = catalogSpecies ?? getSpeciesById(speciesId || 'sunflower');
  const displayName = catalogSpecies?.common || detail?.name || 'No reliable match';
  const scientificName =
    catalogSpecies?.scientific ||
    detail?.scientificName ||
    (detail?.name?.includes(' — ') ? detail.name.split(' — ')[0] : '');
  const rawConfidence =
    activePrediction?.similarity ?? identification?.confidence ?? 0;
  const confidence = Math.round(
    rawConfidence <= 1 ? rawConfidence * 100 : rawConfidence,
  );
  const saved = speciesId ? !!savedScans[speciesId] : false;
  const isOfflineMode = identification?.mode === 'offline';

  const photoSource = pickedPhotoUri
    ? { uri: pickedPhotoUri }
    : fallbackSpecies.image;

  const catalogReferenceImage = detail?.imageUrl
    ? { uri: detail.imageUrl }
    : fallbackSpecies.image;

  const overviewText =
    catalogSpecies?.overview ||
    detail?.description ||
    'No detailed species record is available for this result.';
  const colorText = detail?.color || catalogSpecies?.quickFacts || '';
  const habitatText = catalogSpecies?.habitat || detail?.habitat || '';
  const distributionText =
    detail?.distribution || catalogSpecies?.locationText || 'Việt Nam';
  const warningText = detail?.warning || catalogSpecies?.warning || '';

  const selectCandidate = (index: number) => {
    setSelectedCandidateIdx(index);
    const chosen = predictions[index];
    if (chosen && identification) {
      setIdentification({
        ...identification,
        matched: true,
        confidence: chosen.similarity,
        speciesKey: chosen.speciesKey,
        species: chosen.species,
      });
    }
  };

  const saveToJournal = () => {
    const now = new Date();
    const photoItem = pickedPhotoUri
      ? ({ uri: pickedPhotoUri } as any)
      : fallbackSpecies.image;
    addJournalEntry({
      id: `jr-${Date.now()}`,
      speciesId: speciesId || undefined,
      speciesName: displayName,
      date: formatObservationDate(now),
      createdAt: now.toISOString(),
      location: distributionText,
      notes: overviewText,
      photos: [photoItem],
    });
    navigation.replace('ObservationSaved', { journal: true });
  };

  const tagItems = [
    identification?.matched ? 'AI Verified Match' : 'Top AI Candidate',
    isOfflineMode ? 'Offline On-Device AI' : 'Online Cloud + ViT AI',
    ...(catalogSpecies?.tags ?? []),
  ];

  const leftBlock = (
    <>
      <View style={styles.imageWrap}>
        <Image source={photoSource} style={styles.image} resizeMode="cover" />
        <View style={styles.confidence}>
          <Feather
            name={isOfflineMode ? 'cpu' : 'check-circle'}
            size={13}
            color={colors.primary}
          />
          <Text style={styles.confidenceText}>
            {`${confidence}% confidence · ${isOfflineMode ? 'Offline AI' : 'Online AI'}`}
          </Text>
        </View>
      </View>

      {lastCompletedChallenge ? (
        <View style={{ backgroundColor: '#F0FDF4', borderColor: '#84CC16', borderWidth: 1.5, borderRadius: 16, padding: 14, marginBottom: 14, flexDirection: 'row', alignItems: 'center', gap: 12 }}>
          <Feather name="award" size={26} color="#4D7C0F" />
          <View style={{ flex: 1 }}>
            <Text style={{ fontFamily: fontFamilies.headingSemi, fontSize: 15, color: '#14532D' }}>
              🎉 Hoàn thành thử thách!
            </Text>
            <Text style={{ fontFamily: fontFamilies.body, fontSize: 13, color: '#166534', marginTop: 2 }}>
              {lastCompletedChallenge.title} (+{lastCompletedChallenge.xp} XP)
            </Text>
          </View>
        </View>
      ) : null}

      <Text style={styles.name}>{displayName}</Text>
      {scientificName ? (
        <Text style={styles.scientific}>{scientificName}</Text>
      ) : null}
      {speciesId ? (
        <Text style={styles.speciesKeyText}>{`Catalog ID: ${speciesId}`}</Text>
      ) : null}

      <View style={styles.tags}>
        {tagItems.map((tag, i) => (
          <View key={`${tag}-${i}`} style={[styles.tag, i === 0 && styles.tagDark]}>
            <Text style={[styles.tagText, i === 0 && styles.tagTextDark]}>
              {tag}
            </Text>
          </View>
        ))}
      </View>

      {speciesId ? (
        <View style={styles.catalogRefCard}>
          <Image
            source={catalogReferenceImage}
            style={styles.catalogThumb}
            resizeMode="cover"
          />
          <View style={styles.catalogInfoCol}>
            <Text style={styles.catalogBadge}>Species Catalog Reference</Text>
            <Text style={styles.catalogTitle} numberOfLines={1}>
              {displayName}
            </Text>
            <Text style={styles.catalogSub} numberOfLines={2}>
              {distributionText}
            </Text>
          </View>
        </View>
      ) : null}

      <View style={styles.infoCard}>
        <View style={styles.infoRow}>
          <Text style={styles.infoLabel}>Mô tả & Đặc điểm sinh học (Overview)</Text>
          <Text style={[typography.subtitle, { color: colors.textSecondary }]}>
            {overviewText}
          </Text>
        </View>

        {colorText ? (
          <View style={styles.infoRow}>
            <Text style={styles.infoLabel}>Hình thái & Màu sắc (Appearance)</Text>
            <Text style={[typography.subtitle, { color: colors.textSecondary }]}>
              {colorText}
            </Text>
          </View>
        ) : null}

        {habitatText ? (
          <View style={styles.infoRow}>
            <Text style={styles.infoLabel}>Môi trường sống (Habitat)</Text>
            <Text style={[typography.subtitle, { color: colors.textSecondary }]}>
              {habitatText}
            </Text>
          </View>
        ) : null}

        {distributionText ? (
          <View style={styles.infoRow}>
            <Text style={styles.infoLabel}>Phân bố (Distribution)</Text>
            <Text style={[typography.subtitle, { color: colors.textSecondary }]}>
              {distributionText}
            </Text>
          </View>
        ) : null}

        {detail?.conservationStatus ? (
          <View style={styles.infoRow}>
            <Text style={styles.infoLabel}>Tình trạng bảo tồn (Conservation)</Text>
            <Text style={[typography.subtitle, { color: colors.textSecondary }]}>
              {detail.conservationStatus}
            </Text>
          </View>
        ) : null}
      </View>

      {warningText ? (
        <View style={styles.warningBox}>
          <Feather name="alert-triangle" size={18} color={colors.error} />
          <Text style={[typography.subtitle, { color: colors.error, flex: 1 }]}>
            {`Lưu ý an toàn: ${warningText}`}
          </Text>
        </View>
      ) : null}

      {predictions.length > 1 ? (
        <View style={styles.candidatesWrap}>
          <SectionTitle small>Top AI Matches (Chạm để xem loài)</SectionTitle>
          {predictions.map((prediction, idx) => {
            const pct = Math.round(
              prediction.similarity <= 1
                ? prediction.similarity * 100
                : prediction.similarity,
            );
            const isSelected = idx === selectedCandidateIdx;
            return (
              <Pressable
                key={`${prediction.speciesKey}-${idx}`}
                onPress={() => selectCandidate(idx)}
                style={[
                  styles.candidateItem,
                  isSelected && styles.candidateItemActive,
                ]}
              >
                <Text style={styles.candidateName}>
                  {`#${idx + 1}  ${prediction.species?.name ?? prediction.speciesKey}`}
                </Text>
                <Text style={styles.candidateScore}>{`${pct}%`}</Text>
              </Pressable>
            );
          })}
        </View>
      ) : null}
    </>
  );

  const actionsBlock = (
    <>
      <Button
        label="Confirm Species"
        onPress={() => navigation.navigate('SaveObservation', {})}
        disabled={!detail}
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
        disabled={!detail}
        style={styles.btn}
      />
      <Button
        label={saved ? 'Saved' : 'Save result'}
        variant="outline"
        icon="bookmark"
        disabled={!detail}
        onPress={() =>
          detail &&
          toggleSaveScan({
            speciesId,
            common: displayName,
            scientific: scientificName || detail.speciesKey,
            confidence,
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
