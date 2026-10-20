import { useMemo } from 'react';
import {
  KeyboardAvoidingView,
  Platform,
  ScrollView,
  StyleSheet,
  View,
  ViewStyle,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { useContentWidth } from '../../hooks/useContentWidth';
import { useTheme } from '../../theme/useTheme';
import { sizes, spacing } from '../../theme/layout';
import { Logo } from './Logo';

interface AuthLayoutProps {
  children: React.ReactNode;
  scroll?: boolean;
  logoColor?: string;
  logoUppercase?: boolean;
  footer?: React.ReactNode;
  contentStyle?: ViewStyle;
}

export function AuthLayout({
  children,
  scroll = true,
  logoColor,
  logoUppercase = true,
  footer,
  contentStyle,
}: AuthLayoutProps) {
  // phone: full width; tablet/laptop: thu về cột giữa (maxContentWidth + padding)
  const columnWidth = useContentWidth() + sizes.screenPaddingX * 2;
  const colors = useTheme().colors;
  const styles = useMemo(() => StyleSheet.create({
  safe: {
    flex: 1,
    backgroundColor: colors.bg,
  },
  logoWrap: {
    paddingHorizontal: sizes.screenPaddingX,
    paddingTop: spacing.lg,
    paddingBottom: spacing.sm,
  },
  scrollHost: {
    flex: 1,
  },
  scrollContent: {
    paddingHorizontal: sizes.screenPaddingX,
    paddingBottom: spacing.huge,
    flexGrow: 1,
  },
  content: {
    paddingHorizontal: sizes.screenPaddingX,
    paddingBottom: spacing.huge,
  },
  flex: {
    flex: 1,
    justifyContent: 'center',
  },
  footer: {
    paddingHorizontal: sizes.screenPaddingX,
    paddingBottom: spacing.md,
    paddingTop: spacing.sm,
  },
}), [colors]);
  const resolvedLogoColor = logoColor ?? colors.primary;
  const column: ViewStyle = {
    maxWidth: columnWidth,
    width: '100%',
    alignSelf: 'center',
  };

  return (
    <SafeAreaView style={styles.safe} edges={['top', 'bottom']}>
      <KeyboardAvoidingView
        style={styles.flex}
        behavior={Platform.OS === 'ios' ? 'padding' : undefined}
      >
        <View style={[styles.logoWrap, column]}>
          <Logo color={resolvedLogoColor} uppercase={logoUppercase} />
        </View>
        {scroll ? (
          <ScrollView
            style={styles.scrollHost}
            contentContainerStyle={styles.scrollContent}
            keyboardShouldPersistTaps="handled"
            showsVerticalScrollIndicator={false}
            contentInsetAdjustmentBehavior="never"
          >
            <View style={[column, contentStyle]}>{children}</View>
          </ScrollView>
        ) : (
          <View style={[styles.content, styles.flex, column, contentStyle]}>
            {children}
          </View>
        )}
        {footer ? <View style={[styles.footer, column]}>{footer}</View> : null}
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}
