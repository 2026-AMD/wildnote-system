// TabBar — thanh tab kiểu Apple Music: pill nổi, icon + nhãn bên dưới,
// bấm để chuyển tab. Thay cho GlassTabBar liquid-glass (không blur, không gesture).
import { Feather } from '@expo/vector-icons';
import type { BottomTabBarProps } from '@react-navigation/bottom-tabs';
import * as Haptics from 'expo-haptics';
import { useMemo } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { useTheme } from '../theme/useTheme';
import { radius, spacing } from '../theme/layout';
import { fontFamilies } from '../theme/typography';

console.log('[TabBar] apple-pill v4 loaded');

const TAB_ICONS: Record<string, keyof typeof Feather.glyphMap> = {
  Home: 'home',
  Explore: 'search',
  Scan: 'maximize',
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
  Haptics.selectionAsync().catch(() => {});
}

/** Renderer mặc định — navigator dùng chung */
export function renderTabBar(props: BottomTabBarProps) {
  return <TabBar {...props} />;
}

export default function TabBar({
  state,
  navigation,
}: BottomTabBarProps) {
  const insets = useSafeAreaInsets();
  const { colors, mode } = useTheme();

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
          shadowColor: mode === 'dark' ? '#000000' : '#034001',
          shadowOffset: { width: 0, height: 6 },
          shadowOpacity: mode === 'dark' ? 0.4 : 0.14,
          shadowRadius: 16,
          elevation: 10,
        },
        pill: {
          flexDirection: 'row',
          alignItems: 'center',
          height: 56,
          borderRadius: radius.pill,
          overflow: 'hidden',
          backgroundColor:
            mode === 'dark' ? 'rgba(22,36,23,0.94)' : 'rgba(255,255,255,0.94)',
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
    [colors, mode],
  );

  const onPressTab = (
    routeKey: string,
    routeName: string,
    isFocusedTab: boolean,
  ) => {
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
      {/* holder tách riêng để shadow không bị overflow:hidden của pill cắt (iOS) */}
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
