// Event
import { Feather } from '@expo/vector-icons';
import { useNavigation } from '@react-navigation/native';
import { useEffect, useMemo, useState } from 'react';
import { ActivityIndicator, Image, Pressable, StyleSheet, Text, View } from 'react-native';

import { fetchChallenges, fetchEvents } from '../../api/mock/mockApi';
import { AppScreen } from '../../components/app/AppScreen';
import { EmptyState } from '../../components/app/EmptyState';
import { ErrorState } from '../../components/app/ErrorState';
import { PillTabs } from '../../components/app/PillTabs';
import { SectionTitle } from '../../components/app/SectionTitle';
import { useIsDesktop } from '../../hooks/useIsDesktop';
import { useTheme } from '../../theme/useTheme';
import { radius, shadows, spacing } from '../../theme/layout';
import { useRequireAuth } from '../../hooks/useRequireAuth';
import { fontFamilies } from '../../theme/typography';
import { Challenge, EventItem } from '../../types/app';
import { useCitizenStore } from '../../store/citizenStore';

const EVENT_TABS = [
  { key: 'ongoing', label: 'Ongoing' },
  { key: 'upcoming', label: 'Upcoming' },
  { key: 'past', label: 'Past' },
  { key: 'saved', label: 'Saved' },
];

export default function Event() {
  const navigation = useNavigation<any>();
  const [events, setEvents] = useState<EventItem[] | null>(null);
  const [challenges, setChallenges] = useState<Challenge[] | null>(null);
  const [tab, setTab] = useState('ongoing');
  const [error, setError] = useState(false);
  const [retryTick, setRetryTick] = useState(0);
  const savedEvents = useCitizenStore((s) => s.savedEvents);
  const toggleSave = useCitizenStore((s) => s.toggleSaveEvent);
  const joined = useCitizenStore((s) => s.joinedChallenges);
  const toggleJoin = useCitizenStore((s) => s.toggleJoinChallenge);
  const requireAuth = useRequireAuth();
  const isDesktop = useIsDesktop();

  useEffect(() => {
    let alive = true;
    setEvents(null);
    setChallenges(null);
    setError(false);
    Promise.all([fetchEvents(), fetchChallenges()])
      .then(([e, c]) => {
        if (alive) {
          setEvents(e);
          setChallenges(c);
        }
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
      backgroundColor: colors.surface,
      borderRadius: radius.xl,
      borderWidth: 1,
      borderColor: colors.border,
      overflow: 'hidden',
      ...shadows.card,
      ...(isDesktop && { flexGrow: 1, flexBasis: '47%' }),
    },
    image: {
      width: '100%',
      height: 160,
      backgroundColor: colors.skeleton,
    },
    cardBody: {
      padding: spacing.md,
    },
    title: {
      fontFamily: fontFamilies.headingSemi,
      fontSize: 17,
      color: colors.textPrimary,
    },
    metaRow: {
      marginTop: 3,
    },
    meta: {
      fontFamily: fontFamilies.body,
      fontSize: 12,
      color: colors.textSecondary,
    },
    cardActionsRow: {
      flexDirection: 'row',
      alignItems: 'center',
      gap: spacing.sm,
      marginTop: spacing.md,
    },
    scanPill: {
      flexDirection: 'row',
      alignItems: 'center',
      gap: 6,
      backgroundColor: colors.primary,
      borderRadius: radius.pill,
      paddingHorizontal: spacing.md,
      paddingVertical: 7,
    },
    scanText: {
      fontFamily: fontFamilies.bodySemi,
      fontSize: 12,
      color: colors.onPrimary,
    },
    savePill: {
      alignSelf: 'flex-start',
      borderWidth: 1,
      borderColor: colors.primary,
      borderRadius: radius.pill,
      paddingHorizontal: spacing.md,
      paddingVertical: 6,
    },
    savedPill: {
      backgroundColor: colors.primary,
    },
    pressed: {
      opacity: 0.7,
    },
    saveText: {
      fontFamily: fontFamilies.bodySemi,
      fontSize: 12,
      color: colors.primary,
    },
    savedText: {
      color: colors.onPrimary,
    },
    section: {
      marginTop: spacing.xl,
      marginBottom: spacing.md,
    },
    challengeRow: {
      flexDirection: 'row',
      alignItems: 'center',
      gap: spacing.md,
      backgroundColor: colors.accentSoft,
      borderRadius: radius.xl,
      padding: spacing.md,
      ...shadows.card,
    },
    challengeThumb: {
      width: 54,
      height: 54,
      borderRadius: radius.lg,
      backgroundColor: colors.skeleton,
    },
    challengeBody: {
      flex: 1,
      gap: 2,
    },
    challengeTitle: {
      fontFamily: fontFamilies.headingSemi,
      fontSize: 15,
      color: colors.textPrimary,
    },
    challengeSub: {
      fontFamily: fontFamilies.body,
      fontSize: 11,
      color: colors.textSecondary,
    },
    joinPill: {
      backgroundColor: colors.primary,
      borderRadius: radius.pill,
      paddingHorizontal: spacing.lg,
      paddingVertical: 7,
    },
    joinedPill: {
      backgroundColor: colors.surface,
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

  const list =
    events == null
      ? null
      : tab === 'saved'
        ? events.filter((e) => savedEvents[e.id])
        : events.filter((e) => e.status === tab);

  const todayChallenge = (challenges ?? []).find((c) => c.period === 'ongoing');

  return (
    <AppScreen title="Events">
      <PillTabs items={EVENT_TABS} value={tab} onChange={setTab} />

      {error ? (
        <ErrorState onRetry={() => setRetryTick((t) => t + 1)} />
      ) : !list ? (
        <ActivityIndicator
          color={colors.primary}
          style={{ marginTop: spacing.xxl }}
        />
      ) : list.length === 0 ? (
        <EmptyState
          icon="calendar"
          title="No events in this period"
          message="Try another tab — new events are added regularly."
        />
      ) : (
        <View style={styles.list}>
          {list.map((e) => {
            const saved = !!savedEvents[e.id];
            return (
              <View key={e.id} style={styles.card}>
                <Image source={e.image} style={styles.image} resizeMode="cover" />
                <View style={styles.cardBody}>
                  <Text style={styles.title}>{e.title}</Text>
                  <View style={styles.metaRow}>
                    <Text style={styles.meta}>
                      {e.date} • {e.location}
                    </Text>
                  </View>
                  <View style={styles.cardActionsRow}>
                    <Pressable
                      onPress={() => {
                        if (!requireAuth()) return;
                        navigation.navigate('Scan', {
                          screen: 'Camera',
                          params: { eventId: e.id, eventTitle: e.title, eventBonusXp: 100 },
                        });
                      }}
                      style={({ pressed }) => [styles.scanPill, pressed && styles.pressed]}
                    >
                      <Feather name="camera" size={13} color={colors.onPrimary} />
                      <Text style={styles.scanText}>Scan & Earn +100 XP</Text>
                    </Pressable>

                    <Pressable
                      onPress={() => {
                        if (!requireAuth()) return;
                        toggleSave(e.id);
                      }}
                      style={({ pressed }) => [
                        styles.savePill,
                        saved && styles.savedPill,
                        pressed && styles.pressed,
                      ]}
                    >
                      <Text style={[styles.saveText, saved && styles.savedText]}>
                        {saved ? 'Saved' : 'Save'}
                      </Text>
                    </Pressable>
                  </View>
                </View>
              </View>
            );
          })}
        </View>
      )}

      {todayChallenge ? (
        <>
          <SectionTitle style={styles.section}>Today's Challenge</SectionTitle>
          <View style={styles.challengeRow}>
            <Image source={todayChallenge.image} style={styles.challengeThumb} resizeMode="cover" />
            <View style={styles.challengeBody}>
              <Text style={styles.challengeTitle}>{todayChallenge.title}</Text>
              <Text style={styles.challengeSub}>
                {todayChallenge.subtitle} • +{todayChallenge.xp}XP
              </Text>
            </View>
            <Pressable
              onPress={() => {
                if (!requireAuth()) return;
                toggleJoin(todayChallenge.id);
              }}
              style={({ pressed }) => [
                styles.joinPill,
                joined[todayChallenge.id] && styles.joinedPill,
                pressed && styles.pressed,
              ]}
            >
              <Text
                style={[
                  styles.joinText,
                  joined[todayChallenge.id] && styles.joinedText,
                ]}
              >
                {joined[todayChallenge.id] ? 'Joined' : 'Join'}
              </Text>
            </Pressable>
          </View>
        </>
      ) : null}
    </AppScreen>
  );
}
