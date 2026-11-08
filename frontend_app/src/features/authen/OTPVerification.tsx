import { useEffect, useMemo, useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import { AuthLayout } from '../../components/common/AuthLayout';
import { Button } from '../../components/common/Button';
import { IconCircle } from '../../components/common/IconCircle';
import { OtpInput } from '../../components/common/OtpInput';
import { AuthScreenProps } from '../../navigation/types';
import { getDevOtpHint, isDevDriver, useAuthStore } from '../../store/authStore';
import { useTheme } from '../../theme/useTheme';
import { radius, spacing } from '../../theme/layout';
import { messageForError } from '../../types/auth';
import { useTypography } from '../../theme/typography';

const OTP_LENGTH = 6;
const RESEND_SECONDS = 60;

export default function OTPVerification({
  navigation,
  route,
}: AuthScreenProps<'OTPVerification'>) {
  const { email, purpose } = route.params;
  const verifyOtp = useAuthStore((s) => s.verifyOtp);
  const resendOtp = useAuthStore((s) => s.resendOtp);

  const [otp, setOtp] = useState('');
  const [error, setError] = useState<string>();
  const [loading, setLoading] = useState(false);
  const [secondsLeft, setSecondsLeft] = useState(RESEND_SECONDS);
  const [devHint, setDevHint] = useState(() =>
    isDevDriver ? getDevOtpHint(email) : null,
  );

  useEffect(() => {
    if (secondsLeft <= 0) return undefined;
    const timer = setInterval(() => {
      setSecondsLeft((s) => (s <= 1 ? 0 : s - 1));
    }, 1000);
    return () => clearInterval(timer);
  }, [secondsLeft]);

  const countdownLabel = useMemo(() => {
    const mm = Math.floor(secondsLeft / 60);
    const ss = (secondsLeft % 60).toString().padStart(2, '0');
    return `${mm.toString().padStart(2, '0')}:${ss}`;
  }, [secondsLeft]);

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
  email: {
    fontFamily: 'Inter_600SemiBold',
    color: colors.textOnDark,
  },
  otp: {
    marginBottom: spacing.lg,
  },
  error: {
    ...typography.caption,
    color: colors.error,
    marginBottom: spacing.md,
    textAlign: 'center',
  },
  devHint: {
    borderWidth: 1,
    borderStyle: 'dashed',
    borderColor: colors.lime,
    borderRadius: radius.md,
    paddingHorizontal: spacing.lg,
    paddingVertical: spacing.sm,
    marginBottom: spacing.lg,
    backgroundColor: colors.accentSoft,
  },
  devHintText: {
    ...typography.caption,
    color: colors.olive,
    fontFamily: 'Inter_600SemiBold',
  },
  resendRow: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: spacing.xxxl,
  },
  resendLink: {
    ...typography.link,
    fontSize: 13,
    color: '#FFFFFF',
    textDecorationLine: 'underline',
  },
  resendDisabled: {
    color: 'rgba(255,255,255,0.55)',
  },
  footerHint: {
    ...typography.subtitle,
    color: 'rgba(255,255,255,0.78)',
  },
  button: {
    width: '100%',
  },
}), [colors]);

  const verify = async (code: string) => {
    setLoading(true);
    setError(undefined);
    try {
      const result = await verifyOtp(email, code, purpose);
      if (result.kind === 'session') {
        navigation.replace('VerificationSuccess', { purpose, session: result.session });
      } else if (result.kind === 'reset') {
        navigation.replace('VerificationSuccess', { purpose, resetToken: result.resetToken });
      } else {
        throw new Error('This confirmation code belongs to a different action.');
      }
    } catch (err) {
      setError(messageForError(err));
      setOtp('');
    } finally {
      setLoading(false);
    }
  };

  const resend = async () => {
    if (secondsLeft > 0) return;
    setError(undefined);
    try {
      await resendOtp(email, purpose);
      setSecondsLeft(RESEND_SECONDS);
      setDevHint(isDevDriver ? getDevOtpHint(email) : null);
    } catch (err) {
      setError(messageForError(err));
      setSecondsLeft(RESEND_SECONDS);
    }
  };

  return (
    <AuthLayout contentStyle={styles.content}>
      <IconCircle name="mail" style={styles.icon} />
      <Text style={styles.title}>Verify your email</Text>
      <Text style={styles.subtitle}>
        We've sent a 6-digit verification code to{'\n'}
        <Text style={styles.email}>{email}</Text>
      </Text>

      <OtpInput
        length={OTP_LENGTH}
        value={otp}
        onChange={setOtp}
        onComplete={(code) => void verify(code)}
        error={!!error}
        editable={!loading}
        style={styles.otp}
        testID="otp-input"
      />

      {error ? <Text style={styles.error}>{error}</Text> : null}

      {devHint ? (
        <View style={styles.devHint}>
          <Text style={styles.devHintText}>DEV OTP: {devHint}</Text>
        </View>
      ) : null}

      <View style={styles.resendRow}>
        <Text style={styles.footerHint}>Didn't receive the code? </Text>
        <Pressable onPress={() => void resend()} disabled={secondsLeft > 0} hitSlop={spacing.sm}>
          <Text style={[styles.resendLink, secondsLeft > 0 && styles.resendDisabled]}>
            {secondsLeft > 0 ? `Resend (${countdownLabel})` : 'Resend now'}
          </Text>
        </Pressable>
      </View>

      <Button
        label="Verify"
        variant="light"
        loading={loading}
        disabled={otp.length < OTP_LENGTH}
        onPress={() => void verify(otp)}
        style={styles.button}
        testID="otp-verify"
      />
    </AuthLayout>
  );
}
