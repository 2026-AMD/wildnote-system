import { FontAwesome5 } from '@expo/vector-icons';
import { useMemo } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import { useTheme } from '../../theme/useTheme';
import { radius, sizes, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';

interface SocialAuthButtonsProps {
  layout?: 'row' | 'column';
  disabled?: boolean;
}

const SOCIALS = [
  { key: 'google', label: 'Google', icon: 'google' as const, color: '#DB4437' },
  { key: 'facebook', label: 'Facebook', icon: 'facebook-f' as const, color: '#1877F2' },
];

// Backend chưa hỗ trợ OAuth — hiển thị disabled theo design, bật lại khi có credentials
export function SocialAuthButtons({ layout = 'row', disabled = true }: SocialAuthButtonsProps) {
  const colors = useTheme().colors;
  const styles = useMemo(() => StyleSheet.create({
  wrap: {
    width: '100%',
  },
  row: {
    flexDirection: 'row',
    gap: spacing.md,
  },
  column: {
    gap: spacing.md,
  },
  button: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    height: sizes.buttonHeight,
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: colors.border,
    backgroundColor: colors.surface,
    paddingHorizontal: spacing.lg,
  },
  flex: {
    flex: 1,
  },
  fullWidth: {
    width: '100%',
  },
  pressed: {
    backgroundColor: colors.accentSoft,
  },
  disabled: {
    opacity: 0.7,
  },
  icon: {
    marginRight: spacing.sm,
  },
  label: {
    fontFamily: fontFamilies.bodyMedium,
    fontSize: 15,
    color: colors.textPrimary,
  },
  labelDisabled: {
    color: colors.textMuted,
  },
}), [colors]);
  return (
    <View style={[styles.wrap, layout === 'row' ? styles.row : styles.column]}>
      {SOCIALS.map((social) => (
        <Pressable
          key={social.key}
          disabled={disabled}
          accessibilityRole="button"
          accessibilityLabel={`Continue with ${social.label}`}
          style={({ pressed }) => [
            styles.button,
            layout === 'row' ? styles.flex : styles.fullWidth,
            pressed && !disabled && styles.pressed,
            disabled && styles.disabled,
          ]}
        >
          <FontAwesome5
            name={social.icon}
            size={16}
            color={disabled ? colors.textMuted : social.color}
            style={styles.icon}
          />
          <Text style={[styles.label, disabled && styles.labelDisabled]}>
            {layout === 'row' ? social.label : `Continue with ${social.label}`}
          </Text>
        </Pressable>
      ))}
    </View>
  );
}
