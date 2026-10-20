// AILoading — màn "Analyzing your image..." (mock AI, tự chuyển màn sau ~2.4s)
import { Feather, MaterialCommunityIcons } from '@expo/vector-icons';
import { useEffect, useMemo, useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';
import Animated, {
  Easing,
  useAnimatedStyle,
  useSharedValue,
  withRepeat,
  withTiming,
} from 'react-native-reanimated';
import { SafeAreaView } from 'react-native-safe-area-context';

import { identifySpecies } from '../../api/mock/mockApi';
import { Button } from '../../components/common/Button';
import { ScanStackScreenProps } from '../../navigation/types';
import { useCitizenStore } from '../../store/citizenStore';
import { useTheme } from '../../theme/useTheme';
import { radius, spacing } from '../../theme/layout';
import { fontFamilies, typography } from '../../theme/typography';

export default function AILoading({
  navigation,
}: ScanStackScreenProps<'AILoading'>) {
  const rotation = useSharedValue(0);
  const progress = useSharedValue(0);
  const [failed, setFailed] = useState(false);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    rotation.value = withRepeat(
      withTiming(1, { duration: 1800, easing: Easing.linear }),
      -1,
      false,
    );
  }, [rotation]);

  useEffect(() => {
    let cancelled = false;
    setFailed(false);
    progress.value = withTiming(0.75, { duration: 2200 });

    (async () => {
      try {
        const result = await identifySpecies();
        if (cancelled) return;
        useCitizenStore.getState().setPendingScan({
          image: result.species.image as number,
          plantType: 'flowers',
        });
        navigation.replace('IdentificationResult');
      } catch {
        if (!cancelled) setFailed(true);
      }
    })();

    return () => {
      cancelled = true;
    };
  }, [attempt, navigation, progress]);

  const ringStyle = useAnimatedStyle(() => ({
    transform: [{ rotate: `${rotation.value * 360}deg` }],
  }));
  const progressStyle = useAnimatedStyle(() => ({
    width: `${progress.value * 100}%`,
  }));

  const colors = useTheme().colors;
  const styles = useMemo(
    () =>
      StyleSheet.create({
        root: {
          flex: 1,
          backgroundColor: colors.bg,
          paddingHorizontal: spacing.xxl,
        },
        body: {
          flex: 1,
          alignItems: 'center',
          justifyContent: 'center',
        },
        spinnerWrap: {
          width: 150,
          height: 150,
          alignItems: 'center',
          justifyContent: 'center',
          marginBottom: spacing.xxl,
        },
        ring: {
          position: 'absolute',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          borderRadius: 75,
          borderWidth: 1.5,
          borderStyle: 'dashed',
          borderColor: colors.accent,
        },
        dot: {
          position: 'absolute',
          top: -5,
          left: 68,
          width: 11,
          height: 11,
          borderRadius: 6,
          backgroundColor: colors.lime,
        },
        centerCircle: {
          width: 78,
          height: 78,
          borderRadius: 39,
          backgroundColor: colors.primaryLight,
          alignItems: 'center',
          justifyContent: 'center',
        },
        center: {
          textAlign: 'center',
        },
        errorBlock: {
          alignItems: 'center',
          paddingHorizontal: spacing.lg,
        },
        errorCircle: {
          width: 78,
          height: 78,
          borderRadius: 39,
          backgroundColor: colors.errorBg,
          alignItems: 'center',
          justifyContent: 'center',
          marginBottom: spacing.xxl,
        },
        retryBtn: {
          alignSelf: 'center',
          minWidth: 200,
          marginTop: spacing.xl,
        },
        progressWrap: {
          width: '70%',
          height: 6,
          borderRadius: radius.pill,
          backgroundColor: colors.skeleton,
          overflow: 'hidden',
          marginTop: spacing.xxl,
        },
        progressFill: {
          height: '100%',
          borderRadius: radius.pill,
          backgroundColor: colors.lime,
        },
        caps: {
          marginTop: spacing.md,
          fontFamily: fontFamilies.bodySemi,
          fontSize: 10,
          letterSpacing: 1.2,
          color: colors.textMuted,
        },
        footer: {
          paddingBottom: spacing.xxl,
        },
      }),
    [colors],
  );

  return (
    <SafeAreaView style={styles.root}>
      <View style={styles.body}>
        {failed ? (
          <View style={styles.errorBlock}>
            <View style={styles.errorCircle}>
              <Feather name="alert-circle" size={34} color={colors.error} />
            </View>
            <Text style={[typography.h2, styles.center]}>
              Couldn't analyze your image
            </Text>
            <Text style={[typography.subtitle, styles.center]}>
              Something went wrong while identifying your photo. Please try
              again.
            </Text>
            <Button
              label="Try again"
              icon="refresh-cw"
              onPress={() => setAttempt((a) => a + 1)}
              style={styles.retryBtn}
            />
          </View>
        ) : (
          <>
            <View style={styles.spinnerWrap}>
              <Animated.View style={[styles.ring, ringStyle]}>
                <View style={styles.dot} />
              </Animated.View>
              <View style={styles.centerCircle}>
                <MaterialCommunityIcons
                  name="sprout"
                  size={30}
                  color={colors.primary}
                />
              </View>
            </View>

            <Text style={[typography.h2, styles.center]}>
              Analyzing your image...
            </Text>
            <Text style={[typography.subtitle, styles.center]}>
              This may take a few seconds.
            </Text>

            <View style={styles.progressWrap}>
              <Animated.View style={[styles.progressFill, progressStyle]} />
            </View>
            <Text style={styles.caps}>LOOKING CLOSER AT NATURE</Text>
          </>
        )}
      </View>

      <View style={styles.footer}>
        <Button
          label="Cancel"
          variant="outline"
          onPress={() => navigation.goBack()}
        />
      </View>
    </SafeAreaView>
  );
}
