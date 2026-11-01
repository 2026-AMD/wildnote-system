// Home
import { Feather, MaterialCommunityIcons } from '@expo/vector-icons';
import { useMemo, useState } from 'react';
import { Image, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';

import { getSpeciesById, highlights, speciesImages, funFacts } from '../../api/mock/mockData';
import { AppScreen } from '../../components/app/AppScreen';
import { SearchBar } from '../../components/app/SearchBar';
import { SectionTitle } from '../../components/app/SectionTitle';
import { useIsDesktop } from '../../hooks/useIsDesktop';
import { HomeStackScreenProps } from '../../navigation/types';
import { useAuthStore } from '../../store/authStore';
import { useCitizenStore } from '../../store/citizenStore';
import { useTheme } from '../../theme/useTheme';
import { radius, shadows, spacing } from '../../theme/layout';
import { fontFamilies, useTypography } from '../../theme/typography';

const TILES = [
  {
    icon: 'map' as const,
    title: 'Map',
    sub: 'Explore nearby',
    go: 'Map' as const,
  },
  {
    icon: 'users' as const,
    title: 'Community',
    sub: 'Connect with others',
    go: 'CommunityFeed' as const,
  },
  {
    icon: 'calendar' as const,
    title: 'Events',
    sub: 'Join & participate',
    go: 'Event' as const,
  },
  {
    icon: 'award' as const,
    title: 'Challenges',
    sub: 'Earn rewards',
    go: 'Challenges' as const,
  },
];

const CATEGORIES = [
  { key: 'trees' as const, label: 'Trees', icon: 'tree' as const },
  { key: 'flowers' as const, label: 'Flowers', icon: 'flower' as const },
  { key: 'herbs' as const, label: 'Herbs', icon: 'sprout' as const },
  { key: 'animals' as const, label: 'Animals', icon: 'dog' as const },
];

export default function Home({ navigation }: HomeStackScreenProps<'HomeMain'>) {
  const profile = useCitizenStore((s) => s.profile);
  const authUser = useAuthStore((s) => s.user);
  const setScanPlantType = useCitizenStore((s) => s.setScanPlantType);
  const isGuest = useAuthStore((s) => s.guest);
  const startAuthFlow = useAuthStore((s) => s.startAuthFlow);
  const isDesktop = useIsDesktop();
  const [factIdx] = useState(() => Math.floor(Math.random() * funFacts.length));

  const colors = useTheme().colors;
  const typography = useTypography();
  const styles = useMemo(() => StyleSheet.create({
    greetRow: {
      flexDirection: 'row',
      alignItems: 'center',
      gap: spacing.md,
      marginTop: spacing.sm,
    },
    logoCircle: {
      width: 46,
      height: 46,
      borderRadius: 23,
      backgroundColor: colors.primaryLight,
      alignItems: 'center',
      justifyContent: 'center',
      overflow: 'hidden',
    },
    logoAvatar: {
      width: 46,
      height: 46,
      borderRadius: 23,
      backgroundColor: colors.skeleton,
    },
    greetTexts: {
      flex: 1,
    },
    greetName: {
      fontFamily: fontFamilies.heading,
      fontSize: 24,
      color: colors.textPrimary,
    },
    focusBtn: {
      width: 38,
      height: 38,
      borderRadius: 19,
      alignItems: 'center',
      justifyContent: 'center',
      backgroundColor: colors.accentSoft,
    },
    pressed: {
      opacity: 0.7,
    },
    tagline: {
      marginTop: spacing.sm,
      marginBottom: spacing.md,
    },
    guestBanner: {
      flexDirection: 'row',
      alignItems: 'center',
      gap: spacing.sm,
      marginTop: spacing.sm,
      marginBottom: spacing.sm,
      backgroundColor: colors.accentSoft,
      borderRadius: radius.lg,
      padding: spacing.md,
    },
    guestText: {
      flex: 1,
      fontFamily: fontFamilies.body,
      fontSize: 12,
      lineHeight: 17,
      color: colors.textPrimary,
    },
    guestBtn: {
      backgroundColor: colors.primary,
      borderRadius: radius.pill,
      paddingVertical: 8,
      paddingHorizontal: 14,
    },
    guestBtnText: {
      fontFamily: fontFamilies.bodyBold,
      fontSize: 12,
      color: colors.onPrimary,
    },
    factCard: {
      flexDirection: 'row',
      alignItems: 'flex-start',
      gap: spacing.sm,
      marginTop: spacing.lg,
      backgroundColor: colors.surface,
      borderRadius: radius.lg,
      borderWidth: 1,
      borderColor: colors.border,
      padding: spacing.md,
      ...shadows.card,
    },
    factIcon: {
      width: 34,
      height: 34,
      borderRadius: 17,
      backgroundColor: colors.accentSoft,
      alignItems: 'center',
      justifyContent: 'center',
    },
    factTexts: {
      flex: 1,
    },
    factLabel: {
      fontFamily: fontFamilies.bodySemi,
      fontSize: 12,
      color: colors.primary,
    },
    factText: {
      marginTop: 2,
      fontFamily: fontFamilies.body,
      fontSize: 12,
      lineHeight: 18,
      color: colors.textSecondary,
    },
    heroWrap: {
      marginTop: spacing.lg,
      borderRadius: radius.xl,
      overflow: 'hidden',
      ...shadows.card,
    },
    hero: {
      width: '100%',
      aspectRatio: 380 / 138,
      backgroundColor: colors.skeleton,
    },
    tiles: {
      flexDirection: 'row',
      flexWrap: 'wrap',
      gap: spacing.md,
      marginTop: spacing.lg,
    },
    tile: {
      flexDirection: 'row',
      alignItems: 'center',
      width: isDesktop ? '23.5%' : '47.5%',
      backgroundColor: colors.surface,
      borderRadius: radius.lg,
      borderWidth: 1,
      borderColor: colors.border,
      padding: spacing.md,
      gap: spacing.sm,
      ...shadows.card,
    },
    tileIcon: {
      width: 36,
      height: 36,
      borderRadius: 18,
      backgroundColor: colors.accentSoft,
      alignItems: 'center',
      justifyContent: 'center',
    },
    tileTexts: {
      flex: 1,
    },
    tileTitle: {
      fontFamily: fontFamilies.bodySemi,
      fontSize: 14,
      color: colors.textPrimary,
    },
    tileSub: {
      fontFamily: fontFamilies.body,
      fontSize: 10,
      color: colors.textMuted,
    },
    section: {
      marginTop: spacing.xl,
      marginBottom: spacing.md,
    },
    categories: {
      flexDirection: 'row',
      gap: spacing.md,
      flexWrap: 'wrap',
    },
    category: {
      ...(isDesktop ? { width: '47.5%' } : { flex: 1 }),
      height: 80,
      borderRadius: radius.lg,
      backgroundColor: colors.accentSoft,
      alignItems: 'center',
      justifyContent: 'center',
      gap: 6,
    },
    categoryLabel: {
      fontFamily: fontFamilies.bodyMedium,
      fontSize: 12,
      color: colors.textPrimary,
    },
    highlightsRow: {
      gap: spacing.md,
      paddingVertical: spacing.xs,
      paddingRight: spacing.xl,
    },
    highlight: {
      width: 140,
    },
    highlightImage: {
      width: 140,
      height: 80,
      borderRadius: radius.md,
      backgroundColor: colors.skeleton,
    },
    highlightName: {
      marginTop: spacing.sm,
      fontFamily: fontFamilies.headingSemi,
      fontSize: 14,
      color: colors.primary,
    },
    highlightTag: {
      marginTop: 2,
      fontFamily: fontFamilies.body,
      fontSize: 11,
      color: colors.textMuted,
    },
    mainRow: {
      flexDirection: 'row',
      gap: spacing.xl,
      alignItems: 'flex-start',
    },
    colLeft: {
      flex: 1.6,
    },
    colRight: {
      flex: 1,
    },
    highlightsWrap: {
      flexDirection: 'row',
      flexWrap: 'wrap',
      gap: spacing.md,
      rowGap: spacing.lg,
      paddingVertical: spacing.xs,
    },
  }), [colors, isDesktop]);

  const factBlock = (
    <View style={styles.factCard}>
      <View style={styles.factIcon}>
        <Feather name="sun" size={17} color={colors.primary} />
      </View>
      <View style={styles.factTexts}>
        <Text style={styles.factLabel}>Did you know?</Text>
        <Text style={styles.factText}>{funFacts[factIdx]}</Text>
      </View>
    </View>
  );

  const categoriesBlock = (
    <>
      <SectionTitle style={styles.section}>Explore by Category</SectionTitle>
      <View style={styles.categories}>
        {CATEGORIES.map((cat) => (
          <Pressable
            key={cat.key}
            onPress={() => {
              setScanPlantType(cat.key as never);
              navigation.navigate('Explore', {} as never);
            }}
            style={({ pressed }) => [styles.category, pressed && styles.pressed]}
          >
            <MaterialCommunityIcons name={cat.icon} size={22} color={colors.primary} />
            <Text style={styles.categoryLabel}>{cat.label}</Text>
          </Pressable>
        ))}
      </View>
    </>
  );

  const highlightItems = highlights.map((h) => {
    const sp = getSpeciesById(h.speciesId);
    return (
      <Pressable
        key={h.speciesId}
        onPress={() =>
          navigation.navigate({
            name: 'Explore',
            params: {
              screen: 'SpeciesDetail',
              params: { speciesId: h.speciesId },
            },
          } as never)
        }
        style={({ pressed }) => [styles.highlight, pressed && styles.pressed]}
      >
        <Image source={sp.image} style={styles.highlightImage} resizeMode="cover" />
        <Text style={styles.highlightName}>{sp.common}</Text>
        <Text style={styles.highlightTag}>{h.tagline}</Text>
      </Pressable>
    );
  });

  const highlightsBlock = (
    <>
      <SectionTitle style={styles.section}>Today's Highlights</SectionTitle>
      {isDesktop ? (
        <View style={styles.highlightsWrap}>{highlightItems}</View>
      ) : (
        <ScrollView
          horizontal
          showsHorizontalScrollIndicator={false}
          contentContainerStyle={styles.highlightsRow}
        >
          {highlightItems}
        </ScrollView>
      )}
    </>
  );

  return (
    <AppScreen showBack={false} showBell={false}>
      <View style={styles.greetRow}>
        <View style={styles.logoCircle}>
          <Image
            source={profile.avatarUri ? { uri: profile.avatarUri } : profile.avatar}
            style={styles.logoAvatar}
            resizeMode="cover"
          />
        </View>
        <View style={styles.greetTexts}>
          <Text style={[typography.caption, { color: colors.textSecondary }]}>Good morning,</Text>
          <Text style={styles.greetName}>
            {isGuest ? 'Guest explorer' : (authUser?.displayName?.trim() || profile.name)}
          </Text>
        </View>
        <Pressable
          hitSlop={10}
          onPress={() => navigation.navigate('Notifications')}
          style={({ pressed }) => pressed && styles.pressed}
        >
          <Feather name="bell" size={22} color={colors.textPrimary} />
        </Pressable>
        <Pressable
          hitSlop={10}
          onPress={() => navigation.navigate('ChangeFocus')}
          style={({ pressed }) => [styles.focusBtn, pressed && styles.pressed]}
        >
          <MaterialCommunityIcons
            name="flower-tulip"
            size={18}
            color={colors.primary}
          />
        </Pressable>
      </View>

      <Text style={[typography.caption, styles.tagline, { color: colors.textSecondary }]}>
        Small steps. A greener tomorrow.
      </Text>

      {isGuest ? (
        <View style={styles.guestBanner}>
          <Text style={styles.guestText}>
            You're browsing as a guest. Sign in to scan species, earn XP and save your
            collection — it syncs across web and mobile.
          </Text>
          <Pressable
            style={({ pressed }) => [styles.guestBtn, pressed && styles.pressed]}
            onPress={() => startAuthFlow()}
          >
            <Text style={styles.guestBtnText}>Sign in</Text>
          </Pressable>
        </View>
      ) : null}

      <SearchBar onPress={() => navigation.navigate('Explore', {} as never)} />

      <Pressable
        onPress={() => navigation.navigate('Map')}
        style={({ pressed }) => [styles.heroWrap, pressed && styles.pressed]}
      >
        <Image source={speciesImages.homeHero} style={styles.hero} resizeMode="cover" />
      </Pressable>

      <View style={styles.tiles}>
        {TILES.map((tile) => (
          <Pressable
            key={tile.title}
            onPress={() => navigation.navigate({ name: tile.go, params: undefined } as never)}
            style={({ pressed }) => [styles.tile, pressed && styles.pressed]}
          >
            <View style={styles.tileIcon}>
              <Feather name={tile.icon} size={18} color={colors.primary} />
            </View>
            <View style={styles.tileTexts}>
              <Text style={styles.tileTitle}>{tile.title}</Text>
              <Text style={styles.tileSub}>{tile.sub}</Text>
            </View>
          </Pressable>
        ))}
      </View>

      {isDesktop ? (
        <View style={styles.mainRow}>
          <View style={styles.colLeft}>
            {factBlock}
            {categoriesBlock}
          </View>
          <View style={styles.colRight}>{highlightsBlock}</View>
        </View>
      ) : (
        <>
          {factBlock}
          {categoriesBlock}
          {highlightsBlock}
        </>
      )}
    </AppScreen>
  );
}
