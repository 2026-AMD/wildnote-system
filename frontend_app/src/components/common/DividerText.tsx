import { useMemo } from 'react';
import { StyleSheet, Text, View } from 'react-native';

import { useTheme } from '../../theme/useTheme';
import { spacing } from '../../theme/layout';
import { typography } from '../../theme/typography';

interface DividerTextProps {
  text: string;
}

export function DividerText({ text }: DividerTextProps) {
  const colors = useTheme().colors;
  const styles = useMemo(
    () =>
      StyleSheet.create({
        row: {
          flexDirection: 'row',
          alignItems: 'center',
          marginVertical: spacing.xl,
        },
        line: {
          flex: 1,
          height: 1,
          backgroundColor: colors.border,
        },
        text: {
          ...typography.caption,
          color: colors.textMuted,
          marginHorizontal: spacing.md,
        },
      }),
    [colors],
  );

  return (
    <View style={styles.row}>
      <View style={styles.line} />
      <Text style={styles.text}>{text}</Text>
      <View style={styles.line} />
    </View>
  );
}
