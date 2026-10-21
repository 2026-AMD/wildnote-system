import { ReactNode, useMemo } from 'react';
import { ScrollView, StyleSheet, View, ViewStyle } from 'react-native';
import { useNavigation } from '@react-navigation/native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { useTabBarSpace } from '../../hooks/useTabBarSpace';
import { useTheme } from '../../theme/useTheme';
import { sizes, spacing } from '../../theme/layout';
import { AppHeader } from './AppHeader';
import { ChatFAB } from './ChatFAB';

type NavState = {
  routes?: Array<{ name: string; state?: NavState }>;
};

/** Tìm route theo tên trong cây navigator hiện tại (kể cả nested) */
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
  /** false = không cuộn (màn hình form gọn) */
  scroll?: boolean;
  /** hiện FAB chatbot (mặc định true) */
  fab?: boolean;
  /** pad thêm dưới cùng (vd: footer pinned) */
  contentBottomSpace?: number;
  /** canh dọc giữa khi nội dung ngắn (màn cảm ơn, thành công…) */
  centerContent?: boolean;
  style?: ViewStyle;
}

/** Scaffold chung cho màn citizen: SafeArea + header + cột giữa 480dp + FAB */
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
}: AppScreenProps) {
  const colors = useTheme().colors;
  const navigation = useNavigation<any>();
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
          maxWidth: sizes.maxContentWidth,
          alignSelf: 'center',
          paddingHorizontal: spacing.xl,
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
    [colors],
  );

  const tabBarSpace = useTabBarSpace();
  const bottomPad = tabBarSpace + spacing.xl + contentBottomSpace;

  /** Back mặc định: về màn trước (màn không có gì để về thì im lặng) */
  const handleBack = () => {
    if (navigation.canGoBack()) navigation.goBack();
  };

  /** Chuông mặc định: mở Notifications (stack hiện tại có màn đó, không thì nhảy Home stack) */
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

      {fab ? <ChatFAB /> : null}
    </View>
  );
}
