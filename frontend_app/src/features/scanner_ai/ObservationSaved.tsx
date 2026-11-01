// ObservationSaved
import { MaterialCommunityIcons } from '@expo/vector-icons';
import { useEffect, useMemo, useRef } from 'react';
import { Image, StyleSheet, Text, View } from 'react-native';
import Animated, { FadeInDown } from 'react-native-reanimated';

import { AppScreen } from '../../components/app/AppScreen';
import { ProgressBar } from '../../components/app/ProgressBar';
import { Button } from '../../components/common/Button';
import { useIsDesktop } from '../../hooks/useIsDesktop';
import { ScanStackScreenProps } from '../../navigation/types';
import { useCitizenStore } from '../../store/citizenStore';
import { useTheme } from '../../theme/useTheme';
import { radius, shadows, spacing } from '../../theme/layout';
import { fontFamilies, useTypography } from '../../theme/typography';

export default function ObservationSaved({
  navigation,
  route,
}: ScanStackScreenProps<'ObservationSaved'>) {
  const profile = useCitizenStore((s) => s.profile);
  const addXp = useCitizenStore((s) => s.addXp);
  const rewarded = useRef(false);
  const earnedXp = route.params?.eventBonusXp ?? 50;

  useEffect(() => {
    if (rewarded.current) return;
    rewarded.current = true;
    addXp(earnedXp);
  }, [addXp, earnedXp]);

  const colors = useTheme().colors;
  const typography = useTypography();
  const isDesktop = useIsDesktop();
  const styles = useMemo(
    () =>
      StyleSheet.create({
        body: {
          paddingTop: spacing.xxl,
          ...(isDesktop
            ? {
                flexDirection: 'row',
                alignItems: 'center',
                justifyContent: 'center',
                gap: spacing.xxxl,
              }
            : { alignItems: 'center' }),
        },
        iconCircle: {
          width: 92,
          height: 92,
          borderRadius: 46,
          backgroundColor: colors.primaryLight,
          alignItems: 'center',
          justifyContent: 'center',
          marginBottom: spacing.xl,
        },
        center: {
          textAlign: 'center',
        },
        xpPill: {
          flexDirection: 'row',
          alignItems: 'center',
          gap: 6,
          marginTop: spacing.lg,
          backgroundColor: colors.accentSoft,
          borderRadius: radius.pill,
          paddingHorizontal: spacing.lg,
          paddingVertical: spacing.sm,
        },
        xpText: {
          fontFamily: fontFamilies.bodySemi,
          fontSize: 13,
          color: colors.primary,
        },
        sub: {
          marginTop: spacing.md,
          marginBottom: spacing.xxl,
        },
        levelRow: {
          flexDirection: 'row',
          justifyContent: 'space-between',
          width: '100%',
          marginBottom: spacing.sm,
        },
        levelLabel: {
          fontFamily: fontFamilies.bodySemi,
          fontSize: 13,
          color: colors.textPrimary,
        },
        levelXp: {
          fontFamily: fontFamilies.body,
          fontSize: 13,
          color: colors.textMuted,
        },
        badge: {
          flexDirection: 'row',
          alignItems: 'center',
          gap: spacing.md,
          width: '100%',
          backgroundColor: colors.accentSoft,
          borderRadius: radius.xl,
          padding: spacing.lg,
          marginTop: spacing.xxl,
          ...shadows.card,
        },
        badgeIcon: {
          width: 44,
          height: 44,
          borderRadius: 22,
          backgroundColor: colors.surface,
          alignItems: 'center',
          justifyContent: 'center',
        },
        badgeTexts: {
          flex: 1,
        },
        badgeCaps: {
          fontFamily: fontFamilies.bodySemi,
          fontSize: 10,
          letterSpacing: 1,
          color: colors.textSecondary,
        },
        badgeName: {
          marginTop: 2,
          fontFamily: fontFamilies.headingSemi,
          fontSize: 20,
          color: colors.textPrimary,
        },
        btn: {
          width: '100%',
          marginTop: spacing.lg,
        },
        photoCard: {
          width: 440,
          height: 400,
          borderRadius: radius.xl,
          overflow: 'hidden',
          backgroundColor: colors.skeleton,
        },
        photoImg: {
          width: '100%',
          height: '100%',
        },
        rightCol: {
          width: 420,
        },
      }),
    [colors, isDesktop],
  );

  const contentBlock = (
    <>
      <View style={styles.iconCircle}>
        <MaterialCommunityIcons name="sprout" size={34} color={colors.primary} />
      </View>

      <Text style={[typography.h1, styles.center, { color: colors.textPrimary }]}>Observation Saved!</Text>

      <Animated.View entering={FadeInDown.delay(150).springify()} style={styles.xpPill}>
        <MaterialCommunityIcons name="leaf" size={14} color={colors.primary} />
        <Text style={styles.xpText}>
          {route.params?.eventTitle
            ? `+${earnedXp} XP (${route.params.eventTitle})`
            : `You earned ${earnedXp} XP`}
        </Text>
      </Animated.View>

      <Text style={[typography.subtitle, styles.center, styles.sub, { color: colors.textSecondary }]}>
        New species discovered!
      </Text>

      <View style={styles.levelRow}>
        <Text style={styles.levelLabel}>Level {profile.level}</Text>
        <Text style={styles.levelXp}>
          {profile.xp}/{profile.xpMax} XP
        </Text>
      </View>
      <ProgressBar progress={profile.xp / profile.xpMax} />

      <Animated.View entering={FadeInDown.delay(300).springify()} style={styles.badge}>
        <View style={styles.badgeIcon}>
          <MaterialCommunityIcons
            name="certificate-outline"
            size={22}
            color={colors.primary}
          />
        </View>
        <View style={styles.badgeTexts}>
          <Text style={styles.badgeCaps}>NEW BADGE</Text>
          <Text style={styles.badgeName}>Plant Explorer</Text>
        </View>
      </Animated.View>

      <Button
        label="View Journal"
        icon="book"
        onPress={() =>
          navigation.navigate('Journal', {
            screen: 'JournalMain',
          } as never)
        }
        style={styles.btn}
      />
      <Button
        label="Back to Home"
        variant="outline"
        onPress={() =>
          navigation.navigate('Home', { screen: 'HomeMain' } as never)
        }
        style={styles.btn}
      />
    </>
  );

  const store = useCitizenStore.getState();
  const photoSource = store.pickedPhotoUri
    ? { uri: store.pickedPhotoUri }
    : store.pendingScan?.image ?? null;

  if (isDesktop) {
    return (
      <AppScreen title="Observation" showBack={false} centerContent>
        <View style={styles.body}>
          {photoSource ? (
            <View style={styles.photoCard}>
              <Image source={photoSource} style={styles.photoImg} resizeMode="cover" />
            </View>
          ) : null}
          <View style={styles.rightCol}>{contentBlock}</View>
        </View>
      </AppScreen>
    );
  }

  return (
    <AppScreen title="Observation" showBack={false} centerContent>
      <View style={styles.body}>{contentBlock}</View>
    </AppScreen>
  );
}
