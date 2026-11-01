import { useEffect, useMemo, useRef, useState } from 'react';
import {
  Pressable,
  StyleSheet,
  Text,
  TextInput,
  TextInputInstance,
  useWindowDimensions,
  View,
  ViewStyle,
} from 'react-native';

import { useTheme } from '../../theme/useTheme';
import { calcOtpBoxSize, radius, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';

interface OtpInputProps {
  length?: number;
  value: string;
  onChange: (value: string) => void;
  onComplete?: (value: string) => void;
  error?: boolean;
  autoFocus?: boolean;
  editable?: boolean;
  style?: ViewStyle;
  testID?: string;
}

export function OtpInput({
  length = 6,
  value,
  onChange,
  onComplete,
  error = false,
  autoFocus = true,
  editable = true,
  style,
  testID,
}: OtpInputProps) {
  const inputRef = useRef<TextInputInstance>(null);
  const [focused, setFocused] = useState(false);
  const { width: screenWidth } = useWindowDimensions();
  const boxSize = calcOtpBoxSize(screenWidth, length, spacing.md);

  useEffect(() => {
    if (autoFocus) {
      const t = setTimeout(() => inputRef.current?.focus(), 350);
      return () => clearTimeout(t);
    }
    return undefined;
  }, [autoFocus]);

  const colors = useTheme().colors;
  const styles = useMemo(() => StyleSheet.create({
  wrap: {
    alignItems: 'center',
  },
  row: {
    flexDirection: 'row',
    gap: spacing.md,
  },
  box: {
    borderRadius: radius.lg,
    borderWidth: 1.5,
    borderColor: colors.border,
    backgroundColor: colors.surface,
    alignItems: 'center',
    justifyContent: 'center',
  },
  boxActive: {
    borderColor: colors.borderFocused,
  },
  boxError: {
    borderColor: colors.error,
  },
  boxFilled: {
    borderColor: colors.primary,
  },
  digit: {
    fontFamily: fontFamilies.bodySemi,
    color: colors.textPrimary,
  },
  hiddenInput: {
    position: 'absolute',
    width: 1,
    height: 1,
    opacity: 0,
  },
}), [colors]);

  const digits = Array.from({ length }, (_, i) => value[i] ?? '');

  const handleChange = (text: string) => {
    const cleaned = text.replace(/\D/g, '').slice(0, length);
    onChange(cleaned);
    if (cleaned.length === length) {
      onComplete?.(cleaned);
    }
  };

  return (
    <Pressable
      style={[styles.wrap, style]}
      onPress={() => inputRef.current?.focus()}
    >
      <View style={styles.row}>
        {digits.map((digit, index) => {
          const isActive = focused && index === Math.min(value.length, length - 1);
          return (
            <View
              key={index}
              style={[
                styles.box,
                { width: boxSize, height: boxSize },
                isActive && styles.boxActive,
                !!error && styles.boxError,
                !!digit && styles.boxFilled,
              ]}
            >
              <Text style={[styles.digit, { fontSize: boxSize * 0.4 }]}>{digit}</Text>
            </View>
          );
        })}
      </View>
      <TextInput
        ref={inputRef}
        testID={testID}
        value={value}
        onChangeText={handleChange}
        keyboardType="number-pad"
        textContentType="oneTimeCode"
        maxLength={length}
        editable={editable}
        onFocus={() => setFocused(true)}
        onBlur={() => setFocused(false)}
        caretHidden
        style={styles.hiddenInput}
        accessibilityLabel={`Verification code, ${length} digits`}
      />
    </Pressable>
  );
}
