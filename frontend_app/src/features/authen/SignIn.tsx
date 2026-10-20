import { useMemo, useState } from 'react';
import { Image, Pressable, StyleSheet, Text, View } from 'react-native';

import { AuthLayout } from '../../components/common/AuthLayout';
import { Button } from '../../components/common/Button';
import { DividerText } from '../../components/common/DividerText';
import { InputField } from '../../components/common/InputField';
import { SocialAuthButtons } from '../../components/common/SocialAuthButtons';
import { AuthScreenProps } from '../../navigation/types';
import { useAuthStore } from '../../store/authStore';
import { useTheme } from '../../theme/useTheme';
import { radius, spacing } from '../../theme/layout';
import { messageForError } from '../../types/auth';
import { typography } from '../../theme/typography';
import { isValidEmail } from './validation';

export default function SignIn({ navigation }: AuthScreenProps<'SignIn'>) {
  const signIn = useAuthStore((s) => s.signIn);

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [emailError, setEmailError] = useState<string>();
  const [passwordError, setPasswordError] = useState<string>();
  const [formError, setFormError] = useState<string>();
  const [loading, setLoading] = useState(false);

  const colors = useTheme().colors;
  const styles = useMemo(() => StyleSheet.create({
  hero: {
    width: '100%',
    height: 150,
    borderRadius: radius.lg,
    marginTop: spacing.sm,
    marginBottom: spacing.xxl,
  },
  title: {
    ...typography.h1,
    marginBottom: spacing.xs,
  },
  subtitle: {
    ...typography.subtitle,
    marginBottom: spacing.xxl,
  },
  form: {
    width: '100%',
  },
  forgot: {
    alignSelf: 'flex-end',
    marginTop: -spacing.sm,
    marginBottom: spacing.xl,
  },
  forgotText: {
    ...typography.link,
    fontSize: 13,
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
  },
}), [colors]);

  const submit = async () => {
    const nextEmailError = !email
      ? 'Email is required.'
      : !isValidEmail(email)
        ? 'Enter a valid email address.'
        : undefined;
    const nextPasswordError = !password ? 'Password is required.' : undefined;
    setEmailError(nextEmailError);
    setPasswordError(nextPasswordError);
    setFormError(undefined);
    if (nextEmailError || nextPasswordError) return;

    setLoading(true);
    try {
      await signIn(email, password);
      // RootNavigator tự chuyển sang CitizenShell khi store đổi trạng thái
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
          <Text style={typography.subtitle}>Don't have an account? </Text>
          <Pressable onPress={() => navigation.navigate('SignUp')} hitSlop={spacing.sm}>
            <Text style={styles.footerLink}>Sign up</Text>
          </Pressable>
        </View>
      }
    >
      <Image
        source={require('../../../assets/images/signin-hero.png')}
        style={styles.hero}
        resizeMode="cover"
      />
      <Text style={styles.title}>Welcome back!</Text>
      <Text style={styles.subtitle}>Sign in to continue your journey.</Text>

      <View style={styles.form}>
          <InputField
            label="Email address"
            value={email}
            onChangeText={setEmail}
            placeholder="Email address"
            icon="mail"
            keyboardType="email-address"
            autoComplete="email"
            textContentType="emailAddress"
            error={emailError}
            testID="signin-email"
          />
          <InputField
            label="Password"
            value={password}
            onChangeText={setPassword}
            placeholder="Password"
            icon="lock"
            secure
            autoComplete="password"
            textContentType="password"
            error={passwordError}
            testID="signin-password"
          />
          <Pressable
            onPress={() => navigation.navigate('ForgotPassword')}
            style={styles.forgot}
            hitSlop={spacing.sm}
          >
            <Text style={styles.forgotText}>Forget password?</Text>
          </Pressable>

          {formError ? (
            <View style={styles.errorBox}>
              <Text style={styles.errorText}>{formError}</Text>
            </View>
          ) : null}

          <Button
            label="Log in"
            arrow
            loading={loading}
            onPress={() => void submit()}
            testID="signin-submit"
          />

          <DividerText text="or continue with" />
          <SocialAuthButtons layout="row" />
        </View>
    </AuthLayout>
  );
}
