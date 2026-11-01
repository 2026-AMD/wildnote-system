import { Feather } from '@expo/vector-icons';
import { useState, useMemo } from 'react';
import {
  KeyboardTypeOptions,
  Pressable,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';

import { useOnGlass } from '../../theme/onGlass';
import { useTheme } from '../../theme/useTheme';
import { radius, sizes, spacing } from '../../theme/layout';
import { useTypography } from '../../theme/typography';

interface InputFieldProps {
  label?: string;
  value: string;
  onChangeText: (text: string) => void;
  placeholder?: string;
  icon?: React.ComponentProps<typeof Feather>['name'];
  secure?: boolean;
  error?: string;
  autoCapitalize?: 'none' | 'sentences' | 'words' | 'characters';
  keyboardType?: KeyboardTypeOptions;
  autoComplete?: React.ComponentProps<typeof TextInput>['autoComplete'];
  textContentType?: React.ComponentProps<typeof TextInput>['textContentType'];
  editable?: boolean;
  onBlur?: () => void;
  testID?: string;
}

export function InputField({
  label,
  value,
  onChangeText,
  placeholder,
  icon,
  secure = false,
  error,
  autoCapitalize = 'none',
  keyboardType = 'default',
  autoComplete,
  textContentType,
  editable = true,
  onBlur,
  testID,
}: InputFieldProps) {
  const [focused, setFocused] = useState(false);
  const [hidden, setHidden] = useState(secure);
  const colors = useTheme().colors;
  const typography = useTypography();
  const onGlass = useOnGlass();
  const styles = useMemo(
    () =>
      StyleSheet.create({
        wrap: {
          marginBottom: spacing.lg,
        },
        label: {
          ...typography.label,
          color: onGlass ? 'rgba(255,255,255,0.92)' : colors.textPrimary,
          marginBottom: spacing.sm,
        },
        field: {
          flexDirection: 'row',
          alignItems: 'center',
          height: sizes.inputHeight,
          borderRadius: radius.lg,
          borderWidth: 1,
          borderColor: colors.border,
          backgroundColor: colors.surface,
          paddingHorizontal: spacing.lg,
        },
        fieldFocused: {
          borderColor: colors.borderFocused,
        },
        fieldError: {
          borderColor: colors.error,
        },
        fieldDisabled: {
          backgroundColor: colors.skeleton,
        },
        leadingIcon: {
          marginRight: spacing.md,
        },
        input: {
          flex: 1,
          ...typography.input,
          color: colors.textPrimary,
          paddingVertical: 0,
        },
        error: {
          ...typography.caption,
          color: onGlass ? '#E8705E' : colors.error,
          marginTop: spacing.xs,
          marginLeft: spacing.xs,
        },
      }),
    [colors, onGlass],
  );

  return (
    <View style={styles.wrap}>
      {label ? <Text style={styles.label}>{label}</Text> : null}
      <View
        style={[
          styles.field,
          focused && styles.fieldFocused,
          !!error && styles.fieldError,
          !editable && styles.fieldDisabled,
        ]}
      >
        {icon ? (
          <Feather
            name={icon}
            size={18}
            color={colors.textMuted}
            style={styles.leadingIcon}
          />
        ) : null}
        <TextInput
          testID={testID}
          style={styles.input}
          value={value}
          onChangeText={onChangeText}
          placeholder={placeholder}
          placeholderTextColor={colors.textMuted}
          autoCapitalize={autoCapitalize}
          autoCorrect={false}
          keyboardType={keyboardType}
          autoComplete={autoComplete}
          textContentType={textContentType}
          secureTextEntry={hidden}
          editable={editable}
          onFocus={() => setFocused(true)}
          onBlur={() => {
            setFocused(false);
            onBlur?.();
          }}
        />
        {secure ? (
          <Pressable
            onPress={() => setHidden((v) => !v)}
            hitSlop={spacing.sm}
            accessibilityRole="button"
            accessibilityLabel={hidden ? 'Show password' : 'Hide password'}
          >
            <Feather
              name={hidden ? 'eye-off' : 'eye'}
              size={18}
              color={colors.textMuted}
            />
          </Pressable>
        ) : null}
      </View>
      {error ? <Text style={styles.error}>{error}</Text> : null}
    </View>
  );
}
