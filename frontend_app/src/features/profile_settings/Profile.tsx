// Profile
import { Feather, MaterialCommunityIcons } from '@expo/vector-icons';
import { useMemo } from 'react';
import { Image, Pressable, StyleSheet, Text, View } from 'react-native';

import { citizenBadges, getSpeciesById, speciesImages } from '../../api/mock/mockData';
import { AppScreen } from '../../components/app/AppScreen';
import { EmptyState } from '../../components/app/EmptyState';
import { ListRowCard } from '../../components/app/ListRowCard';
import { SectionTitle } from '../../components/app/SectionTitle';
import { useIsDesktop } from '../../hooks/useIsDesktop';
import { ProfileStackScreenProps } from '../../navigation/types';
import { useCitizenStore } from '../../store/citizenStore';
import { useTheme } from '../../theme/useTheme';
import { radius, shadows, spacing } from '../../theme/layout';
import { fontFamilies, typography } from '../../theme/typography';

export default function Profile({
  navigation,
}: ProfileStackScreenProps<'ProfileMain'>) {
  const profile = useCitizenStore((s) => s.profile);
  const journal = useCitizenStore((s) => s.journal);
  const recent = journal[0];
  const recentSpecies = recent?.speciesId ? getSpeciesById(recent.speciesId) : null;
  const recentTitle = recent
    ? recent.speciesName ?? recentSpecies?.common ?? 'Unknown species'
    : '';
  const recentImage = recent
    ? recentSpecies?.image ?? recent.photos[0] ?? speciesImages.unknownplant
    : null;
  const isDesktop = useIsDesktop();

  const colors = useTheme().colors;
  const styles = useMemo(() => StyleSheet.create({
    headRow: {
      flexDirection: 'row',
      alignItems: 'center',
      gap: spacing.md,
      marginTop: spacing.sm,
    },
    avatar: {
      width: 72,
      height: 72,
      borderRadius: 36,
      backgroundColor: colors.skeleton,
    },
    headTexts: {
      flex: 1,
    },
    name: {
      fontFamily: fontFamilies.heading,
      fontSize: 26,
      color: colors.textPrimary,
    },
    title: {
      fontFamily: fontFamilies.body,
      fontSize: 12,
      color: colors.textSecondary,
      marginBottom: spacing.sm,
    },
    editPill: {
      alignSelf: 'flex-start',
      borderWidth: 1,
      borderColor: colors.border,
      backgroundColor: colors.surface,
      borderRadius: radius.pill,
      paddingHorizontal: spacing.md,
      paddingVertical: 5,
    },
    editPillText: {
      fontFamily: fontFamilies.bodyMedium,
      fontSize: 12,
      color: colors.textPrimary,
    },
    pressed: {
      opacity: 0.6,
    },
    stats: {
      flexDirection: 'row',
      backgroundColor: colors.accentSoft,
      borderRadius: radius.xl,
      paddingVertical: spacing.lg,
      marginTop: isDesktop ? spacing.sm : spacing.xl,
      ...shadows.card,
    },
    stat: {
      flex: 1,
      alignItems: 'center',
      gap: 2,
    },
    statDivider: {
      width: StyleSheet.hairlineWidth,
      backgroundColor: colors.border,
    },
    statValue: {
      fontFamily: fontFamilies.headingSemi,
      fontSize: 19,
      color: colors.textPrimary,
    },
    statLabel: {
      fontFamily: fontFamilies.body,
      fontSize: 11,
      color: colors.textSecondary,
    },
    section: {
      marginTop: spacing.xl,
      marginBottom: spacing.md,
    },
    sectionRow: {
      flexDirection: 'row',
      alignItems: 'center',
      justifyContent: 'space-between',
      marginTop: spacing.xl,
      marginBottom: spacing.md,
    },
    badges: {
      flexDirection: 'row',
      justifyContent: 'space-around',
    },
    badgeItem: {
      alignItems: 'center',
      gap: 6,
    },
    badgeCircle: {
      width: 62,
      height: 62,
      borderRadius: 31,
      backgroundColor: colors.primaryLight,
      alignItems: 'center',
      justifyContent: 'center',
    },
    badgeName: {
      fontFamily: fontFamilies.bodyMedium,
      fontSize: 11,
      color: colors.textPrimary,
    },
    topCols: {
      flexDirection: 'row',
      gap: spacing.lg,
      alignItems: 'flex-start',
    },
    topLeft: {
      flex: 1.4,
    },
    topRight: {
      width: 340,
    },
    bottomCols: {
      flexDirection: 'row',
      gap: spacing.xxxl,
      alignItems: 'flex-start',
    },
    bottomLeft: {
      flex: 1.5,
    },
    bottomRight: {
      flex: 1,
    },
  }), [colors, isDesktop]);

  const headBlock = (
    <View style={styles.headRow}>
      <Image
        source={profile.avatarUri ? { uri: profile.avatarUri } : profile.avatar}
        style={styles.avatar}
        resizeMode="cover"
      />
      <View style={styles.headTexts}>
        <Text style={styles.name}>{profile.name}</Text>
        <Text style={styles.title}>{profile.title}</Text>
        <Pressable
          onPress={() => navigation.navigate('EditProfile')}
          style={({ pressed }) => [styles.editPill, pressed && styles.pressed]}
        >
          <Text style={styles.editPillText}>Edit Profile</Text>
        </Pressable>
      </View>
      <Pressable
        hitSlop={10}
        onPress={() => navigation.navigate('Settings')}
        style={({ pressed }) => pressed && styles.pressed}
      >
        <Feather name="settings" size={20} color={colors.textSecondary} />
      </Pressable>
    </View>
  );

  const statsBlock = (
    <View style={styles.stats}>
      <View style={styles.stat}>
        <Text style={styles.statValue}>{profile.observations}</Text>
        <Text style={styles.statLabel}>Observations</Text>
      </View>
      <View style={styles.statDivider} />
      <View style={styles.stat}>
        <Text style={styles.statValue}>{profile.speciesCount}</Text>
        <Text style={styles.statLabel}>Species</Text>
      </View>
      <View style={styles.statDivider} />
      <View style={styles.stat}>
        <Text style={styles.statValue}>Level {profile.level}</Text>
        <Text style={styles.statLabel}>
          {profile.xp}/{profile.xpMax} XP
        </Text>
      </View>
    </View>
  );

  const badgesBlock = (
    <>
      <SectionTitle style={styles.section}>My Badges</SectionTitle>
      <View style={styles.badges}>
        {citizenBadges.map((b) => (
          <View key={b.id} style={styles.badgeItem}>
            <View style={styles.badgeCircle}>
              <MaterialCommunityIcons
                name={b.icon as never}
                size={24}
                color={colors.primary}
              />
            </View>
            <Text style={styles.badgeName}>{b.name}</Text>
          </View>
        ))}
      </View>
    </>
  );

  const recentBlock = (
    <>
      <View style={styles.sectionRow}>
        <SectionTitle>Recent Activity</SectionTitle>
        <Pressable onPress={() => navigation.navigate('ScanHistory')}>
          <Text style={[typography.link, { color: colors.primary }]}>View all →</Text>
        </Pressable>
      </View>
      {recent && recentImage != null ? (
        <ListRowCard
          image={recentImage as number}
          title={recentTitle}
          subtitle={recent.date}
          onPress={() =>
            navigation.navigate('Journal', {
              screen: 'JournalDetail',
              params: { entryId: recent.id },
            } as never)
          }
        />
      ) : (
        <EmptyState
          icon="clock"
          title="No activity yet"
          message="Your saved observations will show up here."
        />
      )}
    </>
  );

  const sideBlock = (
    <>
      <SectionTitle style={styles.section}>Community</SectionTitle>
      <ListRowCard
        title="Rose Person"
        subtitle="+2 notifications"
        onPress={() => navigation.navigate('CommunityFeed')}
      />

      <SectionTitle style={styles.section}>Saved</SectionTitle>
      <ListRowCard
        title="Saved Items"
        subtitle="Posts & scans you've saved"
        onPress={() => navigation.navigate('SavedItems')}
      />
    </>
  );

  if (isDesktop) {
    return (
      <AppScreen title="Profile" showBack={false}>
        <View style={styles.topCols}>
          <View style={styles.topLeft}>{headBlock}</View>
          <View style={styles.topRight}>{statsBlock}</View>
        </View>
        {badgesBlock}
        <View style={styles.bottomCols}>
          <View style={styles.bottomLeft}>{recentBlock}</View>
          <View style={styles.bottomRight}>{sideBlock}</View>
        </View>
      </AppScreen>
    );
  }

  return (
    <AppScreen title="Profile" showBack={false}>
      {headBlock}
      {statsBlock}
      {badgesBlock}
      {recentBlock}
      {sideBlock}
    </AppScreen>
  );
}
