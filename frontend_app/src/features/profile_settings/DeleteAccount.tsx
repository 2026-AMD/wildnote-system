// DeleteAccount
import { MaterialCommunityIcons } from '@expo/vector-icons';
import { useMemo, useState } from 'react';
import { Alert, Pressable, StyleSheet, Text, View } from 'react-native';

import { AppScreen } from '../../components/app/AppScreen';
import { ProfileStackScreenProps } from '../../navigation/types';
import { useAuthStore } from '../../store/authStore';
import { useTheme } from '../../theme/useTheme';
import { radius, spacing } from '../../theme/layout';
import { fontFamilies, useTypography } from '../../theme/typography';
import { messageForError } from '../../types/auth';

export default function DeleteAccount({
  navigation,
}: ProfileStackScreenProps<'DeleteAccount'>) {
  const signOut = useAuthStore((s) => s.signOut);
  const [checked, setChecked] = useState(false);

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
  }), [colors]);

  const handleDelete = () => {
    if (!checked) return;
    // Ghi chú: service_auth chưa có endpoint xóa tài khoản — flow này
    // tạm thời chỉ đăng xuất. Nếu server chặn (SIGN_OUT_RESTRICTED trên
    // web với tài khoản mới) thì giữ phiên và báo lý do.
    signOut().catch((error) => {
      Alert.alert('Cannot sign out yet', messageForError(error), [{ text: 'OK' }]);
    });
  };

  return (
    <AppScreen title="Delete Account">
      <View style={styles.centerWrap}>
        <View style={styles.iconWrap}>
          <View style={styles.iconCircle}>
            <MaterialCommunityIcons name="sprout" size={44} color={colors.primary} />
          </View>
        </View>

        <Text style={styles.title}>Delete Your Account</Text>

        <Text style={styles.body}>
          Deleting your account will permanently remove all of your data,
          including your observations, journal entries, and challenges. This
          action cannot be undone.
        </Text>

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
          onPress={handleDelete}
          disabled={!checked}
          style={({ pressed }) => [
            styles.deleteBtn,
            !checked && styles.deleteDisabled,
            pressed && checked && styles.deletePressed,
          ]}
        >
          <Text style={styles.deleteText}>Delete account</Text>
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
