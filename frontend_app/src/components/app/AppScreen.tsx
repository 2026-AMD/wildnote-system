import { ReactNode } from 'react';
import { ScrollView, StyleSheet, View, ViewStyle } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { useTabBarSpace } from '../../hooks/useTabBarSpace';
import { colors } from '../../theme/colors';
import { sizes, spacing } from '../../theme/layout';
import { AppHeader } from './AppHeader';
import { ChatFAB } from './ChatFAB';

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
  const tabBarSpace = useTabBarSpace();
  const bottomPad = tabBarSpace + spacing.xl + contentBottomSpace;

  return (
    <View style={[styles.root, style]}>
      <SafeAreaView edges={['top']} style={styles.safe}>
        <View style={styles.column}>
          {title != null ? (
            <AppHeader
              title={title}
              showBack={showBack ?? true}
              onBack={onBack}
              showBell={showBell ?? true}
              onBell={onBell}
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

const styles = StyleSheet.create({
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
});
