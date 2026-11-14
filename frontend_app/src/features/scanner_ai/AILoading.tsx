// AILoading
import { Feather, MaterialCommunityIcons } from '@expo/vector-icons';
import { useEffect, useMemo, useRef, useState } from 'react';
import { Image, Platform, StyleSheet, Text, View } from 'react-native';
import Animated, {
  Easing,
  useAnimatedStyle,
  useSharedValue,
  withRepeat,
  withTiming,
} from 'react-native-reanimated';
import { SafeAreaView } from 'react-native-safe-area-context';
import { WebView } from 'react-native-webview';

import { identifySpecies, OfflineVisualFeatures } from '../../api/ai/offlineVision';
import type { IdentificationAnalysis } from '../../types/app';
import { API_BASE } from '../../api/base';
import { createApiClient } from '../../api/client';
import { speciesImages } from '../../api/mock/mockData';
import { Button } from '../../components/common/Button';
import { useIsDesktop } from '../../hooks/useIsDesktop';
import { ScanStackScreenProps } from '../../navigation/types';
import { useAuthStore } from '../../store/authStore';
import { useCitizenStore } from '../../store/citizenStore';
import { useTheme } from '../../theme/useTheme';
import { radius, spacing } from '../../theme/layout';
import { fontFamilies, useTypography } from '../../theme/typography';
import { formatObservationDate } from '../../utils/dates';

