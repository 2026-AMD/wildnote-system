import { Feather } from '@expo/vector-icons';
import { useMemo } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import { useTheme } from '../../theme/useTheme';
import { radius, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';

interface SearchBarProps {
  placeholder?: string;
  value?: string;
  editable?: boolean;
  onPress?: () => void;
  onChangeText?: (t: string) => void;
  /** nhỏ — dùng trong header trang Explore */
  compact?: boolean;
}

/** Thanh tìm kiếm dạng input (hoặc ô bấm được khi onPress) */
export function SearchBar({
  placeholder = 'Search plants, species, or features...',
  value,
  editable = true,
  onPress,
  onChangeText,
}: SearchBarProps) {
  const colors = useTheme().colors;
  const styles = useMemo(
    () =>
      StyleSheet.create({
        box: {
          flexDirection: 'row',
          alignItems: 'center',
          backgroundColor: colors.surface,
          borderWidth: 1,
          borderColor: colors.border,
          borderRadius: radius.xl,
          height: 50,
          paddingHorizontal: spacing.lg,
        },
        pressed: {
          opacity: 0.75,
        },
        icon: {
          marginRight: spacing.sm,
        },
        placeholder: {
          flex: 1,
          fontFamily: fontFamilies.body,
          fontSize: 14,
          color: colors.textMuted,
        },
        valueText: {
          color: colors.textPrimary,
        },
      }),
    [colors],
  );

  const content = (
    <>
      <Feather name="search" size={18} color={colors.textMuted} style={styles.icon} />
      {editable && onChangeText ? (
        <Text style={[styles.placeholder, value ? styles.valueText : null]} numberOfLines={1}>
          {value && value.length > 0 ? value : placeholder}
        </Text>
      ) : (
        <Text style={styles.placeholder} numberOfLines={1}>
          {placeholder}
        </Text>
      )}
    </>
  );

  if (onPress && !onChangeText) {
    return (
      <Pressable
        onPress={onPress}
        style={({ pressed }) => [styles.box, pressed && styles.pressed]}
      >
        {content}
      </Pressable>
    );
  }

  return <View style={styles.box}>{content}</View>;
}
