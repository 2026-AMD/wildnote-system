// TabBar
import { Feather } from '@expo/vector-icons';
import type { BottomTabBarProps } from '@react-navigation/bottom-tabs';
import * as Haptics from 'expo-haptics';
import { useMemo } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { useTheme } from '../theme/useTheme';
import { radius, spacing } from '../theme/layout';
import { useAuthStore } from '../store/authStore';
import { fontFamilies } from '../theme/typography';

console.log('[TabBar] apple-pill v4 loaded');

const TAB_ICONS: Record<string, keyof typeof Feather.glyphMap> = {
  Home: 'home',
  Explore: 'search',
  Scan: 'camera',
  Journal: 'book',
  Profile: 'user',
};

const TAB_LABELS: Record<string, string> = {
  Home: 'Home',
  Explore: 'Explore',
  Scan: 'Scan',
  Journal: 'Journal',
  Profile: 'Profile',
};

function hapticSelection() {
  Haptics.selectionAsync().catch(() => { });
}

export function renderTabBar(props: BottomTabBarProps) {
  return <TabBar {...props} />;
}

export default function TabBar({
  state,
  navigation,
}: BottomTabBarProps) {
  const insets = useSafeAreaInsets();
  const { colors, mode, family } = useTheme();
  const animal = family === 'animal';
  const isGuest = useAuthStore((s) => s.guest);
  const setPaywallOpen = useAuthStore((s) => s.setPaywallOpen);

  const styles = useMemo(
    () =>
      StyleSheet.create({
        wrap: {
          position: 'absolute',
          left: 0,
          right: 0,
          bottom: 0,
          paddingHorizontal: spacing.lg,
          paddingTop: spacing.sm,
        },
        pillHolder: {
          borderRadius: radius.pill,
          shadowColor: mode === 'dark' ? '#000000' : animal ? '#8B5E3C' : '#034001',
          shadowOffset: { width: 0, height: 6 },
          shadowOpacity: mode === 'dark' ? 0.4 : animal ? 0.15 : 0.14,
          shadowRadius: 16,
          elevation: 10,
        },
        pill: {
          flexDirection: 'row',
          alignItems: 'center',
          height: 56,
          borderRadius: radius.pill,
          overflow: 'hidden',
          backgroundColor: animal
            ? mode === 'dark'
              ? 'rgba(139,94,60,0.25)'
              : 'rgba(255,255,255,0.9)'
            : mode === 'dark'
              ? 'rgba(22,36,23,0.94)'
              : 'rgba(255,255,255,0.94)',
          borderWidth: StyleSheet.hairlineWidth,
          borderColor: colors.border,
        },
        tabItem: {
          flex: 1,
          height: 52,
          alignItems: 'center',
          justifyContent: 'center',
          gap: 3,
        },
        tabLabel: {
          fontFamily: fontFamilies.bodyBold,
          fontSize: 10,
          lineHeight: 13,
          color: colors.textMuted,
        },
        tabLabelActive: {
          color: colors.primary,
        },
      }),
    [colors, mode, animal],
  );

  const onPressTab = (
    routeKey: string,
    routeName: string,
    isFocusedTab: boolean,
  ) => {
    if (isGuest && routeName === 'Scan') {
      hapticSelection();
      setPaywallOpen(true);
      return;
    }
    const event = navigation.emit({
      type: 'tabPress',
      target: routeKey,
      canPreventDefault: true,
    });
    if (event.defaultPrevented) return;
    if (!isFocusedTab) {
      hapticSelection();
      navigation.navigate(routeName);
    }
  };

  return (
    <View
      style={[styles.wrap, { paddingBottom: insets.bottom + 8 }]}
      pointerEvents="box-none"
    >
      <View style={styles.pillHolder}>
        <View style={styles.pill}>
          {state.routes.map((route, index) => {
            const isFocused = state.index === index;
            return (
              <Pressable
                key={route.key}
                accessibilityRole="button"
                accessibilityLabel={TAB_LABELS[route.name] ?? route.name}
                accessibilityState={{ selected: isFocused }}
                style={styles.tabItem}
                onPress={() => onPressTab(route.key, route.name, isFocused)}
              >
                <Feather
                  name={TAB_ICONS[route.name] ?? 'circle'}
                  size={22}
                  color={isFocused ? colors.primary : colors.textMuted}
                />
                <Text
                  style={[
                    styles.tabLabel,
                    isFocused && styles.tabLabelActive,
                  ]}
                  numberOfLines={1}
                >
                  {TAB_LABELS[route.name] ?? route.name}
                </Text>
              </Pressable>
            );
          })}
        </View>
      </View>
    </View>
  );
}
