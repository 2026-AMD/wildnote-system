import { MaterialCommunityIcons } from '@expo/vector-icons';
import { useMemo } from 'react';
import { StyleSheet, Text, View } from 'react-native';

import { useTheme } from '../../theme/useTheme';
import { spacing } from '../../theme/layout';

interface LogoProps {
  color?: string;
  size?: number;
  uppercase?: boolean;
}

export function Logo({ color, size = 16, uppercase = true }: LogoProps) {
  const colors = useTheme().colors;
  const styles = useMemo(() => StyleSheet.create({
  row: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  icon: {
    marginRight: spacing.xs,
  },
  text: {
    fontWeight: '600',
    letterSpacing: 1.2,
  },
  uppercase: {
    textTransform: 'uppercase',
  },
  normalcase: {
    textTransform: 'none',
  },
}), [colors]);
  const resolvedColor = color ?? colors.primary;
  return (
    <View style={styles.row}>
      <MaterialCommunityIcons name="leaf" size={size + 2} color={resolvedColor} style={styles.icon} />
      <Text
        style={[
          styles.text,
          { color: resolvedColor, fontSize: size },
          uppercase ? styles.uppercase : styles.normalcase,
        ]}
      >
        Wildnote
      </Text>
    </View>
  );
}
