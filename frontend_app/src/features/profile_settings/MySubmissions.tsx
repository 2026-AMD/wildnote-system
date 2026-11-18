// MySubmissions
import { useEffect, useMemo, useState } from 'react';
import { Image, StyleSheet, Text, View } from 'react-native';

import { API_BASE } from '../../api/base';
import { fetchMySpeciesProposalsApi, SpeciesProposalRecord } from '../../api/mock/mockApi';
import { speciesImages } from '../../api/mock/mockData';
import { AppScreen } from '../../components/app/AppScreen';
import { PillTabs } from '../../components/app/PillTabs';
import { useIsDesktop } from '../../hooks/useIsDesktop';
import { ProfileStackScreenProps } from '../../navigation/types';
import { useCitizenStore } from '../../store/citizenStore';
import { useTheme } from '../../theme/useTheme';
import { radius, shadows, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';
import { formatObservationDate } from '../../utils/dates';

const STATUS_TABS = [
  { key: 'pending', label: 'Pending' },
  { key: 'approved', label: 'Approved' },
  { key: 'rejected', label: 'Rejected' },
];

export default function MySubmissions({
  navigation,
}: ProfileStackScreenProps<'MySubmissions'>) {
  const submissions = useCitizenStore((s) => s.submissions);
  const [remoteProposals, setRemoteProposals] = useState<SpeciesProposalRecord[]>([]);
  const [tab, setTab] = useState('pending');
  const isDesktop = useIsDesktop();

  useEffect(() => {
    let cancelled = false;
    void fetchMySpeciesProposalsApi().then((items) => {
      if (!cancelled && items.length > 0) {
        setRemoteProposals(items);
      }
    });
    return () => {
      cancelled = true;
    };
  }, [submissions.length]);

  const mergedSubmissions = useMemo(() => {
    const byId = new Map<string, typeof submissions[number]>();
    for (const local of submissions) {
      byId.set(local.id, local);
    }
    for (const remote of remoteProposals) {
      const existing = byId.get(remote.id);
      const remoteImg = remote.imageUrl
        ? { uri: remote.imageUrl.startsWith('http') ? remote.imageUrl : `${API_BASE}${remote.imageUrl}` }
        : null;
      byId.set(remote.id, {
        id: remote.id,
        name: remote.commonName,
        image: remoteImg ?? existing?.image ?? speciesImages.unknownplant,
        submittedAt: remote.createdAt
          ? formatObservationDate(new Date(remote.createdAt))
          : (existing?.submittedAt ?? 'Submitted recently'),
        status: remote.status,
      });
    }
    return Array.from(byId.values());
  }, [submissions, remoteProposals]);

  const { colors, mode } = useTheme();
  const STATUS_META: Record<string, { label: string; color: string; bg: string }> = {
    pending: {
      label: 'Pending',
      color: mode === 'dark' ? colors.warning : '#8A6A00',
      bg: mode === 'dark' ? 'rgba(208,138,110,0.16)' : '#FFF3CF',
    },
    approved: { label: 'Approved', color: colors.primary, bg: colors.primaryLight },
    rejected: { label: 'Rejected', color: colors.error, bg: colors.errorBg },
  };
  const styles = useMemo(() => StyleSheet.create({
    group: {
      fontFamily: fontFamilies.bodySemi,
      fontSize: 11,
      letterSpacing: 1.4,
      color: colors.textMuted,
      marginTop: spacing.lg,
      marginBottom: spacing.md,
      marginLeft: spacing.xs,
    },
    list: {
      gap: spacing.md,
      ...(isDesktop && { flexDirection: 'row', flexWrap: 'wrap' }),
    },
    card: {
      flexDirection: 'row',
      gap: spacing.md,
      backgroundColor: colors.surface,
      borderRadius: radius.xl,
      borderWidth: 1,
      borderColor: colors.border,
      padding: spacing.md,
      ...shadows.card,
      ...(isDesktop && { flexGrow: 1, flexBasis: '47%' }),
    },
    thumb: {
      width: 76,
      height: 76,
      borderRadius: radius.lg,
      backgroundColor: colors.skeleton,
    },
    cardTexts: {
      flex: 1,
      gap: 3,
    },
    name: {
      fontFamily: fontFamilies.headingSemi,
      fontSize: 17,
      color: colors.textPrimary,
    },
    date: {
      fontFamily: fontFamilies.body,
      fontSize: 12,
      color: colors.textSecondary,
    },
    statusChip: {
      alignSelf: 'flex-start',
      borderRadius: radius.pill,
      paddingHorizontal: spacing.sm,
      paddingVertical: 3,
      marginTop: 4,
    },
    statusText: {
      fontFamily: fontFamilies.bodySemi,
      fontSize: 11,
    },
    empty: {
      alignItems: 'center',
      paddingVertical: spacing.xxl,
    },
    emptyText: {
      fontFamily: fontFamilies.body,
      fontSize: 13,
      color: colors.textMuted,
    },
  }), [colors, isDesktop]);

  const list = mergedSubmissions.filter((s) => s.status === tab);

  return (
    <AppScreen title="My Submissions">
      <PillTabs items={STATUS_TABS} value={tab} onChange={setTab} />

      <Text style={styles.group}>YOUR CONTRIBUTIONS TO WILDNOTE</Text>

      {list.length === 0 ? (
        <View style={styles.empty}>
          <Text style={styles.emptyText}>Nothing here yet.</Text>
        </View>
      ) : (
        <View style={styles.list}>
          {list.map((sub) => {
            const meta = STATUS_META[sub.status];
            return (
              <View key={sub.id} style={styles.card}>
                <Image source={sub.image} style={styles.thumb} resizeMode="cover" />
                <View style={styles.cardTexts}>
                  <Text style={styles.name}>{sub.name}</Text>
                  <Text style={styles.date}>{sub.submittedAt}</Text>
                  <View style={[styles.statusChip, { backgroundColor: meta.bg }]}>
                    <Text style={[styles.statusText, { color: meta.color }]}>
                      {meta.label}
                    </Text>
                  </View>
                </View>
              </View>
            );
          })}
        </View>
      )}
    </AppScreen>
  );
}
