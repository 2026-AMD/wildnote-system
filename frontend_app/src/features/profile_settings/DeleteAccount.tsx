// DeleteAccount
import { MaterialCommunityIcons } from '@expo/vector-icons';
import { useMemo, useState } from 'react';
import { Alert, Pressable, StyleSheet, Text, View } from 'react-native';

import { AppScreen } from '../../components/app/AppScreen';
import { InputField } from '../../components/common/InputField';
import { ProfileStackScreenProps } from '../../navigation/types';
import { useAuthStore } from '../../store/authStore';
import { useTheme } from '../../theme/useTheme';
import { radius, spacing } from '../../theme/layout';
import { fontFamilies, useTypography } from '../../theme/typography';
import { messageForError } from '../../types/auth';

export default function DeleteAccount({
  navigation,
}: ProfileStackScreenProps<'DeleteAccount'>) {
  const user = useAuthStore((s) => s.user);
  const verifyOtp = useAuthStore((s) => s.verifyOtp);
  const requestDeletionCode = useAuthStore((s) => s.requestDeletionCode);
  const deleteAccount = useAuthStore((s) => s.deleteAccount);
  const [checked, setChecked] = useState(false);
  const [step, setStep] = useState<'warning' | 'code'>('warning');
  const [otp, setOtp] = useState('');
  const [loading, setLoading] = useState(false);

  const colors = useTheme().colors;
  const typography = useTypography();
  const styles = useMemo(() => StyleSheet.create({
    iconWrap: {
      alignItems: 'center',
      marginTop: spacing.xl,
      marginBottom: spacing.lg,
    },
    iconCircle: {
      width: 96,
      height: 96,
      borderRadius: 48,
      backgroundColor: colors.primaryLight,
      alignItems: 'center',
      justifyContent: 'center',
    },
    title: {
      fontFamily: fontFamilies.heading,
      fontSize: 28,
      color: colors.textPrimary,
      textAlign: 'center',
    },
    body: {
      ...typography.subtitle,
      color: colors.textSecondary,
      textAlign: 'center',
      marginTop: spacing.md,
    },
    checkRow: {
      flexDirection: 'row',
      alignItems: 'center',
      gap: spacing.sm,
      marginTop: spacing.xl,
    },
    checkbox: {
      width: 22,
      height: 22,
      borderRadius: 6,
      borderWidth: 1.5,
      borderColor: colors.border,
      alignItems: 'center',
      justifyContent: 'center',
      backgroundColor: colors.surface,
    },
    checkboxChecked: {
      backgroundColor: colors.error,
      borderColor: colors.error,
    },
    checkMark: {
      color: '#FFFFFF',
      fontSize: 13,
      fontWeight: '700',
    },
    checkLabel: {
      flex: 1,
      fontFamily: fontFamilies.body,
      fontSize: 13,
      color: colors.textPrimary,
    },
    spacer: {
      height: spacing.xxl,
    },
    deleteBtn: {
      height: 52,
      borderRadius: radius.pill,
      backgroundColor: colors.error,
      alignItems: 'center',
      justifyContent: 'center',
    },
    deleteDisabled: {
      opacity: 0.4,
    },
    deletePressed: {
      opacity: 0.85,
    },
    deleteText: {
      fontFamily: fontFamilies.bodySemi,
      fontSize: 15,
      color: '#FFFFFF',
    },
    cancel: {
      height: 52,
      borderRadius: radius.pill,
      borderWidth: 1,
      borderColor: colors.border,
      backgroundColor: colors.surface,
      alignItems: 'center',
      justifyContent: 'center',
      marginTop: spacing.md,
    },
    cancelPressed: {
      backgroundColor: colors.accentSoft,
    },
    cancelText: {
      fontFamily: fontFamilies.bodyMedium,
      fontSize: 15,
      color: colors.textPrimary,
    },
    centerWrap: {
      width: '100%',
      maxWidth: 640,
      alignSelf: 'center',
    },
    codeWrap: {
      marginTop: spacing.xl,
    },
    resend: {
      alignSelf: 'center',
      padding: spacing.sm,
    },
    resendText: {
      color: colors.primary,
      fontFamily: fontFamilies.bodySemi,
      fontSize: 13,
    },
  }), [colors]);

  const sendCode = async () => {
    setLoading(true);
    try {
      await requestDeletionCode();
      setStep('code');
      Alert.alert('Confirmation code sent', `Check ${user?.email ?? 'your email'}.`);
    } catch (error) {
      Alert.alert('Could not send code', messageForError(error));
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async () => {
    if (!checked || loading) return;
    if (step === 'warning') {
      await sendCode();
      return;
    }
    if (!/^\d{6}$/.test(otp) || !user?.email) {
      Alert.alert('Invalid code', 'Enter the 6-digit code sent to your email.');
      return;
    }
    setLoading(true);
    try {
      const result = await verifyOtp(user.email, otp, 'delete');
      if (result.kind !== 'delete') throw new Error('Invalid deletion confirmation.');
      await deleteAccount(result.deletionToken);
    } catch (error) {
      Alert.alert('Could not delete account', messageForError(error));
    } finally {
      setLoading(false);
    }
  };

  return (
    <AppScreen title="Delete Account">
      <View style={styles.centerWrap}>
        <View style={styles.iconWrap}>
          <View style={styles.iconCircle}>
            <MaterialCommunityIcons name="sprout" size={44} color={colors.primary} />
          </View>
        </View>

        <Text style={styles.title}>
          {step === 'warning' ? 'Delete Your Account' : 'Confirm Account Deletion'}
        </Text>

        <Text style={styles.body}>
          {step === 'warning'
            ? 'Deleting your account will permanently remove all of your data, including your observations, journal entries, and challenges. This action cannot be undone.'
            : `Enter the 6-digit confirmation code sent to ${user?.email ?? 'your email'}.`}
        </Text>

        {step === 'code' ? (
          <View style={styles.codeWrap}>
            <InputField
              label="Confirmation code"
              value={otp}
              onChangeText={(value) => setOtp(value.replace(/\D/g, '').slice(0, 6))}
              placeholder="000000"
              keyboardType="number-pad"
              autoComplete="one-time-code"
            />
            <Pressable onPress={() => void sendCode()} disabled={loading} style={styles.resend}>
              <Text style={styles.resendText}>Send a new code</Text>
            </Pressable>
          </View>
        ) : null}

        <Pressable
          onPress={() => setChecked((v) => !v)}
          style={styles.checkRow}
          hitSlop={8}
        >
          <View style={[styles.checkbox, checked && styles.checkboxChecked]}>
            {checked ? <Text style={styles.checkMark}>✓</Text> : null}
          </View>
          <Text style={styles.checkLabel}>
            I understand that this action is permanent.
          </Text>
        </Pressable>

        <View style={styles.spacer} />

        <Pressable
          onPress={() => void handleDelete()}
          disabled={!checked || loading}
          style={({ pressed }) => [
            styles.deleteBtn,
            (!checked || loading) && styles.deleteDisabled,
            pressed && checked && !loading && styles.deletePressed,
          ]}
        >
          <Text style={styles.deleteText}>
            {loading ? 'Please wait…' : step === 'warning' ? 'Send confirmation code' : 'Permanently delete account'}
          </Text>
        </Pressable>

        <Pressable
          onPress={() => navigation.goBack()}
          style={({ pressed }) => [styles.cancel, pressed && styles.cancelPressed]}
        >
          <Text style={styles.cancelText}>Cancel</Text>
        </Pressable>
      </View>
    </AppScreen>
  );
}
