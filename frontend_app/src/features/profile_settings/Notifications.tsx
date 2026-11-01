// Notifications
import { Feather } from '@expo/vector-icons';
import { useEffect, useMemo, useState } from 'react';
import { ActivityIndicator, StyleSheet, Text, View } from 'react-native';

import { fetchNotifications } from '../../api/mock/mockApi';
import { AppScreen } from '../../components/app/AppScreen';
import { EmptyState } from '../../components/app/EmptyState';
import { ErrorState } from '../../components/app/ErrorState';
import { PillTabs } from '../../components/app/PillTabs';
import { useIsDesktop } from '../../hooks/useIsDesktop';
import { useTheme } from '../../theme/useTheme';
import { radius, shadows, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';
import { NotificationItem } from '../../types/app';

const NOTIF_TABS = [
  { key: 'all', label: 'All' },
  { key: 'alert', label: 'Alerts' },
  { key: 'system', label: 'System' },
];

export default function Notifications() {
  const [all, setAll] = useState<NotificationItem[] | null>(null);
  const [tab, setTab] = useState('all');
  const [error, setError] = useState(false);
  const [retryTick, setRetryTick] = useState(0);
  const isDesktop = useIsDesktop();

  useEffect(() => {
    let alive = true;
    setAll(null);
    setError(false);
    fetchNotifications()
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
      gap: spacing.sm,
      ...(isDesktop && { flexDirection: 'row', flexWrap: 'wrap' }),
    },
    card: {
      flexDirection: 'row',
      alignItems: 'flex-start',
      gap: spacing.md,
      backgroundColor: colors.surface,
      borderRadius: radius.xl,
      borderWidth: 1,
      borderColor: colors.border,
      padding: spacing.md,
      ...shadows.card,
      ...(isDesktop && { flexGrow: 1, flexBasis: '47%' }),
    },
    cardUnread: {
      backgroundColor: colors.accentSoft,
      borderColor: colors.primaryLight,
    },
    iconBox: {
      width: 36,
      height: 36,
      borderRadius: radius.md,
      backgroundColor: colors.accentSoft,
      alignItems: 'center',
      justifyContent: 'center',
    },
    iconBoxUnread: {
      backgroundColor: colors.primaryLight,
    },
    body: {
      flex: 1,
      gap: 2,
    },
    titleRow: {
      flexDirection: 'row',
      alignItems: 'center',
      justifyContent: 'space-between',
      gap: spacing.sm,
    },
    title: {
      flex: 1,
      fontFamily: fontFamilies.bodySemi,
      fontSize: 14,
      color: colors.textPrimary,
    },
    time: {
      fontFamily: fontFamilies.body,
      fontSize: 11,
      color: colors.textMuted,
    },
    subtitle: {
      fontFamily: fontFamilies.body,
      fontSize: 12,
      color: colors.textSecondary,
    },
    dot: {
      width: 8,
      height: 8,
      borderRadius: 4,
      backgroundColor: colors.lime,
      marginTop: 6,
    },
  }), [colors, isDesktop]);

  const list = (all ?? []).filter((n) => tab === 'all' || n.kind === tab);

  return (
    <AppScreen title="Notifications">
      <PillTabs items={NOTIF_TABS} value={tab} onChange={setTab} />

      {all && list.length > 0 ? (
        <Text style={styles.group}>LATEST UPDATES</Text>
      ) : null}

      {error ? (
        <ErrorState onRetry={() => setRetryTick((t) => t + 1)} />
      ) : !all ? (
        <ActivityIndicator
          color={colors.primary}
          style={{ marginTop: spacing.xxl }}
        />
      ) : list.length === 0 ? (
        <EmptyState
          icon="bell"
          title="No notifications here"
          message="Updates about your observations and events will appear here."
        />
      ) : (
        <View style={styles.list}>
          {list.map((n) => (
            <View
              key={n.id}
              style={[styles.card, n.unread && styles.cardUnread]}
            >
              <View style={[styles.iconBox, n.unread && styles.iconBoxUnread]}>
                <Feather
                  name={n.icon as React.ComponentProps<typeof Feather>['name']}
                  size={17}
                  color={n.unread ? colors.primary : colors.textSecondary}
                />
              </View>
              <View style={styles.body}>
                <View style={styles.titleRow}>
                  <Text style={styles.title}>{n.title}</Text>
                  <Text style={styles.time}>{n.time}</Text>
                </View>
                <Text style={styles.subtitle}>{n.subtitle}</Text>
              </View>
              {n.unread ? <View style={styles.dot} /> : null}
            </View>
          ))}
        </View>
      )}
    </AppScreen>
  );
}
