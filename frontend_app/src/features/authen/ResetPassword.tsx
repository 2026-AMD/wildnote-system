import { useMemo, useState } from 'react';
import { Alert, StyleSheet, Text } from 'react-native';

import { AuthLayout } from '../../components/common/AuthLayout';
import { Button } from '../../components/common/Button';
import { IconCircle } from '../../components/common/IconCircle';
import { InputField } from '../../components/common/InputField';
import { PasswordRules, isPasswordValid } from '../../components/common/PasswordRules';
import { AuthScreenProps } from '../../navigation/types';
import { useAuthStore } from '../../store/authStore';
import { useTheme } from '../../theme/useTheme';
import { radius, spacing } from '../../theme/layout';
import { messageForError } from '../../types/auth';
import { useTypography } from '../../theme/typography';

export default function ResetPassword({
  navigation,
  route,
}: AuthScreenProps<'ResetPassword'>) {
  const { resetToken } = route.params;
  const resetPassword = useAuthStore((s) => s.resetPassword);

  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [errors, setErrors] = useState<Record<string, string | undefined>>({});
  const [formError, setFormError] = useState<string>();
  const [loading, setLoading] = useState(false);

  const colors = useTheme().colors;
  const typography = useTypography();
  const styles = useMemo(() => StyleSheet.create({
  content: {
    flexGrow: 1,
    justifyContent: 'center',
  },
  icon: {
    marginBottom: spacing.xl,
    alignSelf: 'center',
  },
  title: {
    ...typography.h1,
    textAlign: 'center',
    marginBottom: spacing.md,
  },
  subtitle: {
    ...typography.subtitle,
    textAlign: 'center',
    color: 'rgba(255,255,255,0.78)',
    marginBottom: spacing.xxxl,
  },
  formError: {
    ...typography.caption,
    color: '#E8705E',
    marginBottom: spacing.lg,
    textAlign: 'center',
  },
  button: {
    width: '100%',
    marginTop: spacing.sm,
  },
}), [colors]);

  const canSubmit = isPasswordValid(password) && confirm.length > 0 && password === confirm;

  const submit = async () => {
    const next: Record<string, string | undefined> = {
      password: !isPasswordValid(password)
        ? 'Password does not meet the requirements.'
        : undefined,
      confirm: confirm !== password ? 'Passwords do not match.' : undefined,
    };
    setErrors(next);
    setFormError(undefined);
    if (next.password || next.confirm) return;

    setLoading(true);
    try {
      await resetPassword(resetToken, password);
      Alert.alert('Password updated', 'You can now sign in with your new password.', [
        {
          text: 'OK',
          onPress: () =>
            navigation.reset({
              index: 0,
              routes: [{ name: 'SignIn' }],
            }),
        },
      ]);
    } catch (error) {
      setFormError(messageForError(error));
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthLayout contentStyle={styles.content}>
      <IconCircle name="lock" style={styles.icon} />
      <Text style={styles.title}>Reset Your Password</Text>
      <Text style={styles.subtitle}>Enter your new password below.</Text>

      <InputField
        value={password}
        onChangeText={setPassword}
        placeholder="Password"
        icon="lock"
        secure
        autoComplete="new-password"
        textContentType="newPassword"
        error={errors.password}
        testID="reset-password"
      />
      <PasswordRules password={password} />
      <InputField
        value={confirm}
        onChangeText={setConfirm}
        placeholder="Confirm password"
        icon="lock"
        secure
        autoComplete="new-password"
        textContentType="newPassword"
        error={errors.confirm}
        testID="reset-confirm"
      />

      {formError ? (
        <Text style={styles.formError}>{formError}</Text>
      ) : null}

      <Button
        label="Reset Password"
        variant="light"
        loading={loading}
        disabled={!canSubmit}
        onPress={() => void submit()}
        style={styles.button}
        testID="reset-submit"
      />
    </AuthLayout>
  );
}
