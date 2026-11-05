import { useMemo, useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import { AuthLayout } from '../../components/common/AuthLayout';
import { Button } from '../../components/common/Button';
import { DividerText } from '../../components/common/DividerText';
import { InputField } from '../../components/common/InputField';
import { PasswordRules, isPasswordValid } from '../../components/common/PasswordRules';
import { SocialAuthButtons } from '../../components/common/SocialAuthButtons';
import { AuthScreenProps } from '../../navigation/types';
import { useAuthStore } from '../../store/authStore';
import { useTheme } from '../../theme/useTheme';
import { radius, spacing } from '../../theme/layout';
import { messageForError } from '../../types/auth';
import { useTypography } from '../../theme/typography';
import { isNonEmpty, isValidEmail } from './validation';

export default function SignUp({ navigation }: AuthScreenProps<'SignUp'>) {
  const signUp = useAuthStore((s) => s.signUp);

  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [errors, setErrors] = useState<Record<string, string | undefined>>({});
  const [formError, setFormError] = useState<string>();
  const [loading, setLoading] = useState(false);

  const colors = useTheme().colors;
  const typography = useTypography();
  const styles = useMemo(() => StyleSheet.create({
  title: {
    ...typography.h1,
    marginTop: spacing.sm,
    marginBottom: spacing.sm,
  },
  subtitle: {
    ...typography.subtitle,
    color: 'rgba(255,255,255,0.78)',
    marginBottom: spacing.xxl,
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
  footerRow: {
    flexDirection: 'row',
    justifyContent: 'center',
    alignItems: 'center',
  },
  footerLink: {
    ...typography.link,
    fontFamily: 'Inter_600SemiBold',
    color: '#FFFFFF',
    textDecorationLine: 'underline',
  },
}), [colors]);

  const submit = async () => {
    const next: Record<string, string | undefined> = {
      fullName: !isNonEmpty(fullName) ? 'Full name is required.' : undefined,
      email: !email
        ? 'Email is required.'
        : !isValidEmail(email)
          ? 'Enter a valid email address.'
          : undefined,
      password: !password
        ? 'Password is required.'
        : !isPasswordValid(password)
          ? 'Password does not meet the requirements.'
          : undefined,
      confirm: confirm !== password ? 'Passwords do not match.' : undefined,
    };
    setErrors(next);
    setFormError(undefined);
    if (Object.values(next).some(Boolean)) return;

    setLoading(true);
    try {
      await signUp(email, password, fullName);
      navigation.navigate('OTPVerification', { email, purpose: 'signup' });
    } catch (error) {
      setFormError(messageForError(error));
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthLayout
      footer={
        <View style={styles.footerRow}>
          <Text style={[typography.subtitle, { color: 'rgba(255,255,255,0.78)' }]}>Already have an account? </Text>
          <Pressable onPress={() => navigation.navigate('SignIn')} hitSlop={spacing.sm}>
            <Text style={styles.footerLink}>Log in</Text>
          </Pressable>
        </View>
      }
    >
      <Text style={styles.title}>Create your account</Text>
      <Text style={styles.subtitle}>
        Join Wildnote and start exploring the nature around you.
      </Text>

      <InputField
        label="Full name"
        value={fullName}
        onChangeText={setFullName}
        placeholder="Full name"
        icon="user"
        autoCapitalize="words"
        textContentType="name"
        error={errors.fullName}
        testID="signup-name"
      />
      <InputField
        label="Email address"
        value={email}
        onChangeText={setEmail}
        placeholder="Email address"
        icon="mail"
        keyboardType="email-address"
        autoComplete="email"
        textContentType="emailAddress"
        error={errors.email}
        testID="signup-email"
      />
      <InputField
        label="Password"
        value={password}
        onChangeText={setPassword}
        placeholder="Password"
        icon="lock"
        secure
        autoComplete="new-password"
        textContentType="newPassword"
        error={errors.password}
        testID="signup-password"
      />
      <PasswordRules password={password} />
      <InputField
        label="Confirm password"
        value={confirm}
        onChangeText={setConfirm}
        placeholder="Confirm password"
        icon="lock"
        secure
        autoComplete="new-password"
        textContentType="newPassword"
        error={errors.confirm}
        testID="signup-confirm"
      />

      {formError ? (
        <View style={styles.errorBox}>
          <Text style={styles.errorText}>{formError}</Text>
        </View>
      ) : null}

      <Button
        label="Sign up"
        variant="light"
        arrow
        loading={loading}
        onPress={() => void submit()}
        testID="signup-submit"
      />

      <DividerText text="or" />
      <SocialAuthButtons layout="column" disabled={loading} />
    </AuthLayout>
  );
}
