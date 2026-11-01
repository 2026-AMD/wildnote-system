import { Feather } from '@expo/vector-icons';
import { useMemo } from 'react';
import { Pressable, StyleSheet, Text, TextInput, View } from 'react-native';

import { useTheme } from '../../theme/useTheme';
import { radius, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';

interface SearchBarProps {
  placeholder?: string;
  value?: string;
  editable?: boolean;
  onPress?: () => void;
  onChangeText?: (t: string) => void;
  compact?: boolean;
}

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
        input: {
          flex: 1,
          fontFamily: fontFamilies.body,
          fontSize: 14,
          color: colors.textPrimary,
          paddingVertical: 0,
        },
        placeholder: {
          flex: 1,
          fontFamily: fontFamilies.body,
          fontSize: 14,
          color: colors.textMuted,
        },
        clearBtn: {
          padding: spacing.xs,
          marginLeft: spacing.xs,
        },
      }),
    [colors],
  );

  if (onPress && !onChangeText) {
    return (
      <Pressable
        onPress={onPress}
        style={({ pressed }) => [styles.box, pressed && styles.pressed]}
      >
        <Feather name="search" size={18} color={colors.textMuted} style={styles.icon} />
        <Text style={styles.placeholder} numberOfLines={1}>
          {placeholder}
        </Text>
      </Pressable>
    );
  }

  return (
    <View style={styles.box}>
      <Feather name="search" size={18} color={colors.textMuted} style={styles.icon} />
      <TextInput
        style={styles.input}
        placeholder={placeholder}
        placeholderTextColor={colors.textMuted}
        value={value}
        onChangeText={onChangeText}
        editable={editable}
        autoCapitalize="none"
        autoCorrect={false}
        returnKeyType="search"
      />
      {value && value.length > 0 && onChangeText ? (
        <Pressable onPress={() => onChangeText('')} style={styles.clearBtn} hitSlop={8}>
          <Feather name="x" size={16} color={colors.textMuted} />
        </Pressable>
      ) : null}
    </View>
  );
}
