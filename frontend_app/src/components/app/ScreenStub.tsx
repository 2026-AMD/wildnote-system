import { StyleSheet, Text, View } from 'react-native';

import { colors } from '../../theme/colors';
import { spacing } from '../../theme/layout';
import { typography } from '../../theme/typography';

/** Màn chờ phase — sẽ được thay bằng UI thật */
export function ScreenStub({ title }: { title: string }) {
  return (
    <View style={styles.wrap}>
      <Text style={typography.h3}>{title}</Text>
      <Text style={typography.subtitle}>Sắp ra mắt trong phase tiếp theo.</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    gap: spacing.sm,
    paddingBottom: 80,
  },
});
