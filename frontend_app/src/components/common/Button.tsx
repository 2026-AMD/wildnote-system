import { Feather } from '@expo/vector-icons';
import { useMemo } from 'react';
import {
  ActivityIndicator,
  Pressable,
  StyleSheet,
  Text,
  View,
  ViewStyle,
} from 'react-native';

import { useTheme } from '../../theme/useTheme';
import { radius, sizes, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';

export type ButtonVariant = 'primary' | 'light' | 'outline' | 'text';

interface ButtonProps {
  label: string;
  onPress: () => void;
  variant?: ButtonVariant;
  loading?: boolean;
  disabled?: boolean;
  arrow?: boolean;
  icon?: React.ComponentProps<typeof Feather>['name'];
  iconColor?: string;
  style?: ViewStyle;
  testID?: string;
}

export function Button({
  label,
  onPress,
  variant = 'primary',
  loading = false,
  disabled = false,
  arrow = false,
  icon,
  iconColor,
  style,
  testID,
}: ButtonProps) {
  const colors = useTheme().colors;
  const isDisabled = disabled || loading;

  const { palette, styles } = useMemo(() => {
    const variantPalette: Record<
      ButtonVariant,
      { bg: string; pressed: string; text: string; border: string }
    > = {
      primary: {
        bg: colors.primary,
        pressed: colors.primaryPressed,
        text: colors.onPrimary,
        border: colors.primary,
      },
      light: {
        bg: colors.primaryLight,
        pressed: colors.accent,
        text: colors.onPrimaryLight,
        border: colors.primaryLight,
      },
      outline: {
        bg: colors.surface,
        pressed: colors.accentSoft,
        text: colors.textPrimary,
        border: colors.border,
      },
      text: {
        bg: 'transparent',
        pressed: colors.accentSoft,
        text: colors.primary,
        border: 'transparent',
      },
    };
    return {
      palette: variantPalette[variant],
      styles: StyleSheet.create({
        base: {
          height: sizes.buttonHeight,
          borderRadius: radius.pill,
          borderWidth: 1,
          alignItems: 'center',
          justifyContent: 'center',
          paddingHorizontal: spacing.xl,
        },
        disabled: {
          backgroundColor: colors.disabled,
          borderColor: colors.disabled,
        },
        content: {
          flexDirection: 'row',
          alignItems: 'center',
          justifyContent: 'center',
        },
        label: {
          fontFamily: fontFamilies.bodySemi,
          fontSize: 16,
          lineHeight: 20,
        },
        iconLeft: {
          marginRight: spacing.sm,
        },
        iconRight: {
          marginLeft: spacing.sm,
        },
      }),
    };
  }, [colors, variant]);

  const contentColor =
    isDisabled && variant !== 'text' ? colors.disabledText : palette.text;

  return (
    <Pressable
      testID={testID}
      accessibilityRole="button"
      accessibilityState={{ disabled: isDisabled, busy: loading }}
      onPress={onPress}
      disabled={isDisabled}
      style={({ pressed }) => [
        styles.base,
        { backgroundColor: palette.bg, borderColor: palette.border },
        pressed && !isDisabled && { backgroundColor: palette.pressed },
        isDisabled && variant !== 'text' && styles.disabled,
        style,
      ]}
    >
      {loading ? (
        <ActivityIndicator color={contentColor} />
      ) : (
        <View style={styles.content}>
          {icon ? (
            <Feather
              name={icon}
              size={18}
              color={iconColor ?? contentColor}
              style={styles.iconLeft}
            />
          ) : null}
          <Text style={[styles.label, { color: contentColor }]} numberOfLines={1}>
            {label}
          </Text>
          {arrow ? (
            <Feather
              name="arrow-right"
              size={18}
              color={contentColor}
              style={styles.iconRight}
            />
          ) : null}
        </View>
      )}
    </Pressable>
  );
}
