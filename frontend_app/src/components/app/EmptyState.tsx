// EmptyState — khối trạng thái rỗng dùng chung: icon + tiêu đề + CTA tùy chọn
import { Feather } from '@expo/vector-icons';
import { useMemo } from 'react';
import { StyleSheet, Text, View } from 'react-native';

import { useTheme } from '../../theme/useTheme';
import { radius, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';
import { Button } from '../common/Button';

interface EmptyStateProps {
  icon?: React.ComponentProps<typeof Feather>['name'];
  title: string;
  message?: string;
  actionLabel?: string;
  onAction?: () => void;
}

export function EmptyState({
  icon = 'inbox',
  title,
  message,
  actionLabel,
  onAction,
}: EmptyStateProps) {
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
          backgroundColor: colors.primaryLight,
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
    <View style={styles.wrap} accessibilityRole="text">
      <View style={styles.iconCircle}>
        <Feather name={icon} size={28} color={colors.primary} />
      </View>
      <Text style={styles.title}>{title}</Text>
      {message ? <Text style={styles.message}>{message}</Text> : null}
      {actionLabel && onAction ? (
        <Button
          label={actionLabel}
          variant="light"
          onPress={onAction}
          style={styles.action}
        />
      ) : null}
    </View>
  );
}
