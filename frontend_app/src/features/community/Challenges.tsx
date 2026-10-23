// Challenges
import { useEffect, useMemo, useState } from 'react';
import { ActivityIndicator, Image, Pressable, StyleSheet, Text, View } from 'react-native';

import { fetchChallenges } from '../../api/mock/mockApi';
import { AppScreen } from '../../components/app/AppScreen';
import { EmptyState } from '../../components/app/EmptyState';
import { ErrorState } from '../../components/app/ErrorState';
import { PillTabs } from '../../components/app/PillTabs';
import { ProgressBar } from '../../components/app/ProgressBar';
import { useIsDesktop } from '../../hooks/useIsDesktop';
import { useTheme } from '../../theme/useTheme';
import { radius, shadows, spacing } from '../../theme/layout';
import { useRequireAuth } from '../../hooks/useRequireAuth';
import { fontFamilies } from '../../theme/typography';
import { Challenge } from '../../types/app';
import { useCitizenStore } from '../../store/citizenStore';

const PERIOD_TABS = [
  { key: 'ongoing', label: 'Ongoing' },
  { key: 'upcoming', label: 'Upcoming' },
  { key: 'past', label: 'Past' },
  { key: 'completed', label: 'Completed' },
];

export default function Challenges() {
  const [all, setAll] = useState<Challenge[] | null>(null);
  const [tab, setTab] = useState('ongoing');
  const [error, setError] = useState(false);
  const [retryTick, setRetryTick] = useState(0);
  const joined = useCitizenStore((s) => s.joinedChallenges);
  const toggleJoin = useCitizenStore((s) => s.toggleJoinChallenge);
  const requireAuth = useRequireAuth();
  const isDesktop = useIsDesktop();

  useEffect(() => {
    let alive = true;
    setAll(null);
    setError(false);
    fetchChallenges()
      .then((d) => {
        if (alive) setAll(d);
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
    list: {
      gap: spacing.md,
      marginTop: spacing.md,
      ...(isDesktop && { flexDirection: 'row', flexWrap: 'wrap' }),
    },
    card: {
      gap: spacing.md,
      backgroundColor: colors.surface,
      borderRadius: radius.xl,
      borderWidth: 1,
      borderColor: colors.border,
      padding: spacing.md,
      ...shadows.card,
      ...(isDesktop && {
        flexDirection: 'column',
        flexGrow: 1,
        flexBasis: '31%',
        maxWidth: '32.5%',
      }),
    },
    thumb: {
      borderRadius: radius.lg,
      backgroundColor: colors.skeleton,
      ...(isDesktop ? { width: '100%', height: 140 } : { width: 84, height: 104 }),
    },
    body: {
      flex: 1,
      gap: 3,
    },
    headRow: {
      flexDirection: 'row',
      alignItems: 'center',
      justifyContent: 'space-between',
      gap: spacing.sm,
    },
    title: {
      flex: 1,
      fontFamily: fontFamilies.headingSemi,
      fontSize: 16,
      color: colors.textPrimary,
    },
    xp: {
      fontFamily: fontFamilies.bodySemi,
      fontSize: 13,
      color: colors.lime,
    },
    subtitle: {
      fontFamily: fontFamilies.body,
      fontSize: 12,
      color: colors.textSecondary,
    },
    daysLeft: {
      fontFamily: fontFamilies.bodyMedium,
      fontSize: 11,
      color: colors.textMuted,
      marginBottom: 2,
    },
    cardFooter: {
      flexDirection: 'row',
      alignItems: 'center',
      justifyContent: 'space-between',
      marginTop: spacing.sm,
    },
    progressText: {
      fontFamily: fontFamilies.bodyMedium,
      fontSize: 12,
      color: colors.textSecondary,
    },
    joinPill: {
      backgroundColor: colors.primary,
      borderRadius: radius.pill,
      paddingHorizontal: spacing.lg,
      paddingVertical: 6,
    },
    joinedPill: {
      backgroundColor: colors.primaryLight,
    },
    pressed: {
      opacity: 0.7,
    },
    joinText: {
      fontFamily: fontFamilies.bodySemi,
      fontSize: 12,
      color: colors.onPrimary,
    },
    joinedText: {
      color: colors.primary,
    },
  }), [colors, isDesktop]);

  const list = (all ?? []).filter(
    (c) => c.period === tab || (tab === 'completed' && c.period === 'past' && c.progress >= c.total),
  );

  return (
    <AppScreen title="Challenges">
      <PillTabs items={PERIOD_TABS} value={tab} onChange={setTab} />

      {error ? (
        <ErrorState onRetry={() => setRetryTick((t) => t + 1)} />
      ) : !all ? (
        <ActivityIndicator
          color={colors.primary}
          style={{ marginTop: spacing.xxl }}
        />
      ) : list.length === 0 ? (
        <EmptyState
          icon="zap"
          title="No challenges in this period"
          message="Try another tab — new challenges are added regularly."
        />
      ) : (
        <View style={styles.list}>
          {list.map((c) => {
            const isJoined = !!joined[c.id];
            return (
              <View key={c.id} style={styles.card}>
                <Image source={c.image} style={styles.thumb} resizeMode="cover" />
                <View style={styles.body}>
                  <View style={styles.headRow}>
                    <Text style={styles.title}>{c.title}</Text>
                    <Text style={styles.xp}>+{c.xp}XP</Text>
                  </View>
                  <Text style={styles.subtitle}>{c.subtitle}</Text>
                  {c.daysLeft ? (
                    <Text style={styles.daysLeft}>{c.daysLeft}</Text>
                  ) : null}
                  <ProgressBar progress={c.total > 0 ? c.progress / c.total : 0} />
                  <View style={styles.cardFooter}>
                    <Text style={styles.progressText}>
                      {c.progress}/{c.total}
                    </Text>
                    <Pressable
                      onPress={() => {
                        if (!requireAuth()) return;
                        toggleJoin(c.id);
                      }}
                      style={({ pressed }) => [
                        styles.joinPill,
                        isJoined && styles.joinedPill,
                        pressed && styles.pressed,
                      ]}
                    >
                      <Text style={[styles.joinText, isJoined && styles.joinedText]}>
                        {isJoined ? 'Joined' : 'Join'}
                      </Text>
                    </Pressable>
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
