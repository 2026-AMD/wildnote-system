import { Feather } from '@expo/vector-icons';
import { StyleSheet, View, ViewStyle } from 'react-native';

import { colors } from '../../theme/colors';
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
  color = colors.primary,
  backgroundColor = colors.accentSoft,
  style,
}: IconCircleProps) {
  return (
    <View
      style={[
        styles.circle,
        { width: size, height: size, borderRadius: size / 2, backgroundColor },
        style,
      ]}
    >
      <Feather name={name} size={size * 0.4} color={color} strokeWidth={1.8} />
    </View>
  );
}

const styles = StyleSheet.create({
  circle: {
    alignItems: 'center',
    justifyContent: 'center',
  },
});
