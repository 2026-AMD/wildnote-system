import { Feather } from '@expo/vector-icons';
import { useMemo } from 'react';
import { Image, ImageSourcePropType, Pressable, StyleSheet, Text, View } from 'react-native';

import { useTheme } from '../../theme/useTheme';
import { radius, shadows, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';

interface ListRowCardProps {
  image?: ImageSourcePropType;
  title: string;
  subtitle?: string;
  meta?: string;
  statusText?: string;
  statusColor?: string;
  showChevron?: boolean;
  onPress?: () => void;
}

/** Card hàng dùng chung: Scan History, Journal obs, Submissions, Settings… */
export function ListRowCard({
  image,
  title,
  subtitle,
  meta,
  statusText,
  statusColor,
  showChevron = true,
  onPress,
}: ListRowCardProps) {
  const { colors } = useTheme();
  const statusC = statusColor ?? colors.success;
  const styles = useMemo(
    () =>
      StyleSheet.create({
        card: {
          flexDirection: 'row',
          alignItems: 'center',
          backgroundColor: colors.surface,
          borderRadius: radius.lg,
          borderWidth: 1,
          borderColor: colors.border,
          padding: spacing.md,
          gap: spacing.md,
          ...shadows.card,
        },
        pressed: {
          opacity: 0.85,
        },
        thumb: {
          width: 56,
          height: 56,
          borderRadius: radius.md,
          backgroundColor: colors.skeleton,
        },
        body: {
          flex: 1,
        },
        title: {
          fontFamily: fontFamilies.bodyMedium,
          fontSize: 15,
          color: colors.textPrimary,
        },
        subtitle: {
          marginTop: 2,
          fontFamily: fontFamilies.body,
          fontSize: 12,
          color: colors.textSecondary,
        },
        meta: {
          marginTop: 2,
          fontFamily: fontFamilies.body,
          fontSize: 12,
          color: colors.textMuted,
        },
        status: {
          marginTop: 4,
          fontFamily: fontFamilies.bodySemi,
          fontSize: 12,
        },
      }),
    [colors],
  );

  return (
    <Pressable
      onPress={onPress}
      style={({ pressed }) => [styles.card, pressed && onPress ? styles.pressed : null]}
    >
      {image != null ? (
        <Image source={image} style={styles.thumb} resizeMode="cover" />
      ) : null}
      <View style={styles.body}>
        <Text style={styles.title} numberOfLines={1}>
          {title}
        </Text>
        {subtitle ? (
          <Text style={styles.subtitle} numberOfLines={1}>
            {subtitle}
          </Text>
        ) : null}
        {meta ? (
          <Text style={styles.meta} numberOfLines={1}>
            {meta}
          </Text>
        ) : null}
        {statusText ? (
          <Text style={[styles.status, { color: statusC }]}>{statusText}</Text>
        ) : null}
      </View>
      {showChevron ? (
        <Feather name="chevron-right" size={20} color={colors.textMuted} />
      ) : null}
    </Pressable>
  );
}
