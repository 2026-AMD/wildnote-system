// GuestPaywall
import { Modal, Pressable, StyleSheet, Text, View } from 'react-native';

import { useAuthStore } from '../../store/authStore';
import { useTheme } from '../../theme/useTheme';
import { radius, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';

export function GuestPaywall() {
  const open = useAuthStore((s) => s.paywallOpen);
  const reason = useAuthStore((s) => s.paywallReason);
  const setPaywallOpen = useAuthStore((s) => s.setPaywallOpen);
  const startAuthFlow = useAuthStore((s) => s.startAuthFlow);
  const colors = useTheme().colors;

  const copy =
    reason === 'scan'
      ? {
          icon: '🔍',
          title: 'Identify any species',
          body: 'Sign in so AI can identify this species for you and save it to your personal collection.',
        }
      : {
          icon: '🌱',
          title: 'Join the community',
          body: 'Sign in to like and save posts, join challenges, and earn XP together with the Wildnote community.',
        };

  const styles = StyleSheet.create({
    overlay: {
      flex: 1,
      backgroundColor: 'rgba(3, 20, 5, 0.55)',
      alignItems: 'center',
      justifyContent: 'center',
      padding: spacing.xl,
    },
    card: {
      width: '100%',
      maxWidth: 380,
      backgroundColor: colors.surface,
      borderRadius: radius.xl,
      borderWidth: 1,
      borderColor: colors.border,
      padding: spacing.xl,
      alignItems: 'center',
      gap: spacing.md,
    },
    iconCircle: {
      width: 64,
      height: 64,
      borderRadius: 32,
      backgroundColor: colors.accentSoft,
      alignItems: 'center',
      justifyContent: 'center',
    },
    title: {
      fontFamily: fontFamilies.heading,
      fontSize: 20,
      color: colors.textPrimary,
      textAlign: 'center',
    },
    body: {
      fontFamily: fontFamilies.body,
      fontSize: 14,
      lineHeight: 21,
      color: colors.textSecondary,
      textAlign: 'center',
    },
    primary: {
      width: '100%',
      backgroundColor: colors.primary,
      borderRadius: radius.pill,
      paddingVertical: 14,
      alignItems: 'center',
    },
    primaryText: {
      fontFamily: fontFamilies.bodyBold,
      fontSize: 15,
      color: colors.onPrimary,
    },
    ghost: {
      width: '100%',
      borderRadius: radius.pill,
      paddingVertical: 12,
      alignItems: 'center',
    },
    ghostText: {
      fontFamily: fontFamilies.bodyMedium,
      fontSize: 14,
      color: colors.textMuted,
    },
  });

  return (
    <Modal
      visible={open}
      transparent
      animationType="fade"
      statusBarTranslucent
      onRequestClose={() => setPaywallOpen(false)}
    >
      <Pressable style={styles.overlay} onPress={() => setPaywallOpen(false)}>
        <Pressable style={styles.card} onPress={() => {}}>
          <View style={styles.iconCircle}>
            <Text style={{ fontSize: 28 }}>{copy.icon}</Text>
          </View>
          <Text style={styles.title}>{copy.title}</Text>
          <Text style={styles.body}>{copy.body}</Text>
          <Pressable
            style={({ pressed }) => [styles.primary, pressed && { opacity: 0.85 }]}
            onPress={() => startAuthFlow('scan')}
          >
            <Text style={styles.primaryText}>Sign in / Create account</Text>
          </Pressable>
          <Pressable
            style={({ pressed }) => [styles.ghost, pressed && { opacity: 0.7 }]}
            onPress={() => setPaywallOpen(false)}
          >
            <Text style={styles.ghostText}>Maybe later</Text>
          </Pressable>
        </Pressable>
      </Pressable>
    </Modal>
  );
}
