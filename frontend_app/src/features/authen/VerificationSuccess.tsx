import { useState } from 'react';
import { StyleSheet, Text } from 'react-native';

import { AuthLayout } from '../../components/common/AuthLayout';
import { Button } from '../../components/common/Button';
import { IconCircle } from '../../components/common/IconCircle';
import { AuthScreenProps } from '../../navigation/types';
import { useAuthStore } from '../../store/authStore';
import { spacing } from '../../theme/layout';
import { typography } from '../../theme/typography';

export default function VerificationSuccess({
  navigation,
  route,
}: AuthScreenProps<'VerificationSuccess'>) {
  const { purpose, session, resetToken } = route.params;
  const startSession = useAuthStore((s) => s.startSession);
  const [loading, setLoading] = useState(false);

  const isSignup = purpose === 'signup';

  const onContinue = async () => {
    if (isSignup) {
      if (!session) return;
      setLoading(true);
      try {
        // Bật trạng thái đăng nhập → RootNavigator chuyển sang CitizenShell
        await startSession(session);
      } finally {
        setLoading(false);
      }
      return;
    }
    if (!resetToken) return;
    navigation.replace('ResetPassword', { resetToken });
  };

  return (
    <AuthLayout contentStyle={styles.content}>
      <IconCircle name="check-circle" style={styles.icon} />
      <Text style={styles.title}>
        {isSignup ? 'Verification successful' : 'Code verified'}
      </Text>
      <Text style={styles.subtitle}>
        {isSignup
          ? 'Your email has been verified.'
          : 'You can now set a new password.'}
      </Text>
      <Button
        label="Continue"
        arrow
        loading={loading}
        onPress={() => void onContinue()}
        style={styles.button}
        testID="success-continue"
      />
    </AuthLayout>
  );
}

const styles = StyleSheet.create({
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
    marginBottom: spacing.xxxl,
  },
  button: {
    width: '100%',
  },
});
