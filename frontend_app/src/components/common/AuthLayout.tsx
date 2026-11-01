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
import { useIsDesktop } from '../../hooks/useIsDesktop';
import { OnGlassProvider } from '../../theme/onGlass';
import { useTheme } from '../../theme/useTheme';
import { sizes, spacing } from '../../theme/layout';
import { GlassPane } from './GlassPane';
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
  const columnWidth = useContentWidth() + sizes.screenPaddingX * 2;
  const isDesktop = useIsDesktop();
  const colors = useTheme().colors;
  const styles = useMemo(() => StyleSheet.create({
  root: {
    flex: 1,
  },
  safe: {
    flex: 1,
  },
  kav: {
    flex: 1,
  },
  scrollContent: {
    flexGrow: 1,
  },
  scrollDesktop: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: 48,
    paddingVertical: 40,
  },
  scrollMobile: {
    justifyContent: 'flex-end',
    paddingLeft: spacing.lg,
    paddingRight: spacing.lg,
    paddingBottom: spacing.lg,
  },
  paneDesktop: {
    width: 640,
    maxWidth: '100%',
  },
  paneMobile: {
    width: '100%',
    maxWidth: columnWidth,
  },
  paneColumn: {
    width: '100%',
    maxWidth: 500,
    alignSelf: 'center',
  },
  logo: {
    marginBottom: spacing.xxl,
  },
  content: {
    marginTop: spacing.sm,
  },
  footer: {
    marginTop: spacing.xl,
    paddingBottom: spacing.md,
  },
}), [colors, columnWidth]);

  const resolvedLogoColor = logoColor ?? colors.textOnDark;

  const pane = (
    <GlassPane style={isDesktop ? styles.paneDesktop : styles.paneMobile}>
      <OnGlassProvider>
        <View style={isDesktop ? styles.paneColumn : undefined}>
          <View style={styles.logo}>
            <Logo color={resolvedLogoColor} uppercase={logoUppercase} />
          </View>
          <View style={[styles.content, contentStyle]}>{children}</View>
          {footer ? <View style={styles.footer}>{footer}</View> : null}
        </View>
      </OnGlassProvider>
    </GlassPane>
  );

  return (
    <View style={styles.root}>
      <SafeAreaView style={styles.safe} edges={['top', 'bottom']}>
        <KeyboardAvoidingView
          style={styles.kav}
          behavior={Platform.OS === 'ios' ? 'padding' : undefined}
        >
          {scroll ? (
            <ScrollView
              contentContainerStyle={[
                styles.scrollContent,
                isDesktop ? styles.scrollDesktop : styles.scrollMobile,
              ]}
              keyboardShouldPersistTaps="handled"
              showsVerticalScrollIndicator={false}
              contentInsetAdjustmentBehavior="never"
            >
              {pane}
            </ScrollView>
          ) : (
            <View
              style={[
                styles.scrollContent,
                isDesktop ? styles.scrollDesktop : styles.scrollMobile,
              ]}
            >
              {pane}
            </View>
          )}
        </KeyboardAvoidingView>
      </SafeAreaView>
    </View>
  );
}
