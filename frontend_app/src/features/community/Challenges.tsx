// Challenges
import { Feather } from '@expo/vector-icons';
import { useNavigation } from '@react-navigation/native';
import { useEffect, useMemo, useState } from 'react';
import { ActivityIndicator, Alert, Image, Pressable, StyleSheet, Text, View } from 'react-native';

import { API_BASE } from '../../api/base';
import { createApiClient } from '../../api/client';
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
  { key: 'ongoing', label: 'Đang diễn ra' },
  { key: 'completed', label: 'Đã hoàn thành' },
  { key: 'upcoming', label: 'Sắp tới' },
  { key: 'past', label: 'Đã qua' },
];

export default function Challenges() {
  const [all, setAll] = useState<Challenge[] | null>(null);
  const [tab, setTab] = useState('ongoing');
  const [error, setError] = useState(false);
  const [retryTick, setRetryTick] = useState(0);

  const navigation = useNavigation<any>();
  const requireAuth = useRequireAuth();
  const isDesktop = useIsDesktop();
  const apiClient = useMemo(() => createApiClient(API_BASE), []);

  const joined = useCitizenStore((s) => s.joinedChallenges);
  const toggleJoin = useCitizenStore((s) => s.toggleJoinChallenge);
  const activeChallenge = useCitizenStore((s) => s.activeChallenge);
  const setActiveChallenge = useCitizenStore((s) => s.setActiveChallenge);
  const completedChallenges = useCitizenStore((s) => s.completedChallenges);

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
    activeCardBorder: {
      borderColor: colors.primary,
      borderWidth: 2,
    },
    activeBanner: {
      flexDirection: 'row',
      alignItems: 'center',
      gap: 6,
      backgroundColor: colors.primaryLight,
      paddingHorizontal: spacing.sm,
      paddingVertical: 4,
      borderRadius: radius.md,
      marginBottom: 2,
    },
    activeBannerText: {
      fontFamily: fontFamilies.bodySemi,
      fontSize: 11,
      color: colors.primary,
    },
    thumb: {
      borderRadius: radius.lg,
      backgroundColor: colors.skeleton,
      ...(isDesktop ? { width: '100%', height: 140 } : { width: 84, height: 104 }),
    },
    body: {
      flex: 1,
      gap: 4,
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
      fontWeight: '700',
    },
    targetBadge: {
      alignSelf: 'flex-start',
      backgroundColor: '#E8F5E9',
      paddingHorizontal: 8,
      paddingVertical: 2,
      borderRadius: radius.pill,
      marginVertical: 2,
    },
    targetBadgeText: {
      fontFamily: fontFamilies.bodySemi,
      fontSize: 11,
      color: '#1B5E20',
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
      gap: spacing.sm,
    },
    progressText: {
      fontFamily: fontFamilies.bodyMedium,
      fontSize: 12,
      color: colors.textSecondary,
    },
    actionBtn: {
      backgroundColor: colors.primary,
      borderRadius: radius.pill,
      paddingHorizontal: spacing.md,
      paddingVertical: 8,
      flexDirection: 'row',
      alignItems: 'center',
      gap: 6,
    },
    actionBtnActive: {
      backgroundColor: '#2E7D32',
    },
    actionBtnCompleted: {
      backgroundColor: '#E0E0E0',
    },
    pressed: {
      opacity: 0.75,
    },
    actionText: {
      fontFamily: fontFamilies.bodySemi,
      fontSize: 12,
      color: colors.onPrimary,
      fontWeight: '600',
    },
    completedText: {
      color: '#757575',
    },
  }), [colors, isDesktop]);

  const handleJoinAndScan = async (c: Challenge) => {
    if (!requireAuth()) return;

    if (completedChallenges[c.id]) {
      Alert.alert('Thử thách đã hoàn thành', `Bạn đã nhận +${c.xp} XP cho thử thách này rồi!`);
      return;
    }

    // Mark as active challenge in state
    setActiveChallenge({
      id: c.id,
      title: c.title,
      targetSpeciesKey: c.targetSpeciesKey || null,
      rewardXp: c.xp,
    });

    if (!joined[c.id]) {
      toggleJoin(c.id);
    }

    // Record participation on backend
    try {
      await apiClient.post(`/challenges/${c.id}/join`);
    } catch {
      // Non-blocking fallback
    }

    // Direct user straight to scan screen
    navigation.navigate('Scan');
  };

  const list = (all ?? []).filter((c) => {
    const isCompleted = !!completedChallenges[c.id];
    if (tab === 'completed') {
      return isCompleted || c.period === 'completed' || (c.period === 'past' && c.progress >= c.total);
    }
    if (tab === 'ongoing') {
      return c.period === 'ongoing' && !isCompleted;
    }
    return c.period === tab;
  });

  return (
    <AppScreen title="Thử thách & Nhiệm vụ">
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
          title="Chưa có thử thách trong mục này"
          message="Hãy quay lại sau hoặc kiểm tra các mục khác để nhận thử thách mới!"
        />
      ) : (
        <View style={styles.list}>
          {list.map((c) => {
            const isCompleted = !!completedChallenges[c.id];
            const isActive = activeChallenge?.id === c.id;

            return (
              <View key={c.id} style={[styles.card, isActive && styles.activeCardBorder]}>
                {isActive && (
                  <View style={styles.activeBanner}>
                    <Feather name="crosshair" size={13} color={colors.primary} />
                    <Text style={styles.activeBannerText}>Đang thực hiện thử thách này</Text>
                  </View>
                )}
                <Image source={c.image} style={styles.thumb} resizeMode="cover" />
                <View style={styles.body}>
                  <View style={styles.headRow}>
                    <Text style={styles.title}>{c.title}</Text>
                    <Text style={styles.xp}>+{c.xp} XP</Text>
                  </View>

                  {/* Target Species Badge */}
                  <View style={styles.targetBadge}>
                    <Text style={styles.targetBadgeText}>
                      🎯 Mục tiêu: {c.targetSpeciesKey ? c.targetSpeciesKey.toUpperCase() : 'Bất kỳ loài nào'}
                    </Text>
                  </View>

                  <Text style={styles.subtitle}>{c.subtitle}</Text>
                  {c.daysLeft ? (
                    <Text style={styles.daysLeft}>{c.daysLeft}</Text>
                  ) : null}

                  <ProgressBar progress={isCompleted ? 1 : (c.total > 0 ? c.progress / c.total : 0)} />

                  <View style={styles.cardFooter}>
                    <Text style={styles.progressText}>
                      {isCompleted ? `${c.total}/${c.total}` : `${c.progress}/${c.total}`}
                    </Text>

                    <Pressable
                      onPress={() => handleJoinAndScan(c)}
                      style={({ pressed }) => [
                        styles.actionBtn,
                        isActive && styles.actionBtnActive,
                        isCompleted && styles.actionBtnCompleted,
                        pressed && styles.pressed,
                      ]}
                    >
                      <Feather
                        name={isCompleted ? 'check-circle' : isActive ? 'camera' : 'play-circle'}
                        size={14}
                        color={isCompleted ? '#757575' : colors.onPrimary}
                      />
                      <Text style={[styles.actionText, isCompleted && styles.completedText]}>
                        {isCompleted
                          ? 'Đã xong ✓'
                          : isActive
                          ? 'Quét ngay'
                          : 'Tham gia & Quét'}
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