export default function AILoading({
  navigation,
}: ScanStackScreenProps<'AILoading'>) {
  const rotation = useSharedValue(0);
  const progress = useSharedValue(0);
  const [failed, setFailed] = useState(false);
  const [failureMessage, setFailureMessage] = useState('');
  const [attempt, setAttempt] = useState(0);
  const pickedPhotoUri = useCitizenStore((s) => s.pickedPhotoUri);
  const pickedPhotoBase64 = useCitizenStore((s) => s.pickedPhotoBase64);
  const setIdentification = useCitizenStore((s) => s.setIdentification);
  const featureResolverRef = useRef<((features: OfflineVisualFeatures) => void) | null>(null);
  const extractedFeaturesRef = useRef<OfflineVisualFeatures | null>(null);
  const analysisRef = useRef<{ key: string; promise: Promise<IdentificationAnalysis> } | null>(null);

  const webViewHtml = useMemo(() => {
    if (Platform.OS === 'web' || !pickedPhotoBase64) return null;
    const raw = pickedPhotoBase64.replace(/\s+/g, '');
    const dataUri = raw.startsWith('data:image') ? raw : `data:image/jpeg;base64,${raw}`;
    return `<!DOCTYPE html><html><body><script>
      (function() {
        try {
          var img = new Image();
          img.onload = function() {
            try {
              var iw = img.width;
              var ih = img.height;
              var isTall = ih > iw * 1.25;
              var sx = isTall ? Math.floor(iw * 0.14) : 0;
              var sy = isTall ? Math.floor(ih * 0.20) : 0;
              var sw = isTall ? Math.floor(iw * 0.72) : iw;
              var sh = isTall ? Math.floor(ih * 0.45) : ih;

              var c4 = document.createElement('canvas');
              c4.width = 4; c4.height = 4;
              var ctx4 = c4.getContext('2d');
              ctx4.drawImage(img, sx, sy, sw, sh, 0, 0, 4, 4);
              var d4 = ctx4.getImageData(0, 0, 4, 4).data;
              var raw48 = [];
              var cr = 0, cg = 0, cb = 0, cCount = 0;
              for (var y = 0; y < 4; y++) {
                for (var x = 0; x < 4; x++) {
                  var p = (y * 4 + x) * 4;
                  var rv = d4[p];
                  var gv = d4[p + 1];
                  var bv = d4[p + 2];
                  raw48.push(rv / 255, gv / 255, bv / 255);
                  if (x >= 1 && x <= 2 && y >= 1 && y <= 2) {
                    cr += rv; cg += gv; cb += bv; cCount++;
                  }
                }
              }
              var norm48 = Math.sqrt(raw48.reduce(function(acc, v) { return acc + v * v; }, 0)) || 1;
              var grid48 = raw48.map(function(v) { return Number((v / norm48).toFixed(4)); });
              var centerRgb = cCount
                ? [Math.round(cr / cCount), Math.round(cg / cCount), Math.round(cb / cCount)]
                : [110, 145, 95];

              var c64 = document.createElement('canvas');
              c64.width = 64; c64.height = 64;
              var ctx64 = c64.getContext('2d');
              ctx64.drawImage(img, sx, sy, sw, sh, 0, 0, 64, 64);
              var d64 = ctx64.getImageData(0, 0, 64, 64).data;
              var bins = [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0];
              for (var hy = 12; hy < 52; hy++) {
                for (var hx = 12; hx < 52; hx++) {
                  var hp = (hy * 64 + hx) * 4;
                  var br = Math.min(7, Math.floor((d64[hp] / 256) * 8));
                  var bg = Math.min(7, Math.floor((d64[hp + 1] / 256) * 8));
                  var bb = Math.min(7, Math.floor((d64[hp + 2] / 256) * 8));
                  bins[br]++;
                  bins[8 + bg]++;
                  bins[16 + bb]++;
                }
              }
              var norm24 = Math.sqrt(bins.reduce(function(acc, v) { return acc + v * v; }, 0)) || 1;
              var hist24 = bins.map(function(v) { return Number((v / norm24).toFixed(4)); });
              window.ReactNativeWebView.postMessage(JSON.stringify({
                grid48: grid48,
                hist24: hist24,
                centerRgb: centerRgb
              }));
            } catch (e) {
              window.ReactNativeWebView.postMessage(JSON.stringify({ grid48: null, hist24: null, centerRgb: null }));
            }
          };
          img.onerror = function() {
            window.ReactNativeWebView.postMessage(JSON.stringify({ grid48: null, hist24: null, centerRgb: null }));
          };
          img.src = ${JSON.stringify(dataUri)};
        } catch (err) {
          window.ReactNativeWebView.postMessage(JSON.stringify({ grid48: null, hist24: null, centerRgb: null }));
        }
      })();
    </script></body></html>`;
  }, [pickedPhotoBase64]);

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
    setFailureMessage('');
    progress.value = withTiming(0.75, { duration: 2200 });

    (async () => {
      try {
        const requestKey = `${attempt}:${pickedPhotoBase64 ?? ''}`;
        if (analysisRef.current?.key !== requestKey) {
          analysisRef.current = { key: requestKey, promise: (async () => {
        let visualFeatures: OfflineVisualFeatures | undefined;
        if (Platform.OS !== 'web' && pickedPhotoBase64) {
          if (extractedFeaturesRef.current) {
            visualFeatures = extractedFeaturesRef.current;
          } else {
            visualFeatures = await new Promise<OfflineVisualFeatures>((resolve) => {
              const timer = setTimeout(() => {
                featureResolverRef.current = null;
                resolve({ grid48: null, hist24: null, centerRgb: null });
              }, 1200);
              featureResolverRef.current = (feat) => {
                clearTimeout(timer);
                featureResolverRef.current = null;
                resolve(feat);
              };
            });
          }
        }

            return identifySpecies(pickedPhotoBase64 ?? '', visualFeatures);
          })() };
        }
        const result = await analysisRef.current.promise;
        if (cancelled) return;
        setIdentification(result);

        const detail = result.species ?? result.predictions[0]?.species;
        const matchedKey = detail?.speciesKey || result.speciesKey || 'unknownplant';
        const displayName = detail?.name || matchedKey;
        const now = new Date();
        const photoItem = pickedPhotoUri
          ? ({ uri: pickedPhotoUri } as any)
          : speciesImages.sunflower;

        useCitizenStore.getState().addObservation({
          id: `obs-${Date.now()}`,
          speciesId: matchedKey,
          date: formatObservationDate(now),
          location: detail?.distribution || 'Vietnam',
          status: result.matched ? 'success' : 'fail',
          image: photoItem,
        });

        useCitizenStore.getState().addJournalEntry({
          id: `jr-${Date.now()}`,
          speciesId: matchedKey,
          speciesName: displayName,
          date: formatObservationDate(now),
          createdAt: now.toISOString(),
          location: detail?.distribution || 'Vietnam',
          notes: detail?.description || `Scanned ${displayName}`,
          photos: [photoItem],
        });

        // Kiểm tra hoàn thành Thử thách (Gamification Challenge)
        const store = useCitizenStore.getState();
        const activeChallenge = store.activeChallenge;
        if (activeChallenge && result.matched) {
          const target = activeChallenge.targetSpeciesKey?.toLowerCase().trim();
          const matchesTarget = !target || target === 'any' || target === matchedKey.toLowerCase().trim();
          if (matchesTarget) {
            store.markChallengeCompleted(activeChallenge.id, activeChallenge.rewardXp);
            try {
              const authUser = useAuthStore.getState().user;
              if (authUser?.id) {
                const apiClient = createApiClient(API_BASE);
                apiClient.post(`/challenges/${activeChallenge.id}/complete`, { user_id: authUser.id }).catch(() => {});
              }
            } catch {}
          }
        }

        navigation.replace('IdentificationResult');
      } catch (error) {
        if (!cancelled) {
          const isNetworkError =
            typeof error === 'object' && error !== null && !('response' in error);
          setFailureMessage(
            isNetworkError
              ? 'Cannot reach the Wildnote AI server. Check your connection and try again.'
              : 'The image could not be analyzed. Please try another clear photo.',
          );
          setFailed(true);
        }
      }
    })();

    return () => {
      cancelled = true;
    };
  }, [attempt, navigation, pickedPhotoBase64, progress, setIdentification]);

  const ringStyle = useAnimatedStyle(() => ({
    transform: [{ rotate: `${rotation.value * 360}deg` }],
  }));
  const progressStyle = useAnimatedStyle(() => ({
    width: `${progress.value * 100}%`,
  }));

  const colors = useTheme().colors;
  const typography = useTypography();
  const isDesktop = useIsDesktop();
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
        bodyDesktop: {
          flexDirection: 'row',
          alignItems: 'center',
          justifyContent: 'center',
          gap: spacing.xxxl,
        },
        photoCard: {
          width: 440,
          height: 400,
          borderRadius: radius.xl,
          overflow: 'hidden',
          backgroundColor: colors.skeleton,
        },
        photoImg: {
          width: '100%',
          height: '100%',
        },
        rightCol: {
          width: 420,
          alignItems: 'center',
        },
        footer: {
          paddingBottom: spacing.xxl,
        },
      }),
    [colors, isDesktop],
  );

  const failedBlock = (
    <View style={styles.errorBlock}>
      <View style={styles.errorCircle}>
        <Feather name="alert-circle" size={34} color={colors.error} />
      </View>
      <Text style={[typography.h2, styles.center, { color: colors.textPrimary }]}>
        Couldn't analyze your image
      </Text>
      <Text style={[typography.subtitle, styles.center, { color: colors.textSecondary }]}>
        {failureMessage || 'Something went wrong while identifying your photo. Please try again.'}
      </Text>
      <Button
        label="Try again"
        icon="refresh-cw"
        onPress={() => setAttempt((a) => a + 1)}
        style={styles.retryBtn}
      />
    </View>
  );

  const analyzingBlock = (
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

      <Text style={[typography.h2, styles.center, { color: colors.textPrimary }]}>
        Analyzing your image...
      </Text>
      <Text style={[typography.subtitle, styles.center, { color: colors.textSecondary }]}>
        This may take a few seconds.
      </Text>

      <View style={styles.progressWrap}>
        <Animated.View style={[styles.progressFill, progressStyle]} />
      </View>
      <Text style={styles.caps}>LOOKING CLOSER AT NATURE</Text>
    </>
  );

  const photoUri = pickedPhotoUri;

  return (
    <SafeAreaView style={styles.root}>
      {webViewHtml ? (
        <View style={{ width: 1, height: 1, opacity: 0, position: 'absolute', left: -9999 }} pointerEvents="none">
          <WebView
            originWhitelist={['*']}
            source={{ html: webViewHtml }}
            javaScriptEnabled
            onMessage={(event) => {
              try {
                const parsed = JSON.parse(event.nativeEvent.data) as OfflineVisualFeatures;
                extractedFeaturesRef.current = parsed;
                if (featureResolverRef.current) {
                  featureResolverRef.current(parsed);
                }
              } catch {
                if (featureResolverRef.current) {
                  featureResolverRef.current({ grid48: null, hist24: null, centerRgb: null });
                }
              }
            }}
          />
        </View>
      ) : null}
      {isDesktop && !failed && photoUri ? (
        <View style={[styles.body, styles.bodyDesktop]}>
          <View style={styles.photoCard}>
            <Image source={{ uri: photoUri }} style={styles.photoImg} resizeMode="cover" />
          </View>
          <View style={styles.rightCol}>{analyzingBlock}</View>
        </View>
      ) : (
        <View style={styles.body}>
          {failed ? failedBlock : analyzingBlock}
        </View>
      )}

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
