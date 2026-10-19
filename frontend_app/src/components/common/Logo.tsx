import { MaterialCommunityIcons } from '@expo/vector-icons';
import { StyleSheet, Text, View } from 'react-native';

import { colors } from '../../theme/colors';
import { spacing } from '../../theme/layout';

interface LogoProps {
  color?: string;
  size?: number;
  uppercase?: boolean;
}

export function Logo({ color = colors.primary, size = 16, uppercase = true }: LogoProps) {
  return (
    <View style={styles.row}>
      <MaterialCommunityIcons name="leaf" size={size + 2} color={color} style={styles.icon} />
      <Text
        style={[
          styles.text,
          { color, fontSize: size },
          uppercase ? styles.uppercase : styles.normalcase,
        ]}
      >
        Wildnote
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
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
});
