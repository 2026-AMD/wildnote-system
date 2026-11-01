import { useMemo } from 'react';
import { StyleSheet, Text, View } from 'react-native';

import { useOnGlass } from '../../theme/onGlass';
import { useTheme } from '../../theme/useTheme';
import { spacing } from '../../theme/layout';
import { useTypography } from '../../theme/typography';

interface DividerTextProps {
  text: string;
}

export function DividerText({ text }: DividerTextProps) {
  const colors = useTheme().colors;
  const onGlass = useOnGlass();
  const typography = useTypography();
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
          backgroundColor: onGlass ? 'rgba(255,255,255,0.35)' : colors.border,
        },
        text: {
          ...typography.caption,
          color: onGlass ? 'rgba(255,255,255,0.7)' : colors.textMuted,
          marginHorizontal: spacing.md,
        },
      }),
    [colors, onGlass],
  );

  return (
    <View style={styles.row}>
      <View style={styles.line} />
      <Text style={styles.text}>{text}</Text>
      <View style={styles.line} />
    </View>
  );
}
