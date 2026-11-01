import { useMemo, useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import { forgotPassword } from '../../api/auth';
import { AuthLayout } from '../../components/common/AuthLayout';
import { Button } from '../../components/common/Button';
import { IconCircle } from '../../components/common/IconCircle';
import { InputField } from '../../components/common/InputField';
import { AuthScreenProps } from '../../navigation/types';
import { useTheme } from '../../theme/useTheme';
import { radius, spacing } from '../../theme/layout';
import { messageForError } from '../../types/auth';
import { useTypography } from '../../theme/typography';
import { isValidEmail } from './validation';

export default function ForgotPassword({
  navigation,
}: AuthScreenProps<'ForgotPassword'>) {
  const [email, setEmail] = useState('');
  const [emailError, setEmailError] = useState<string>();
  const [formError, setFormError] = useState<string>();
  const [loading, setLoading] = useState(false);

  const colors = useTheme().colors;
  const typography = useTypography();
  const styles = useMemo(() => StyleSheet.create({
  content: {
    flexGrow: 1,
    alignItems: 'center',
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
  form: {
    width: '100%',
  },
  errorBox: {
    backgroundColor: colors.errorBg,
    borderRadius: radius.md,
    padding: spacing.md,
    marginBottom: spacing.lg,
  },
  errorText: {
    ...typography.caption,
    color: colors.error,
  },
  back: {
    alignItems: 'center',
    marginTop: spacing.xl,
  },
  backText: {
    ...typography.link,
    fontFamily: 'Inter_600SemiBold',
    color: '#FFFFFF',
    textDecorationLine: 'underline',
  },
}), [colors]);

  const submit = async () => {
    const nextEmailError = !email
      ? 'Email is required.'
      : !isValidEmail(email)
        ? 'Enter a valid email address.'
        : undefined;
    setEmailError(nextEmailError);
    setFormError(undefined);
    if (nextEmailError) return;

    setLoading(true);
    try {
      await forgotPassword(email);
      navigation.navigate('OTPVerification', { email, purpose: 'reset' });
    } catch (error) {
      setFormError(messageForError(error));
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthLayout contentStyle={styles.content}>
      <IconCircle name="mail" style={styles.icon} />
      <Text style={styles.title}>Forgot Password</Text>
      <Text style={styles.subtitle}>
        Enter your email address and we'll send you a code to reset your password.
      </Text>

      <View style={styles.form}>
        <InputField
          label="Email address"
          value={email}
          onChangeText={setEmail}
          placeholder="xxxx@gmail.com"
          icon="mail"
          keyboardType="email-address"
          autoComplete="email"
          textContentType="emailAddress"
          error={emailError}
          testID="forgot-email"
        />

        {formError ? (
          <View style={styles.errorBox}>
            <Text style={styles.errorText}>{formError}</Text>
          </View>
        ) : null}

        <Button
          label="Send Reset Code"
          variant="light"
          arrow
          loading={loading}
          onPress={() => void submit()}
          testID="forgot-submit"
        />

        <Pressable
          onPress={() => navigation.goBack()}
          style={styles.back}
          hitSlop={spacing.sm}
        >
          <Text style={styles.backText}>Back to Login</Text>
        </Pressable>
      </View>
    </AuthLayout>
  );
}
