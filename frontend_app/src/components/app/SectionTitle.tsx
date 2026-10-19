import { ReactNode } from 'react';
import { StyleSheet, Text, View } from 'react-native';

import { colors } from '../../theme/colors';
import { spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';

interface SectionTitleProps {
  children: ReactNode;
  /** small=true: nhãn in hoa kiểu "YOUR RECENT DISCOVERIES" */
  small?: boolean;
  style?: object;
}

export function SectionTitle({ children, small = false, style }: SectionTitleProps) {
  if (small) {
    return (
      <Text style={[styles.small, style]}>
        {String(children).toUpperCase()}
      </Text>
    );
  }
  return (
    <View style={style}>
      <Text style={styles.default}>{children}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  default: {
    fontFamily: fontFamilies.headingSemi,
    fontSize: 19,
    lineHeight: 26,
    color: colors.textPrimary,
  },
  small: {
    fontFamily: fontFamilies.bodySemi,
    fontSize: 11,
    letterSpacing: 0.8,
    color: colors.textSecondary,
    marginBottom: spacing.sm,
  },
});
