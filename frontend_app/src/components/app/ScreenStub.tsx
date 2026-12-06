import { useMemo } from 'react';
import { StyleSheet, Text, View } from 'react-native';

import { useTheme } from '../../theme/useTheme';
import { spacing } from '../../theme/layout';
import { useTypography } from '../../theme/typography';

export function ScreenStub({ title }: { title: string }) {
  const colors = useTheme().colors;
  const typography = useTypography();
  const styles = useMemo(() => StyleSheet.create({
  wrap: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    gap: spacing.sm,
    paddingBottom: 80,
  },
}), [colors]);

  return (
    <View style={styles.wrap}>
      <Text style={[typography.h3, { color: colors.textPrimary }]}>{title}</Text>
      <Text style={[typography.subtitle, { color: colors.textSecondary }]}>
        Coming soon in an upcoming release.
      </Text>
    </View>
  );
}
