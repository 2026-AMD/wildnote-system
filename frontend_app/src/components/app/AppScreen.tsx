import { ReactNode, useMemo } from 'react';
import { Platform, ScrollView, StyleSheet, View, ViewStyle } from 'react-native';
import type { LayoutChangeEvent, NativeScrollEvent, NativeSyntheticEvent } from 'react-native';
import { useNavigation } from '@react-navigation/native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { useTabBarSpace } from '../../hooks/useTabBarSpace';
import { useIsDesktop } from '../../hooks/useIsDesktop';
import { useTheme } from '../../theme/useTheme';
import { sizes, spacing } from '../../theme/layout';
import { AppHeader } from './AppHeader';
import { ChatFAB } from './ChatFAB';

type NavState = {
  routes?: Array<{ name: string; state?: NavState }>;
};

function hasRoute(state: NavState | undefined, name: string): boolean {
  if (!state?.routes) return false;
  if (state.routes.some((r) => r.name === name)) return true;
  return state.routes.some((r) => hasRoute(r.state, name));
}

interface AppScreenProps {
  children: ReactNode;
  title?: string;
  showBack?: boolean;
  onBack?: () => void;
  showBell?: boolean;
  onBell?: () => void;
  headerRight?: ReactNode;
  scroll?: boolean;
  fab?: boolean;
  contentBottomSpace?: number;
  centerContent?: boolean;
  style?: ViewStyle;
  /** Tùy chọn: theo dõi cuộn (dùng cho phân trang / load-more). */
  onScroll?: (event: NativeSyntheticEvent<NativeScrollEvent>) => void;
  scrollEventThrottle?: number;
  /** Tùy chọn: kích thước nội dung thay đổi (dùng phát hiện nội dung chưa tràn màn hình). */
  onContentSizeChange?: (contentWidth: number, contentHeight: number) => void;
  /** Tùy chọn: kích thước khung scroll thay đổi (dùng phát hiện nội dung chưa tràn màn hình). */
  onLayout?: (event: LayoutChangeEvent) => void;
}

export function AppScreen({
  children,
  title,
  showBack,
  onBack,
  showBell,
  onBell,
  headerRight,
  scroll = true,
  fab = true,
  contentBottomSpace = 0,
  centerContent = false,
  style,
  onScroll,
  scrollEventThrottle = 16,
  onContentSizeChange,
  onLayout,
}: AppScreenProps) {
  const colors = useTheme().colors;
  const navigation = useNavigation<any>();
  const isDesktop = useIsDesktop();
  const styles = useMemo(
    () =>
      StyleSheet.create({
        root: {
          flex: 1,
          backgroundColor: colors.bg,
        },
        safe: {
          flex: 1,
        },
        column: {
          flex: 1,
          width: '100%',
          maxWidth: isDesktop ? sizes.maxContentWidthDesktop : sizes.maxContentWidth,
          alignSelf: 'center',
          paddingHorizontal: isDesktop ? spacing.xxxl : spacing.xl,
        },
        scroll: {
          flex: 1,
        },
        scrollContent: {
          paddingTop: spacing.sm,
        },
        scrollCentered: {
          flexGrow: 1,
          justifyContent: 'center',
        },
        flexFill: {
          flex: 1,
        },
      }),
    [colors, isDesktop],
  );

  const tabBarSpace = useTabBarSpace();
  const bottomPad = tabBarSpace + spacing.xl + contentBottomSpace;

  const handleBack = () => {
    if (navigation.canGoBack()) navigation.goBack();
  };

  const handleBell = () => {
    const state = navigation.getState?.() as NavState | undefined;
    if (hasRoute(state, 'Notifications')) {
      navigation.navigate('Notifications');
    } else {
      navigation.navigate('Home', { screen: 'Notifications' });
    }
  };

  return (
    <View style={[styles.root, style]}>
      <SafeAreaView edges={['top']} style={styles.safe}>
        <View style={styles.column}>
          {title != null ? (
            <AppHeader
              title={title}
              showBack={showBack ?? true}
              onBack={onBack ?? handleBack}
              showBell={showBell ?? true}
              onBell={onBell ?? handleBell}
              right={headerRight}
            />
          ) : null}

          {scroll ? (
            <ScrollView
              style={styles.scroll}
              contentContainerStyle={[
                styles.scrollContent,
                { paddingBottom: bottomPad },
                centerContent && styles.scrollCentered,
              ]}
              showsVerticalScrollIndicator={false}
              keyboardShouldPersistTaps="handled"
              onScroll={onScroll}
              scrollEventThrottle={scrollEventThrottle}
              onContentSizeChange={onContentSizeChange}
              onLayout={onLayout}
            >
              {children}
            </ScrollView>
          ) : (
            <View style={[styles.flexFill, { paddingBottom: bottomPad }]}>
              {children}
            </View>
          )}
        </View>
      </SafeAreaView>

      {/* Web: ẩn chatbot */}
      {fab && Platform.OS !== 'web' ? <ChatFAB /> : null}
    </View>
  );
}
