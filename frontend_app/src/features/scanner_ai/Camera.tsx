// Camera — màn scan dùng camera THẬT (expo-camera) + xin quyền thiết bị.
// Không có quyền → nền đen + card xin quyền (Allow / Open Settings / Gallery).
// Tab bar hiển thị bình thường; cụm Gallery/Shutter/Flip được nâng lên trên pill.
// Toggle giữa, khung dò (steady → detected), flash torch, flip, hiệu ứng nháy khi chụp.
import { Feather, MaterialCommunityIcons } from '@expo/vector-icons';
import { useFocusEffect, useIsFocused } from '@react-navigation/native';
import { CameraView, useCameraPermissions } from 'expo-camera';
import { LinearGradient } from 'expo-linear-gradient';
import * as Haptics from 'expo-haptics';
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  Linking,
  Pressable,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import Animated, {
  Easing,
  useAnimatedStyle,
  useSharedValue,
  withRepeat,
  withSequence,
  withSpring,
  withTiming,
} from 'react-native-reanimated';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { ScanStackScreenProps } from '../../navigation/types';
import { useCitizenStore } from '../../store/citizenStore';
import { useTheme } from '../../theme/useTheme';
import { fontFamilies } from '../../theme/typography';

const FRAME_W = 240;
const FRAME_H = 260;

type DetectState = 'idle' | 'steady' | 'detected';

const HINTS: Record<DetectState, string> = {
  idle: 'Point your camera at the plant',
  steady: 'Hold steady…',
  detected: 'Species detected ✓',
};

function hapticLight() {
  Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light).catch(() => {});
}
function hapticSuccess() {
  Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success).catch(
    () => {},
  );
}
function hapticSelect() {
  Haptics.selectionAsync().catch(() => {});
}

