import { Feather } from '@expo/vector-icons';
import { useMemo } from 'react';
import { StyleSheet, View, ViewStyle } from 'react-native';

import { useTheme } from '../../theme/useTheme';
import { sizes } from '../../theme/layout';

interface IconCircleProps {
  name: React.ComponentProps<typeof Feather>['name'];
  size?: number;
  color?: string;
  backgroundColor?: string;
  style?: ViewStyle;
}

export function IconCircle({
  name,
  size = sizes.iconCircle,
  color,
  backgroundColor,
  style,
}: IconCircleProps) {
  const { colors, mode } = useTheme();
  const iconColor = color ?? (mode === 'dark' ? colors.lime : colors.primary);
  const bgColor = backgroundColor ?? colors.accentSoft;
  const styles = useMemo(
    () =>
      StyleSheet.create({
        circle: {
          alignItems: 'center',
          justifyContent: 'center',
        },
      }),
    [],
  );

  return (
    <View
      style={[
        styles.circle,
        { width: size, height: size, borderRadius: size / 2, backgroundColor: bgColor },
        style,
      ]}
    >
      <Feather name={name} size={size * 0.4} color={iconColor} strokeWidth={1.8} />
    </View>
  );
}
