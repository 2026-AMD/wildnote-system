import { BlurView } from 'expo-blur';
import { useEffect, useMemo, useState } from 'react';
import {
  ImageSourcePropType,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import Animated, {
  Easing,
  useAnimatedStyle,
  useSharedValue,
  withTiming,
} from 'react-native-reanimated';
import { SafeAreaView } from 'react-native-safe-area-context';

import { Button } from '../../components/common/Button';
import { useContentWidth } from '../../hooks/useContentWidth';
import { AuthScreenProps } from '../../navigation/types';
import { useTheme } from '../../theme/useTheme';
import { radius, shadows, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';

// Slideshow nền Welcome: crossfade (dissolve) — KHÔNG trượt ngang
const SLIDES: ImageSourcePropType[] = [
  require('../../../assets/images/welcome-hero.jpg'),
  require('../../../assets/images/welcome-hero-2.png'),
  require('../../../assets/images/welcome-hero-3.png'),
  require('../../../assets/images/welcome-hero-4.png'),
];

const SLIDE_INTERVAL_MS = 6000;
const FADE_MS = 1000;
const ZOOM_MS = 6400;
const ZOOM_SCALE = 1.05;

function SlideImage({
  source,
  active,
}: {
  source: ImageSourcePropType;
  active: boolean;
}) {
  const opacity = useSharedValue(active ? 1 : 0);
  const scale = useSharedValue(active ? ZOOM_SCALE : 1);

  useEffect(() => {
    opacity.value = withTiming(active ? 1 : 0, {
      duration: FADE_MS,
      easing: Easing.inOut(Easing.quad),
    });
    // Ken Burns nhẹ khi active; reset về 1 khi tắt để lần sau zoom lại
    scale.value = withTiming(active ? ZOOM_SCALE : 1, {
      duration: active ? ZOOM_MS : FADE_MS,
      easing: active ? Easing.out(Easing.quad) : Easing.linear,
    });
  }, [active, opacity, scale]);

  const animatedStyle = useAnimatedStyle(() => ({
    opacity: opacity.value,
    transform: [{ scale: scale.value }],
  }));

  const colors = useTheme().colors;
  const styles = useMemo(() => StyleSheet.create({
  root: {
    flex: 1,
    backgroundColor: colors.primary,
  },
  bgWrap: {
    flex: 1,
    width: '100%',
    overflow: 'hidden',
  },
  slide: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    width: '100%',
    height: '100%',
  },
  overlay: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
  },
  scrim: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    backgroundColor: 'rgba(2, 28, 1, 0.22)',
  },
  safe: {
    flex: 1,
  },
  scrollContent: {
    flexGrow: 1,
    justifyContent: 'flex-end',
    paddingHorizontal: spacing.lg,
    paddingBottom: spacing.lg,
  },
  column: {
    width: '100%',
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
  glass: {
    borderRadius: radius.xxl,
    overflow: 'hidden',
    borderWidth: 1,
    borderColor: 'rgba(255,255,255,0.28)',
    backgroundColor: 'rgba(6, 36, 2, 0.38)',
    ...shadows.card,
    shadowOpacity: 0.25,
  },
  glassInner: {
    padding: spacing.xxl,
    paddingTop: spacing.xl,
  },
  title: {
    color: colors.textOnDark,
    fontFamily: fontFamilies.heading,
    fontSize: 32,
    lineHeight: 40,
  },
  subtitle: {
    color: colors.primaryLight,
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
}), [colors]);

  return (
    <Animated.Image
      source={source}
      style={[styles.slide, animatedStyle]}
      resizeMode="cover"
    />
  );
}

export default function Welcome({ navigation }: AuthScreenProps<'Welcome'>) {
  // phone: full width; tablet: panel kính thu về cột giữa
  const columnWidth = useContentWidth() + spacing.lg * 2;
  const [slideIndex, setSlideIndex] = useState(0);

  useEffect(() => {
    const id = setInterval(() => {
      setSlideIndex((i) => (i + 1) % SLIDES.length);
    }, SLIDE_INTERVAL_MS);
    return () => clearInterval(id);
  }, []);

  const colors = useTheme().colors;
  const styles = useMemo(() => StyleSheet.create({
  root: {
    flex: 1,
    backgroundColor: colors.primary,
  },
  bgWrap: {
    flex: 1,
    width: '100%',
    overflow: 'hidden',
  },
  slide: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    width: '100%',
    height: '100%',
  },
  overlay: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
  },
  scrim: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    backgroundColor: 'rgba(2, 28, 1, 0.22)',
  },
  safe: {
    flex: 1,
  },
  scrollContent: {
    flexGrow: 1,
    justifyContent: 'flex-end',
    paddingHorizontal: spacing.lg,
    paddingBottom: spacing.lg,
  },
  column: {
    width: '100%',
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
  glass: {
    borderRadius: radius.xxl,
    overflow: 'hidden',
    borderWidth: 1,
    borderColor: 'rgba(255,255,255,0.28)',
    backgroundColor: 'rgba(6, 36, 2, 0.38)',
    ...shadows.card,
    shadowOpacity: 0.25,
  },
  glassInner: {
    padding: spacing.xxl,
    paddingTop: spacing.xl,
  },
  title: {
    color: colors.textOnDark,
    fontFamily: fontFamilies.heading,
    fontSize: 32,
    lineHeight: 40,
  },
  subtitle: {
    color: colors.primaryLight,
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
}), [colors]);

  return (
    <View style={styles.root}>
      {/* Slideshow ảnh nền flex-fill — crossfade, zoom nhẹ */}
      <View style={styles.bgWrap}>
        {SLIDES.map((source, i) => (
          <SlideImage key={i} source={source} active={i === slideIndex} />
        ))}
      </View>
      {/* overlay: scrim + nội dung phủ lên ảnh */}
      <View style={styles.overlay}>
        <View style={styles.scrim} />

        <SafeAreaView style={styles.safe} edges={['top', 'bottom']}>
          <ScrollView
            contentContainerStyle={styles.scrollContent}
            showsVerticalScrollIndicator={false}
          >
            <View style={[styles.column, { maxWidth: columnWidth }]}>
              <View style={styles.badge}>
                <Text style={styles.badgeText}>DISCOVER • RECORD • PROTECT</Text>
              </View>

              <BlurView
                intensity={45}
                tint="dark"
                blurMethod="dimezisBlurView"
                style={styles.glass}
              >
                <View style={styles.glassInner}>
                  <Text style={styles.title}>{'Small Notes, Wider\nCities'}</Text>
                  <Text style={styles.subtitle}>Discover • Record • Protect</Text>
                  <View style={styles.dots}>
                    {SLIDES.map((_, i) => (
                      <View
                        key={i}
                        style={[styles.dot, i === slideIndex && styles.dotActive]}
                      />
                    ))}
                  </View>
                  <Button
                    label="Get Started"
                    variant="light"
                    onPress={() => navigation.navigate('SignUp')}
                    style={styles.cta}
                  />
                  <View style={styles.loginRow}>
                    <Text style={styles.loginHint}>Already have an account? </Text>
                    <Pressable onPress={() => navigation.navigate('SignIn')} hitSlop={spacing.sm}>
                      <Text style={styles.loginLink}>Log in</Text>
                    </Pressable>
                  </View>
                </View>
              </BlurView>
            </View>
          </ScrollView>
        </SafeAreaView>
      </View>
    </View>
  );
}
