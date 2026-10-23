// Settings
import { Feather } from '@expo/vector-icons';
import { useMemo } from 'react';
import { Alert, Pressable, StyleSheet, Text, View } from 'react-native';

import { AppScreen } from '../../components/app/AppScreen';
import { PillTabs } from '../../components/app/PillTabs';
import { useIsDesktop } from '../../hooks/useIsDesktop';
import { ProfileStackScreenProps } from '../../navigation/types';
import { useAuthStore } from '../../store/authStore';
import { useThemeStore } from '../../store/themeStore';
import { useTheme } from '../../theme/useTheme';
import { ThemeMode } from '../../theme/palettes';
import { radius, shadows, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';
import { messageForError } from '../../types/auth';

type RowDef = {
  key: string;
  icon: React.ComponentProps<typeof Feather>['name'];
  label: string;
  onPress: () => void;
  danger?: boolean;
};

const THEME_ITEMS: { key: ThemeMode; label: string }[] = [
  { key: 'light', label: 'Light' },
  { key: 'dark', label: 'Dark' },
  { key: 'system', label: 'System' },
];

export default function Settings({
  navigation,
}: ProfileStackScreenProps<'Settings'>) {
  const signOut = useAuthStore((s) => s.signOut);
  const mode = useThemeStore((s) => s.mode);
  const setMode = useThemeStore((s) => s.setMode);
  const colors = useTheme().colors;
  const isDesktop = useIsDesktop();

  // Web chặn sign-out với tài khoản mới (cooldown 7 ngày) — giữ phiên
  // và báo lý do thay vì out "im lặng" rồi token vẫn sống trên server.
  const handleSignOut = async () => {
    try {
      await signOut();
    } catch (error) {
      Alert.alert(
        'Cannot sign out yet',
        messageForError(error),
        [{ text: 'OK' }],
      );
    }
  };

  const styles = useMemo(
    () =>
      StyleSheet.create({
        group: {
          fontFamily: fontFamilies.bodySemi,
          fontSize: 11,
          letterSpacing: 1.4,
          color: colors.textMuted,
          marginTop: spacing.sm,
          marginBottom: spacing.sm,
          marginLeft: spacing.xs,
        },
        card: {
          backgroundColor: colors.surface,
          borderRadius: radius.xl,
          borderWidth: 1,
          borderColor: colors.border,
          overflow: 'hidden',
          ...shadows.card,
        },
        row: {
          flexDirection: 'row',
          alignItems: 'center',
          gap: spacing.md,
          paddingHorizontal: spacing.md,
          paddingVertical: spacing.md,
        },
        rowBorder: {
          borderBottomWidth: StyleSheet.hairlineWidth,
          borderBottomColor: colors.border,
        },
        rowPressed: {
          backgroundColor: colors.accentSoft,
        },
        iconBox: {
          width: 32,
          height: 32,
          borderRadius: radius.md,
          backgroundColor: colors.primaryLight,
          alignItems: 'center',
          justifyContent: 'center',
        },
        iconBoxDanger: {
          backgroundColor: colors.errorBg,
        },
        appearanceBox: {
          paddingHorizontal: spacing.md,
          paddingVertical: spacing.sm + 2,
          gap: spacing.xs,
        },
        appearanceLabel: {
          fontFamily: fontFamilies.bodyMedium,
          fontSize: 13,
          color: colors.textSecondary,
        },
        rowLabel: {
          flex: 1,
          fontFamily: fontFamilies.bodyMedium,
          fontSize: 14,
          color: colors.textPrimary,
        },
        rowLabelDanger: {
          color: colors.error,
        },
        columns: {
          flexDirection: 'row',
          gap: spacing.lg,
          alignItems: 'flex-start',
        },
        colLeft: {
          width: 340,
        },
        colRight: {
          flex: 1,
        },
        signOut: {
          flexDirection: 'row',
          alignItems: 'center',
          justifyContent: 'center',
          gap: spacing.sm,
          marginTop: spacing.xl,
          height: 48,
          borderRadius: radius.pill,
          borderWidth: 1,
          borderColor: colors.border,
          backgroundColor: colors.surface,
        },
        signOutText: {
          fontFamily: fontFamilies.bodyMedium,
          fontSize: 14,
          color: colors.error,
        },
      }),
    [colors, isDesktop],
  );

  const notImplemented = (label: string) =>
    Alert.alert(label, 'Tính năng này sẽ mở trong bản sau (mock tĩnh).');

  const rows: RowDef[] = [
    { key: 'notif', icon: 'bell', label: 'Notifications', onPress: () => navigation.navigate('Notifications') },
    { key: 'scan', icon: 'clock', label: 'Scan History', onPress: () => navigation.navigate('ScanHistory') },
    { key: 'saved', icon: 'bookmark', label: 'Saved Items', onPress: () => navigation.navigate('SavedItems') },
    { key: 'submit', icon: 'plus-circle', label: 'Submit New Species', onPress: () => navigation.navigate('SubmitSpecies') },
    { key: 'subs', icon: 'inbox', label: 'My Submissions', onPress: () => navigation.navigate('MySubmissions') },
    { key: 'lead', icon: 'award', label: 'Leaderboard', onPress: () => navigation.navigate('Leaderboard') },
    { key: 'privacy', icon: 'lock', label: 'Privacy', onPress: () => notImplemented('Privacy') },
    { key: 'help', icon: 'help-circle', label: 'Help & Support', onPress: () => navigation.navigate('HelpSupport') },
    { key: 'delete', icon: 'trash-2', label: 'Delete Account', onPress: () => navigation.navigate('DeleteAccount'), danger: true },
  ];

  const appearanceBlock = (
    <>
      <Text style={styles.group}>APP APPEARANCE</Text>

      <View style={styles.card}>
        <View style={styles.appearanceBox}>
          <Text style={styles.appearanceLabel}>Theme</Text>
          <PillTabs
            items={THEME_ITEMS}
            value={mode}
            onChange={(k) => setMode(k as ThemeMode)}
          />
        </View>
      </View>
    </>
  );

  const rowsBlock = (
    <>
      <Text style={styles.group}>YOUR WILDNOTE</Text>

      <View style={styles.card}>
        {rows.map((row, i) => (
          <Pressable
            key={row.key}
            onPress={row.onPress}
            style={({ pressed }) => [
              styles.row,
              i < rows.length - 1 && styles.rowBorder,
              pressed && styles.rowPressed,
            ]}
          >
            <View style={[styles.iconBox, row.danger && styles.iconBoxDanger]}>
              <Feather
                name={row.icon}
                size={16}
                color={row.danger ? colors.error : colors.primary}
              />
            </View>
            <Text style={[styles.rowLabel, row.danger && styles.rowLabelDanger]}>
              {row.label}
            </Text>
            <Feather name="chevron-right" size={17} color={colors.textMuted} />
          </Pressable>
        ))}
      </View>
    </>
  );

  const signOutBlock = (
    <Pressable
      onPress={() => void handleSignOut()}
      style={({ pressed }) => [styles.signOut, pressed && styles.rowPressed]}
    >
      <Feather name="log-out" size={17} color={colors.error} />
      <Text style={styles.signOutText}>Sign out (dev)</Text>
    </Pressable>
  );

  if (isDesktop) {
    return (
      <AppScreen title="Setting">
        <View style={styles.columns}>
          <View style={styles.colLeft}>
            {appearanceBlock}
            {signOutBlock}
          </View>
          <View style={styles.colRight}>{rowsBlock}</View>
        </View>
      </AppScreen>
    );
  }

  return (
    <AppScreen title="Setting">
      {appearanceBlock}
      {rowsBlock}
      {signOutBlock}
    </AppScreen>
  );
}
