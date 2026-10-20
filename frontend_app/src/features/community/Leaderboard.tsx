// Leaderboard — bảng xếp hạng tuần, khớp thiết kế
import { Feather } from '@expo/vector-icons';
import { useEffect, useMemo, useState } from 'react';
import { ActivityIndicator, Pressable, StyleSheet, Text, View } from 'react-native';

import { fetchLeaderboard } from '../../api/mock/mockApi';
import { AppScreen } from '../../components/app/AppScreen';
import { EmptyState } from '../../components/app/EmptyState';
import { ErrorState } from '../../components/app/ErrorState';
import { ProfileStackScreenProps } from '../../navigation/types';
import { useTheme } from '../../theme/useTheme';
import { radius, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';
import { LeaderboardUser } from '../../types/app';

export default function Leaderboard({
  navigation,
}: ProfileStackScreenProps<'Leaderboard'>) {
  const [users, setUsers] = useState<LeaderboardUser[] | null>(null);
  const [error, setError] = useState(false);
  const [retryTick, setRetryTick] = useState(0);

  useEffect(() => {
    let alive = true;
    setUsers(null);
    setError(false);
    fetchLeaderboard()
      .then((d) => {
        if (alive) setUsers(d);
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
    },
    weekPill: {
      flexDirection: 'row',
      alignItems: 'center',
      gap: spacing.sm,
      backgroundColor: colors.textPrimary,
      borderRadius: radius.pill,
      paddingHorizontal: spacing.lg,
      paddingVertical: spacing.sm,
    },
    weekText: {
      fontFamily: fontFamilies.bodySemi,
      fontSize: 14,
      color: '#FFFFFF',
    },
    trophy: {
      width: 40,
      height: 40,
      borderRadius: 20,
      backgroundColor: colors.accentSoft,
      alignItems: 'center',
      justifyContent: 'center',
    },
    tagline: {
      fontFamily: fontFamilies.bodySemi,
      fontSize: 11,
      letterSpacing: 1.4,
      color: colors.textMuted,
      marginTop: spacing.lg,
      marginBottom: spacing.md,
      marginLeft: spacing.xs,
    },
    list: {
      gap: spacing.sm,
    },
    row: {
      flexDirection: 'row',
      alignItems: 'center',
      gap: spacing.md,
      backgroundColor: colors.surface,
      borderRadius: radius.xl,
      borderWidth: 1,
      borderColor: colors.border,
      paddingVertical: spacing.md,
      paddingHorizontal: spacing.md,
    },
    rowTop: {
      backgroundColor: colors.primary,
      borderColor: colors.primary,
    },
    rowGap: {
      marginTop: spacing.xs,
    },
    rank: {
      width: 34,
      fontFamily: fontFamilies.bodySemi,
      fontSize: 14,
      color: colors.textSecondary,
    },
    avatar: {
      width: 38,
      height: 38,
      borderRadius: 19,
      backgroundColor: colors.primaryLight,
      alignItems: 'center',
      justifyContent: 'center',
    },
    avatarTop: {
      backgroundColor: '#FFFFFF',
    },
    initials: {
      fontFamily: fontFamilies.bodySemi,
      fontSize: 14,
      color: colors.primary,
    },
    initialsTop: {
      color: colors.primary,
    },
    name: {
      flex: 1,
      fontFamily: fontFamilies.bodyMedium,
      fontSize: 15,
      color: colors.textPrimary,
    },
    xp: {
      fontFamily: fontFamilies.bodySemi,
      fontSize: 13,
      color: colors.textSecondary,
    },
    textOnDark: {
      color: '#FFFFFF',
    },
    xpOnDark: {
      color: colors.primaryLight,
    },
    back: {
      flexDirection: 'row',
      alignItems: 'center',
      justifyContent: 'center',
      gap: spacing.sm,
      marginTop: spacing.xl,
      height: 46,
      borderRadius: radius.pill,
      borderWidth: 1,
      borderColor: colors.border,
      backgroundColor: colors.surface,
    },
    backPressed: {
      backgroundColor: colors.accentSoft,
    },
    backText: {
      fontFamily: fontFamilies.bodyMedium,
      fontSize: 14,
      color: colors.textPrimary,
    },
  }), [colors]);

  return (
    <AppScreen title="Leaderboard">
      <View style={styles.topRow}>
        <Pressable style={styles.weekPill}>
          <Text style={styles.weekText}>This week</Text>
          <Feather name="chevron-down" size={15} color="#FFFFFF" />
        </Pressable>
        <View style={styles.trophy}>
          <Feather name="award" size={20} color={colors.primary} />
        </View>
      </View>

      <Text style={styles.tagline}>GROWING A GREENER COMMUNITY</Text>

      {error ? (
        <ErrorState onRetry={() => setRetryTick((t) => t + 1)} />
      ) : !users ? (
        <ActivityIndicator
          color={colors.primary}
          style={{ marginTop: spacing.xxl }}
        />
      ) : users.length === 0 ? (
        <EmptyState
          icon="award"
          title="No rankings yet"
          message="Start scanning and earning XP to appear on the leaderboard."
        />
      ) : (
        <View style={styles.list}>
          {users.map((u, i) => {
            const isTop = i === 0;
            return (
              <View
                key={u.id}
                style={[styles.row, isTop && styles.rowTop, i > 0 && styles.rowGap]}
              >
                <Text style={[styles.rank, isTop && styles.textOnDark]}>
                  #{i + 1}
                </Text>
                <View style={[styles.avatar, isTop && styles.avatarTop]}>
                  <Text style={[styles.initials, isTop && styles.initialsTop]}>
                    {u.initials}
                  </Text>
                </View>
                <Text style={[styles.name, isTop && styles.textOnDark]}>
                  {u.name}
                </Text>
                <Text style={[styles.xp, isTop && styles.xpOnDark]}>
                  {u.xp} XP
                </Text>
              </View>
            );
          })}
        </View>
      )}

      <Pressable
        onPress={() => navigation.goBack()}
        style={({ pressed }) => [styles.back, pressed && styles.backPressed]}
      >
        <Feather name="arrow-left" size={16} color={colors.textPrimary} />
        <Text style={styles.backText}>Back</Text>
      </Pressable>
    </AppScreen>
  );
}
