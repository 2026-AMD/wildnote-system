import { Feather } from '@expo/vector-icons';
import { useMemo } from 'react';
import { StyleSheet, Text, View } from 'react-native';

import { useOnGlass } from '../../theme/onGlass';
import { useTheme } from '../../theme/useTheme';
import { spacing } from '../../theme/layout';
import { useTypography } from '../../theme/typography';

export interface PasswordRule {
  key: string;
  label: string;
  ok: boolean;
}

export function evaluatePasswordRules(password: string): PasswordRule[] {
  return [
    { key: 'length', label: 'At least 8 characters', ok: password.length >= 8 },
    { key: 'number', label: 'Include a number', ok: /\d/.test(password) },
    { key: 'letter', label: 'Include a letter', ok: /[a-zA-ZÀ-ỹ]/.test(password) },
  ];
}

export function isPasswordValid(password: string): boolean {
  return evaluatePasswordRules(password).every((rule) => rule.ok);
}

interface PasswordRulesProps {
  password: string;
}

export function PasswordRules({ password }: PasswordRulesProps) {
  const colors = useTheme().colors;
  const typography = useTypography();
  const onGlass = useOnGlass();
  const styles = useMemo(() => StyleSheet.create({
  wrap: {
    marginTop: -spacing.sm,
    marginBottom: spacing.lg,
    gap: spacing.xs,
  },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  icon: {
    marginRight: spacing.sm,
  },
  text: {
    ...typography.caption,
    color: onGlass ? 'rgba(255,255,255,0.78)' : colors.textSecondary,
  },
  textOk: {
    color: onGlass ? colors.lime : colors.success,
  },
}), [colors, onGlass]);

  const rules = evaluatePasswordRules(password);

  return (
    <View style={styles.wrap}>
      {rules.map((rule) => (
        <View key={rule.key} style={styles.row}>
          <Feather
            name={rule.ok ? 'check' : 'minus'}
            size={14}
            color={
              rule.ok
                ? onGlass
                  ? colors.lime
                  : colors.success
                : onGlass
                  ? 'rgba(255,255,255,0.78)'
                  : colors.textMuted
            }
            style={styles.icon}
          />
          <Text style={[styles.text, rule.ok && styles.textOk]}>{rule.label}</Text>
        </View>
      ))}
    </View>
  );
}
