import { useMemo } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { Button } from '../../components/common/Button';
import { GlassPane } from '../../components/common/GlassPane';
import {
  HERO_SLIDES,
  useHeroSlideIndex,
} from '../../components/common/HeroSlideshow';
import { useContentWidth } from '../../hooks/useContentWidth';
import { useIsDesktop } from '../../hooks/useIsDesktop';
import { AuthScreenProps } from '../../navigation/types';
import { OnGlassProvider } from '../../theme/onGlass';
import { useTheme } from '../../theme/useTheme';
import { radius, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';

export default function Welcome({ navigation }: AuthScreenProps<'Welcome'>) {
  const columnWidth = useContentWidth() + spacing.lg * 2;
  const isDesktop = useIsDesktop();
  const slideIndex = useHeroSlideIndex();

  const colors = useTheme().colors;
  const styles = useMemo(() => StyleSheet.create({
  root: {
    flex: 1,
  },
  safe: {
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
    width: 560,
    maxWidth: '100%',
  },
  paneMobile: {
    width: '100%',
    maxWidth: columnWidth,
    alignSelf: 'center',
  },
  badge: {
    alignSelf: 'flex-start',
    backgroundColor: 'rgba(255,255,255,0.18)',
    borderRadius: radius.pill,
    paddingHorizontal: spacing.md,
    paddingVertical: spacing.xs,
    marginBottom: spacing.md,
    marginLeft: spacing.xs,
  },
  badgeText: {
    color: colors.textOnDark,
    fontFamily: fontFamilies.bodySemi,
    fontSize: 11,
    letterSpacing: 1.1,
  },
  title: {
    color: colors.textOnDark,
    fontFamily: fontFamilies.heading,
    fontSize: 32,
    lineHeight: 40,
  },
  subtitle: {
    color: colors.textOnDark,
    fontFamily: fontFamilies.body,
    fontSize: 15,
    marginTop: spacing.md,
  },
  dots: {
    flexDirection: 'row',
    gap: spacing.sm,
    marginTop: spacing.xl,
    marginBottom: spacing.xl,
    alignSelf: 'center',
  },
  dot: {
    width: 8,
    height: 8,
    borderRadius: 4,
    backgroundColor: 'rgba(255,255,255,0.35)',
  },
  dotActive: {
    width: 26,
    backgroundColor: colors.lime,
  },
  cta: {
    width: '100%',
  },
  loginRow: {
    flexDirection: 'row',
    justifyContent: 'center',
    alignItems: 'center',
    marginTop: spacing.xl,
  },
  loginHint: {
    color: 'rgba(255,255,255,0.75)',
    fontFamily: fontFamilies.body,
    fontSize: 14,
  },
  loginLink: {
    color: colors.textOnDark,
    fontFamily: fontFamilies.bodySemi,
    fontSize: 14,
    textDecorationLine: 'underline',
  },
}), [colors, columnWidth]);

  return (
    <View style={styles.root}>
      <SafeAreaView style={styles.safe} edges={['top', 'bottom']}>
        <ScrollView
          contentContainerStyle={[
            styles.scrollContent,
            isDesktop ? styles.scrollDesktop : styles.scrollMobile,
          ]}
          showsVerticalScrollIndicator={false}
        >
          <GlassPane style={isDesktop ? styles.paneDesktop : styles.paneMobile}>
            <OnGlassProvider>
              <View style={styles.badge}>
                <Text style={styles.badgeText}>DISCOVER • RECORD • PROTECT</Text>
              </View>
              <Text style={styles.title}>{'Small Notes, Wider\nCities'}</Text>
              <Text style={styles.subtitle}>Discover • Record • Protect</Text>
              <View style={styles.dots}>
                {HERO_SLIDES.map((_, i) => (
                  <View key={i} style={[styles.dot, i === slideIndex && styles.dotActive]} />
                ))}
              </View>
              <Button
                label="Get Started"
                variant="light"
                arrow
                onPress={() => navigation.navigate('SignUp')}
                style={styles.cta}
              />
              <View style={styles.loginRow}>
                <Text style={styles.loginHint}>Already have an account? </Text>
                <Pressable onPress={() => navigation.navigate('SignIn')} hitSlop={spacing.sm}>
                  <Text style={styles.loginLink}>Log in</Text>
                </Pressable>
              </View>
            </OnGlassProvider>
          </GlassPane>
        </ScrollView>
      </SafeAreaView>
    </View>
  );
}
