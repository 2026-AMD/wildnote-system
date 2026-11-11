import { FontAwesome5 } from '@expo/vector-icons';
import axios from 'axios';
import { useEffect, useMemo, useState } from 'react';
import { ActivityIndicator, Pressable, StyleSheet, Text, View } from 'react-native';

import { API_BASE, NGROK_SKIP_HEADERS } from '../../api/base';
import { isDevDriver } from '../../api/drivers';
import { isSocialSignInSupported, useSocialSignIn, SocialProvider } from '../../hooks/useSocialSignIn';
import { messageForError } from '../../types/auth';

import { useTheme } from '../../theme/useTheme';
import { radius, sizes, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';

interface SocialAuthButtonsProps {
  layout?: 'row' | 'column';
  disabled?: boolean;
}

const SOCIALS = [
  { key: 'google', label: 'Google', icon: 'google' as const, color: '#DB4437' },
  { key: 'facebook', label: 'Facebook', icon: 'facebook-f' as const, color: '#1877F2' },
] as const;

export function SocialAuthButtons({ layout = 'row', disabled = false }: SocialAuthButtonsProps) {
  const colors = useTheme().colors;
  const [providers, setProviders] = useState<Record<SocialProvider, boolean>>({ google: false, facebook: false });
  const [busy, setBusy] = useState<SocialProvider | null>(null);
  const [error, setError] = useState<string>();
  const [checked, setChecked] = useState(false);
  const supported = isSocialSignInSupported();
  useEffect(() => {
    if (!supported) {
      setChecked(true);
      return;
    }
    if (isDevDriver) {
      setChecked(true);
      return;
    }
    let active = true;
    axios.get<Record<SocialProvider, boolean>>(`${API_BASE}/auth/oauth/providers`, { timeout: 10000, headers: { ...NGROK_SKIP_HEADERS } })
      .then(({ data }) => { if (active) setProviders(data); })
      .catch(() => { if (active) setError('Social sign-in is unavailable. Please try again later.'); })
      .finally(() => { if (active) setChecked(true); });
    return () => { active = false; };
  }, [supported]);
  const styles = useMemo(() => createStyles(colors), [colors]);
  return (
    <View style={styles.wrap}>
      <View style={layout === 'row' ? styles.row : styles.column}>
        {SOCIALS.map((social) => (
          <SocialButton
            key={social.key}
            social={social}
            layout={layout}
            styles={styles}
            disabled={disabled || !!busy || !providers[social.key] || isDevDriver}
            loading={busy === social.key}
            onStart={() => { setError(undefined); setBusy(social.key); }}
            onFinish={() => setBusy(null)}
            onError={setError}
          />
        ))}
      </View>
      {error ? <Text accessibilityRole="alert" style={{ color: colors.error, marginTop: spacing.sm }}>{error}</Text> : null}
      {!supported ? (
        <Text style={{ color: colors.textMuted, marginTop: spacing.sm }}>
          Google and Facebook sign-in require a Wildnote development build on mobile. Expo Go cannot return to this app after sign-in.
        </Text>
      ) : checked && !error && !providers.google && !providers.facebook ? (
        <Text style={{ color: colors.textMuted, marginTop: spacing.sm }}>
          Google and Facebook sign-in are not available yet. You can use email to continue.
        </Text>
      ) : null}
    </View>
  );
}

function SocialButton({ social, layout, styles, disabled, loading, onStart, onFinish, onError }: {
  social: typeof SOCIALS[number];
  layout: 'row' | 'column';
  styles: ReturnType<typeof createStyles>;
  disabled: boolean;
  loading: boolean;
  onStart: () => void;
  onFinish: () => void;
  onError: (message: string) => void;
}) {
  const colors = useTheme().colors;
  const { ready, signIn } = useSocialSignIn(social.key);
  const unavailable = disabled || !ready;
  return (
    <Pressable
      disabled={unavailable}
      onPress={() => {
        onStart();
        void signIn().catch((error: unknown) => onError(messageForError(error))).finally(onFinish);
      }}
      accessibilityRole="button"
      accessibilityLabel={`Continue with ${social.label}`}
      accessibilityState={{ disabled: unavailable, busy: loading }}
      style={({ pressed }) => [
        styles.button,
        layout === 'row' ? styles.flex : styles.fullWidth,
        pressed && !unavailable && styles.pressed,
        unavailable && styles.disabled,
      ]}
    >
      {loading ? <ActivityIndicator size="small" color={colors.textPrimary} style={styles.icon} /> : <FontAwesome5
        name={social.icon}
        size={16}
        color={unavailable ? colors.textMuted : social.color}
        style={styles.icon}
      />}
      <Text style={[styles.label, unavailable && styles.labelDisabled]}>
        {layout === 'row' ? social.label : `Continue with ${social.label}`}
      </Text>
    </Pressable>
  );
}

function createStyles(colors: ReturnType<typeof useTheme>['colors']) {
  return StyleSheet.create({
    wrap: {
      width: '100%',
    },
    row: {
      flexDirection: 'row',
      gap: spacing.md,
    },
    column: {
      gap: spacing.md,
    },
    button: {
      flexDirection: 'row',
      alignItems: 'center',
      justifyContent: 'center',
      height: sizes.buttonHeight,
      borderRadius: radius.pill,
      borderWidth: 1,
      borderColor: colors.border,
      backgroundColor: colors.surface,
      paddingHorizontal: spacing.lg,
    },
    flex: {
      flex: 1,
    },
    fullWidth: {
      width: '100%',
    },
    pressed: {
      backgroundColor: colors.accentSoft,
    },
    disabled: {
      opacity: 0.7,
    },
    icon: {
      marginRight: spacing.sm,
    },
    label: {
      fontFamily: fontFamilies.bodyMedium,
      fontSize: 15,
      color: colors.textPrimary,
    },
    labelDisabled: {
      color: colors.textMuted,
    },
  });
}
