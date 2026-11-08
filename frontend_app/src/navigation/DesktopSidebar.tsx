// DesktopSidebar
import { Feather } from '@expo/vector-icons';
import type { BottomTabBarProps } from '@react-navigation/bottom-tabs';
import { useMemo, useState } from 'react';
import { Image, Pressable, StyleSheet, Text, View } from 'react-native';

import { useTheme } from '../theme/useTheme';
import { radius, spacing } from '../theme/layout';
import { useAuthStore } from '../store/authStore';
import { useCitizenStore } from '../store/citizenStore';
import { useThemeStore } from '../store/themeStore';
import { fontFamilies } from '../theme/typography';
import { messageForError } from '../types/auth';

export const SIDEBAR_WIDTH = 240;

const NAV_ICONS: Record<string, keyof typeof Feather.glyphMap> = {
  Home: 'home',
  Explore: 'search',
  Scan: 'camera',
  Journal: 'book',
  Profile: 'user',
};

export function renderDesktopSidebar(props: BottomTabBarProps) {
  return <DesktopSidebar {...props} />;
}

export default function DesktopSidebar({ state, navigation }: BottomTabBarProps) {
  const { colors, mode } = useTheme();
  const isGuest = useAuthStore((s) => s.guest);
  const authUser = useAuthStore((s) => s.user);
  const status = useAuthStore((s) => s.status);
  const signOut = useAuthStore((s) => s.signOut);
  const [signingOut, setSigningOut] = useState(false);
  const [signOutError, setSignOutError] = useState<string | null>(null);
  const setPaywallOpen = useAuthStore((s) => s.setPaywallOpen);
  const profile = useCitizenStore((s) => s.profile);
  const setMode = useThemeStore((s) => s.setMode);

  const styles = useMemo(
    () =>
      StyleSheet.create({
        sidebar: {
          position: 'absolute',
          left: 0,
          top: 0,
          bottom: 0,
          width: SIDEBAR_WIDTH,
          backgroundColor: colors.surface,
          borderRightWidth: 1,
          borderColor: colors.border,
          paddingTop: 28,
          paddingBottom: 20,
          paddingHorizontal: 14,
        },
        logoRow: {
          flexDirection: 'row',
          alignItems: 'center',
          gap: 10,
          paddingHorizontal: 8,
          marginBottom: 28,
        },
        logoCircle: {
          width: 34,
          height: 34,
          borderRadius: radius.pill,
          backgroundColor: colors.accentSoft,
          alignItems: 'center',
          justifyContent: 'center',
        },
        logoText: {
          fontFamily: fontFamilies.heading,
          fontSize: 17,
          color: colors.textPrimary,
        },
        nav: {
          gap: 4,
        },
        navRow: {
          flexDirection: 'row',
          alignItems: 'center',
          gap: 12,
          height: 42,
          paddingHorizontal: 12,
          borderRadius: radius.md,
        },
        navRowActive: {
          backgroundColor: colors.accentSoft,
        },
        navRowPressed: {
          opacity: 0.65,
        },
        navLabel: {
          fontFamily: fontFamilies.bodyMedium,
          fontSize: 14,
          color: colors.textSecondary,
        },
        navLabelActive: {
          fontFamily: fontFamilies.bodyBold,
          color: colors.primary,
        },
        spacer: {
          flex: 1,
        },
        divider: {
          height: 1,
          backgroundColor: colors.border,
          marginVertical: 14,
          marginHorizontal: 8,
        },
        themeRow: {
          gap: 8,
          paddingHorizontal: 12,
          marginBottom: 14,
        },
        themeLabel: {
          fontFamily: fontFamilies.bodyMedium,
          fontSize: 11,
          color: colors.textMuted,
        },
        swatches: {
          flexDirection: 'row',
          gap: 8,
        },
        swatch: {
          width: 26,
          height: 26,
          borderRadius: radius.pill,
          alignItems: 'center',
          justifyContent: 'center',
          borderWidth: 1,
          borderColor: colors.border,
        },
        swatchLight: {
          backgroundColor: '#F7FAF1',
        },
        swatchDark: {
          backgroundColor: '#101913',
        },
        swatchActive: {
          borderColor: colors.primary,
          borderWidth: 2,
        },
        userChip: {
          flexDirection: 'row',
          alignItems: 'center',
          gap: 10,
          padding: 8,
          borderRadius: radius.md,
          backgroundColor: colors.bg,
          borderWidth: 1,
          borderColor: colors.border,
        },
        userChipPressed: {
          opacity: 0.7,
        },
        avatar: {
          width: 32,
          height: 32,
          borderRadius: radius.pill,
        },
        userName: {
          fontFamily: fontFamilies.bodyBold,
          fontSize: 13,
          color: colors.textPrimary,
        },
        userRole: {
          fontFamily: fontFamilies.body,
          fontSize: 11,
          color: colors.textMuted,
        },
        logoutRow: {
          marginTop: 10,
        },
        logoutLabel: {
          fontFamily: fontFamilies.bodyMedium,
          fontSize: 14,
          color: colors.error,
        },
        logoutError: {
          marginTop: spacing.xs,
          paddingHorizontal: 8,
          fontSize: 12,
        },
      }),
    [colors],
  );

  const onPressNav = (routeName: string, routeKey: string, isFocused: boolean) => {
    if (isGuest && routeName === 'Scan') {
      setPaywallOpen(true, 'scan');
      return;
    }
    if (!isFocused) navigation.navigate(routeName);
  };

  // Web chặn sign-out với tài khoản mới (SIGN_OUT_RESTRICTED) — giữ phiên
  // và báo lý do inline (Alert.alert là no-op trên react-native-web).
  const handleSignOut = async () => {
    if (signingOut) return;
    setSigningOut(true);
    setSignOutError(null);
    try {
      await signOut();
    } catch (error) {
      setSignOutError(messageForError(error));
    } finally {
      setSigningOut(false);
    }
  };

  return (
    <View style={styles.sidebar}>
      {/* Logo */}
      <View style={styles.logoRow}>
        <View style={styles.logoCircle}>
          <Feather name="feather" size={18} color={colors.primary} />
        </View>
        <Text style={styles.logoText}>Wildnote</Text>
      </View>

      {/* 5 tab chính */}
      <View style={styles.nav}>
        {state.routes.map((route, index) => {
          const isFocused = state.index === index;
          return (
            <Pressable
              key={route.key}
              accessibilityRole="button"
              accessibilityLabel={route.name}
              accessibilityState={{ selected: isFocused }}
              style={({ pressed }) => [
                styles.navRow,
                isFocused && styles.navRowActive,
                pressed && styles.navRowPressed,
              ]}
              onPress={() => onPressNav(route.name, route.key, isFocused)}
            >
              <Feather
                name={NAV_ICONS[route.name] ?? 'circle'}
                size={19}
                color={isFocused ? colors.primary : colors.textSecondary}
              />
              <Text style={[styles.navLabel, isFocused && styles.navLabelActive]}>
                {route.name}
              </Text>
            </Pressable>
          );
        })}
      </View>

      <View style={styles.spacer} />
      <View style={styles.divider} />

      {/* Settings */}
      <Pressable
        accessibilityRole="button"
        style={({ pressed }) => [styles.navRow, pressed && styles.navRowPressed]}
        onPress={() =>
          navigation.navigate('Profile', {
            screen: 'Settings',
            initial: false,
          })
        }
      >
        <Feather name="settings" size={19} color={colors.textSecondary} />
        <Text style={styles.navLabel}>Settings</Text>
      </Pressable>

      {/* Swatch theme light/dark */}
      <View style={styles.themeRow}>
        <Text style={styles.themeLabel}>THEME</Text>
        <View style={styles.swatches}>
          <Pressable
            accessibilityLabel="Light theme"
            style={[styles.swatch, styles.swatchLight, mode === 'light' && styles.swatchActive]}
            onPress={() => setMode('light')}
          >
            <Feather name="sun" size={12} color="#16361E" />
          </Pressable>
          <Pressable
            accessibilityLabel="Dark theme"
            style={[styles.swatch, styles.swatchDark, mode === 'dark' && styles.swatchActive]}
            onPress={() => setMode('dark')}
          >
            <Feather name="moon" size={12} color="#FFFFFF" />
          </Pressable>
        </View>
      </View>

      {/* Chip user → Profile */}
      <Pressable
        accessibilityRole="button"
        style={({ pressed }) => [styles.userChip, pressed && styles.userChipPressed]}
        onPress={() => navigation.navigate('Profile')}
      >
        <Image
          source={profile.avatarUri ? { uri: profile.avatarUri } : profile.avatar}
          style={styles.avatar}
          resizeMode="cover"
        />
        <View style={{ flex: 1 }}>
          <Text numberOfLines={1} style={styles.userName}>
            {isGuest ? 'Guest explorer' : (authUser?.displayName?.trim() || profile.name)}
          </Text>
          <Text style={styles.userRole}>{isGuest ? 'Sign in to sync' : 'Citizen'}</Text>
        </View>
        <Feather name="chevron-right" size={16} color={colors.textMuted} />
      </Pressable>

      {/* Logout — chỉ hiện khi đã đăng nhập */}
      {status === 'authenticated' && (
        <View>
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Log out"
            accessibilityState={{ disabled: signingOut, busy: signingOut }}
            disabled={signingOut}
            style={({ pressed }) => [
              styles.navRow,
              styles.logoutRow,
              pressed && styles.navRowPressed,
            ]}
            onPress={() => void handleSignOut()}
          >
            <Feather name="log-out" size={19} color={colors.error} />
            <Text style={styles.logoutLabel}>
              {signingOut ? 'Signing out…' : 'Log out'}
            </Text>
          </Pressable>
          {signOutError && (
            <Text
              accessibilityRole="alert"
              style={[styles.logoutLabel, styles.logoutError]}
            >
              {signOutError}
            </Text>
          )}
        </View>
      )}
    </View>
  );
}
