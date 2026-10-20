// ErrorState — khối lỗi tải dữ liệu dùng chung: thông báo + nút thử lại
import { Feather } from '@expo/vector-icons';
import { useMemo } from 'react';
import { StyleSheet, Text, View } from 'react-native';

import { useTheme } from '../../theme/useTheme';
import { spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';
import { Button } from '../common/Button';

interface ErrorStateProps {
  message?: string;
  onRetry: () => void;
  retrying?: boolean;
}

export function ErrorState({
  message = "Couldn't load this content. Check your connection and try again.",
  onRetry,
  retrying = false,
}: ErrorStateProps) {
  const colors = useTheme().colors;
  const styles = useMemo(
    () =>
      StyleSheet.create({
        wrap: {
          alignItems: 'center',
          paddingVertical: spacing.xxxl,
          paddingHorizontal: spacing.lg,
        },
        iconCircle: {
          width: 64,
          height: 64,
          borderRadius: 32,
          backgroundColor: colors.errorBg,
          alignItems: 'center',
          justifyContent: 'center',
          marginBottom: spacing.md,
        },
        title: {
          fontFamily: fontFamilies.bodySemi,
          fontSize: 15,
          color: colors.textPrimary,
          textAlign: 'center',
        },
        message: {
          fontFamily: fontFamilies.body,
          fontSize: 13,
          lineHeight: 19,
          color: colors.textMuted,
          textAlign: 'center',
          marginTop: spacing.xs,
        },
        action: {
          alignSelf: 'center',
          marginTop: spacing.lg,
          minWidth: 180,
          height: 44,
        },
      }),
    [colors],
  );

  return (
    <View style={styles.wrap} accessibilityRole="alert">
      <View style={styles.iconCircle}>
        <Feather name="alert-circle" size={28} color={colors.error} />
      </View>
      <Text style={styles.title}>Something went wrong</Text>
      <Text style={styles.message}>{message}</Text>
      <Button
        label="Try again"
        variant="outline"
        icon="refresh-cw"
        loading={retrying}
        onPress={onRetry}
        style={styles.action}
      />
    </View>
  );
}