export default function Camera({
  navigation,
}: ScanStackScreenProps<'Camera'>) {
  const insets = useSafeAreaInsets();
  const isFocused = useIsFocused();
  const scanPlantType = useCitizenStore((s) => s.scanPlantType);
  const setScanPlantType = useCitizenStore((s) => s.setScanPlantType);
  const isPlant = scanPlantType !== ('animal' as never);

  const [permission, requestPermission] = useCameraPermissions();
  const [facing, setFacing] = useState<'back' | 'front'>('back');
  const [flashOn, setFlashOn] = useState(false);
  const [detect, setDetect] = useState<DetectState>('idle');

  const granted = permission?.granted ?? false;

  // Reset trạng thái dò khi quay lại Camera
  useFocusEffect(
    useCallback(() => {
      setDetect('idle');
    }, []),
  );

  // Tự xin quyền camera lần đầu (chỉ khi hệ thống còn cho phép hỏi)
  useEffect(() => {
    if (permission && !permission.granted && permission.canAskAgain) {
      console.log('[Camera] requesting camera permission…');
      requestPermission().catch(() => {});
    }
  }, [permission, requestPermission]);

  // Giả lập dò loài: idle → steady → detected (chỉ chạy khi đang ở màn Camera)
  useEffect(() => {
    if (!isFocused) return;
    if (detect === 'idle') {
      const t = setTimeout(() => {
        setDetect('steady');
        hapticLight();
      }, 1800);
      return () => clearTimeout(t);
    }
    if (detect === 'steady') {
      const t = setTimeout(() => {
        setDetect('detected');
        hapticSuccess();
      }, 1600);
      return () => clearTimeout(t);
    }
  }, [detect, isFocused]);

  // Line quét trong khung
  const line = useSharedValue(0);
  useEffect(() => {
    line.value = withRepeat(
      withTiming(1, { duration: 2200, easing: Easing.inOut(Easing.ease) }),
      -1,
      true,
    );
  }, [line]);
  const lineStyle = useAnimatedStyle(() => ({
    transform: [{ translateY: (FRAME_H - 3) * line.value }],
  }));

  // Viền pulse khi đang dò
  const pulse = useSharedValue(0);
  useEffect(() => {
    if (detect === 'idle') {
      pulse.value = withTiming(0, { duration: 200 });
      return;
    }
    pulse.value = withRepeat(
      withSequence(
        withTiming(1, { duration: 320 }),
        withTiming(0.3, { duration: 320 }),
      ),
      -1,
      true,
    );
  }, [detect, pulse]);
  const pulseStyle = useAnimatedStyle(() => ({
    opacity: 0.3 + 0.7 * pulse.value,
  }));

  // Scale khung: pop khi detected + co lại khi chụp
  const frameScale = useSharedValue(1);
  useEffect(() => {
    if (detect === 'detected') {
      frameScale.value = withSequence(
        withSpring(0.97, { damping: 12 }),
        withSpring(1, { damping: 12 }),
      );
    }
  }, [detect, frameScale]);
  const frameScaleStyle = useAnimatedStyle(() => ({
    transform: [{ scale: frameScale.value }],
  }));

  // Nháy trắng khi chụp
  const shutterFlash = useSharedValue(0);
  const flashStyle = useAnimatedStyle(() => ({
    opacity: shutterFlash.value,
  }));

  const captureTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  useEffect(
    () => () => {
      if (captureTimer.current) clearTimeout(captureTimer.current);
    },
    [],
  );

  const colors = useTheme().colors;
  const styles = useMemo(
    () =>
      StyleSheet.create({
        root: {
          flex: 1,
          backgroundColor: '#000000',
        },
        preview: {
          position: 'absolute',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          width: '100%',
          height: '100%',
        },
        previewBlack: {
          position: 'absolute',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          backgroundColor: '#000000',
        },
        scrim: {
          position: 'absolute',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          backgroundColor: 'rgba(2, 20, 3, 0.28)',
        },
        flashLight: {
          position: 'absolute',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          backgroundColor: 'rgba(255, 255, 255, 0.10)',
        },
        topScrim: {
          position: 'absolute',
          top: 0,
          left: 0,
          right: 0,
          height: 150,
        },
        topBar: {
          flexDirection: 'row',
          alignItems: 'center',
          justifyContent: 'space-between',
          paddingHorizontal: 16,
        },
        topSlot: {
          width: 44,
          alignItems: 'flex-end',
          justifyContent: 'center',
        },
        toggle: {
          flexDirection: 'row',
          backgroundColor: 'rgba(255,255,255,0.22)',
          borderRadius: 999,
          padding: 3,
        },
        toggleSeg: {
          paddingHorizontal: 18,
          paddingVertical: 7,
          borderRadius: 999,
        },
        toggleActive: {
          backgroundColor: colors.primaryLight,
        },
        toggleText: {
          fontFamily: fontFamilies.bodyMedium,
          fontSize: 13,
          color: 'rgba(255,255,255,0.9)',
        },
        toggleTextActive: {
          color: colors.primary,
        },
        frameWrap: {
          flex: 1,
          alignItems: 'center',
          justifyContent: 'center',
        },
        frame: {
          width: FRAME_W,
          height: FRAME_H,
          borderRadius: 32,
          borderWidth: 1.5,
          borderColor: 'rgba(255,255,255,0.85)',
          overflow: 'hidden',
          alignItems: 'center',
        },
        scanLine: {
          position: 'absolute',
          top: 0,
          width: '78%',
          height: 2,
          backgroundColor: colors.lime,
          borderRadius: 1,
        },
        detectBorder: {
          position: 'absolute',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          borderRadius: 32,
          borderWidth: 2,
          borderColor: colors.lime,
        },
        hintPill: {
          marginTop: 28,
          backgroundColor: 'rgba(2,20,3,0.55)',
          borderRadius: 999,
          paddingHorizontal: 16,
          paddingVertical: 8,
        },
        hintSteady: {
          borderWidth: 1,
          borderColor: 'rgba(151,191,4,0.7)',
        },
        hintDetected: {
          backgroundColor: colors.primaryLight,
        },
        hintText: {
          color: 'rgba(255,255,255,0.92)',
          fontFamily: fontFamilies.body,
          fontSize: 13,
        },
        hintTextDetected: {
          color: colors.primary,
          fontFamily: fontFamilies.bodySemi,
        },
        permCard: {
          alignItems: 'center',
          gap: 12,
          paddingHorizontal: 32,
          maxWidth: 420,
        },
        permTitle: {
          color: '#FFFFFF',
          fontFamily: fontFamilies.bodyBold,
          fontSize: 17,
        },
        permMsg: {
          color: 'rgba(255,255,255,0.75)',
          fontFamily: fontFamilies.body,
          fontSize: 13,
          lineHeight: 19,
          textAlign: 'center',
        },
        permBtnPrimary: {
          flexDirection: 'row',
          alignItems: 'center',
          gap: 8,
          backgroundColor: colors.lime,
          borderRadius: 999,
          paddingHorizontal: 22,
          paddingVertical: 12,
          marginTop: 4,
        },
        permBtnPrimaryText: {
          color: colors.primary,
          fontFamily: fontFamilies.bodySemi,
          fontSize: 14,
        },
        permBtnGhost: {
          borderRadius: 999,
          paddingHorizontal: 22,
          paddingVertical: 12,
          borderWidth: 1,
          borderColor: 'rgba(255,255,255,0.35)',
        },
        permBtnGhostText: {
          color: 'rgba(255,255,255,0.9)',
          fontFamily: fontFamilies.body,
          fontSize: 14,
        },
        permBtnPressed: {
          opacity: 0.75,
        },
        bottomBar: {
          flexDirection: 'row',
          alignItems: 'center',
          justifyContent: 'space-around',
          backgroundColor: 'rgba(4, 48, 2, 0.85)',
          paddingTop: 18,
          paddingHorizontal: 24,
        },
        sideBtn: {
          alignItems: 'center',
          gap: 4,
          width: 64,
        },
        sideLabel: {
          color: '#FFFFFF',
          fontFamily: fontFamilies.body,
          fontSize: 11,
        },
        shutterOuter: {
          width: 68,
          height: 68,
          borderRadius: 34,
          borderWidth: 4,
          borderColor: 'rgba(255,255,255,0.9)',
          alignItems: 'center',
          justifyContent: 'center',
        },
        shutterPressed: {
          transform: [{ scale: 0.94 }],
          borderColor: 'rgba(255,255,255,0.6)',
        },
        shutterInner: {
          width: 54,
          height: 54,
          borderRadius: 27,
          backgroundColor: '#FFFFFF',
        },
        shutterFlash: {
          position: 'absolute',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          backgroundColor: '#FFFFFF',
        },
      }),
    [colors],
  );

  const choosePlantType = (value: 'flowers' | 'other') => {
    hapticSelect();
    setScanPlantType(value);
    setDetect('idle');
  };

  const onFlip = () => {
    hapticSelect();
    setFacing((f) => (f === 'back' ? 'front' : 'back'));
    setDetect('idle');
  };

  const onShutter = () => {
    if (captureTimer.current) return;
    if (!granted) {
      hapticLight();
      if (permission?.canAskAgain) requestPermission().catch(() => {});
      else Linking.openSettings().catch(() => {});
      return;
    }
    hapticSuccess();
    shutterFlash.value = withSequence(
      withTiming(0.85, { duration: 60 }),
      withTiming(0, { duration: 170 }),
    );
    frameScale.value = withSequence(
      withTiming(0.94, { duration: 90 }),
      withSpring(1, { damping: 11, stiffness: 220 }),
    );
    captureTimer.current = setTimeout(() => {
      captureTimer.current = null;
      navigation.navigate('AILoading', { picked: false });
    }, 260);
  };

  const openPermissionAction = () => {
    hapticSelect();
    if (permission?.canAskAgain) requestPermission().catch(() => {});
    else Linking.openSettings().catch(() => {});
  };

  return (
    <View style={styles.root}>
      {/* Chỉ mount camera khi có quyền VÀ đang focus — rời tab/màn hình là tắt stream */}
      {granted && isFocused ? (
        <CameraView
          style={styles.preview}
          facing={facing}
          enableTorch={flashOn && facing === 'back'}
        />
      ) : (
        <View style={styles.previewBlack} />
      )}
      <View style={styles.scrim} />
      {flashOn ? <View style={styles.flashLight} /> : null}
      <LinearGradient
        colors={['rgba(2,20,3,0.60)', 'rgba(2,20,3,0)']}
        style={styles.topScrim}
        pointerEvents="none"
      />

      <View style={[styles.topBar, { paddingTop: insets.top + 8 }]}>
        <View style={styles.topSlot} />

        <View style={styles.toggle}>
          <Pressable
            onPress={() => choosePlantType('flowers')}
            style={[styles.toggleSeg, isPlant && styles.toggleActive]}
          >
            <Text style={[styles.toggleText, isPlant && styles.toggleTextActive]}>
              Plant
            </Text>
          </Pressable>
          <Pressable
            onPress={() => choosePlantType('other')}
            style={[styles.toggleSeg, !isPlant && styles.toggleActive]}
          >
            <Text style={[styles.toggleText, !isPlant && styles.toggleTextActive]}>
              Animal
            </Text>
          </Pressable>
        </View>

        <View style={styles.topSlot}>
          <Pressable
            hitSlop={12}
            accessibilityLabel="Toggle flash"
            onPress={() => {
              hapticSelect();
              setFlashOn((v) => !v);
            }}
          >
            <Feather
              name={flashOn ? 'zap' : 'zap-off'}
              size={22}
              color={flashOn ? colors.lime : '#FFFFFF'}
            />
          </Pressable>
        </View>
      </View>

      <View style={styles.frameWrap}>
        {granted ? (
          <>
            <Animated.View style={[styles.frame, frameScaleStyle]}>
              <Animated.View style={[styles.scanLine, lineStyle]} />
              {detect !== 'idle' ? (
                <Animated.View
                  style={[styles.detectBorder, pulseStyle]}
                  pointerEvents="none"
                />
              ) : null}
            </Animated.View>

            <View
              style={[
                styles.hintPill,
                detect === 'steady' && styles.hintSteady,
                detect === 'detected' && styles.hintDetected,
              ]}
            >
              <Text
                style={[
                  styles.hintText,
                  detect === 'detected' && styles.hintTextDetected,
                ]}
              >
                {HINTS[detect]}
              </Text>
            </View>
          </>
        ) : (
          <View style={styles.permCard}>
            <Feather name="camera-off" size={38} color="rgba(255,255,255,0.75)" />
            <Text style={styles.permTitle}>Camera access needed</Text>
            <Text style={styles.permMsg}>
              {permission === null
                ? 'Checking camera permission…'
                : 'Wildnote needs your camera to identify plants in real time. You can allow it, or pick a photo from Gallery instead.'}
            </Text>
            <Pressable
              onPress={openPermissionAction}
              style={({ pressed }) => [
                styles.permBtnPrimary,
                pressed && styles.permBtnPressed,
              ]}
            >
              <Feather name="camera" size={16} color={colors.primary} />
              <Text style={styles.permBtnPrimaryText}>
                {permission?.canAskAgain === false
                  ? 'Open Settings'
                  : 'Allow camera access'}
              </Text>
            </Pressable>
            <Pressable
              onPress={() => navigation.navigate('UploadPhoto')}
              style={({ pressed }) => [
                styles.permBtnGhost,
                pressed && styles.permBtnPressed,
              ]}
            >
              <Text style={styles.permBtnGhostText}>Choose from Gallery</Text>
            </Pressable>
          </View>
        )}
      </View>

      {/* Cụm điều khiển nâng cao để không bị tab bar pill đè (pill ≈ insets+72) */}
      <View style={[styles.bottomBar, { paddingBottom: insets.bottom + 90 }]}>
        <Pressable
          style={styles.sideBtn}
          onPress={() => navigation.navigate('UploadPhoto')}
        >
          <Feather name="image" size={22} color="#FFFFFF" />
          <Text style={styles.sideLabel}>Gallery</Text>
        </Pressable>

        <Pressable
          accessibilityLabel="Capture"
          onPress={onShutter}
          style={({ pressed }) => [
            styles.shutterOuter,
            pressed && styles.shutterPressed,
          ]}
        >
          <View style={styles.shutterInner} />
        </Pressable>

        <Pressable
          style={styles.sideBtn}
          accessibilityLabel="Flip camera"
          onPress={onFlip}
        >
          <MaterialCommunityIcons
            name="camera-flip-outline"
            size={24}
            color="#FFFFFF"
          />
          <Text style={styles.sideLabel}>Flip</Text>
        </Pressable>
      </View>

      <Animated.View
        style={[styles.shutterFlash, flashStyle]}
        pointerEvents="none"
      />
    </View>
  );
}
