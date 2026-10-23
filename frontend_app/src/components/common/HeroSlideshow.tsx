// HeroSlideshow
import { createContext, useContext, useEffect, useState } from 'react';
import { ImageSourcePropType, StyleSheet, View } from 'react-native';
import Animated, {
  Easing,
  useAnimatedStyle,
  useSharedValue,
  withTiming,
} from 'react-native-reanimated';

import { useIsDesktop } from '../../hooks/useIsDesktop';

export const HERO_SLIDES: ImageSourcePropType[] = [
  require('../../../assets/images/welcome_hero_v2.jpg'),
  require('../../../assets/images/welcome_hero_2_v2.jpg'),
  require('../../../assets/images/welcome_hero_3_v2.jpg'),
  require('../../../assets/images/welcome_hero_4_v2.jpg'),
];

export const HeroSlideIndexContext = createContext(0);

export function useHeroSlideIndex(): number {
  return useContext(HeroSlideIndexContext);
}

const SLIDE_INTERVAL_MS = 6000;
const FADE_MS = 1000;
const ZOOM_MS = 6400;
const ZOOM_SCALE = 1.05;

function SlideImage({
  source,
  active,
  leftAnchor,
}: {
  source: ImageSourcePropType;
  active: boolean;
  leftAnchor: boolean;
}) {
  const opacity = useSharedValue(active ? 1 : 0);
  const scale = useSharedValue(active ? ZOOM_SCALE : 1);

  useEffect(() => {
    opacity.value = withTiming(active ? 1 : 0, {
      duration: FADE_MS,
      easing: Easing.inOut(Easing.quad),
    });
    scale.value = withTiming(active ? ZOOM_SCALE : 1, {
      duration: active ? ZOOM_MS : FADE_MS,
      easing: active ? Easing.out(Easing.quad) : Easing.linear,
    });
  }, [active, opacity, scale]);

  const animatedStyle = useAnimatedStyle(() => ({
    opacity: opacity.value,
    transform: [{ scale: scale.value }],
  }));

  return (
    <Animated.Image
      source={source}
      style={[leftAnchor ? styles.slideLeft : styles.slide, animatedStyle]}
      resizeMode="cover"
    />
  );
}

const styles = StyleSheet.create({
  bgWrap: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    overflow: 'hidden',
    backgroundColor: '#021C01',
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
  slideLeft: {
    position: 'absolute',
    top: 0,
    left: 0,
    height: '100%',
  },
  scrim: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    backgroundColor: 'rgba(2, 28, 1, 0.42)',
  },
});

interface HeroSlideshowProps {
  scrim?: boolean;
  onIndexChange?: (index: number) => void;
}

export function HeroSlideshow({ scrim = true, onIndexChange }: HeroSlideshowProps) {
  const [index, setIndex] = useState(0);
  const isDesktop = useIsDesktop();

  useEffect(() => {
    const id = setInterval(() => {
      setIndex((i) => {
        const next = (i + 1) % HERO_SLIDES.length;
        onIndexChange?.(next);
        return next;
      });
    }, SLIDE_INTERVAL_MS);
    return () => clearInterval(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <View style={styles.bgWrap} pointerEvents="none">
      {HERO_SLIDES.map((source, i) => (
        <SlideImage key={i} source={source} active={i === index} leftAnchor={!isDesktop} />
      ))}
      {scrim ? <View style={styles.scrim} /> : null}
    </View>
  );
}
