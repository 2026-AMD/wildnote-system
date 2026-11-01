// GlassPane
import { BlurView } from 'expo-blur';
import { ReactNode, useMemo } from 'react';
import { StyleSheet, View, ViewStyle } from 'react-native';

import { useTheme } from '../../theme/useTheme';
import { radius, shadows, spacing } from '../../theme/layout';

interface GlassPaneProps {
  children: ReactNode;
  style?: ViewStyle;
  contentStyle?: ViewStyle;
}

export function GlassPane({ children, style, contentStyle }: GlassPaneProps) {
  const colors = useTheme().colors;
  const styles = useMemo(
    () =>
      StyleSheet.create({
        glass: {
          borderRadius: radius.xxl,
          overflow: 'hidden',
          borderWidth: 1,
          borderColor: 'rgba(255,255,255,0.28)',
          backgroundColor: 'rgba(6, 36, 2, 0.38)',
          ...shadows.card,
          shadowOpacity: 0.25,
        },
        inner: {
          padding: spacing.xxl,
          paddingTop: spacing.xl,
        },
      }),
    [colors],
  );

  return (
    <BlurView
      intensity={45}
      tint="dark"
      blurMethod="dimezisBlurView"
      style={[styles.glass, style]}
    >
      <View style={[styles.inner, contentStyle]}>{children}</View>
    </BlurView>
  );
}
