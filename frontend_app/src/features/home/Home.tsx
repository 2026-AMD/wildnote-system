// Home — màn hình chính citizen, khớp thiết kế (greeting, search, hero, tiles, categories, highlights)
import { Feather, MaterialCommunityIcons } from '@expo/vector-icons';
import { useMemo } from 'react';
import { Image, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';

import { getSpeciesById, highlights, speciesImages } from '../../api/mock/mockData';
import { AppScreen } from '../../components/app/AppScreen';
import { SearchBar } from '../../components/app/SearchBar';
import { SectionTitle } from '../../components/app/SectionTitle';
import { HomeStackScreenProps } from '../../navigation/types';
import { useCitizenStore } from '../../store/citizenStore';
import { useTheme } from '../../theme/useTheme';
import { radius, shadows, spacing } from '../../theme/layout';
import { fontFamilies, typography } from '../../theme/typography';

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
  { key: 'animal' as const, label: 'Animals', icon: 'dog' as const },
];

export default function Home({ navigation }: HomeStackScreenProps<'HomeMain'>) {
  const profile = useCitizenStore((s) => s.profile);
  const setScanPlantType = useCitizenStore((s) => s.setScanPlantType);

  const colors = useTheme().colors;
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
      width: '47.5%',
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
    },
    category: {
      flex: 1,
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
  }), [colors]);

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
          <Text style={typography.caption}>Good morning,</Text>
          <Text style={styles.greetName}>{profile.name}</Text>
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

      <Text style={[typography.caption, styles.tagline]}>
        Small steps. A greener tomorrow.
      </Text>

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

      <SectionTitle style={styles.section}>Today's Highlights</SectionTitle>
      <ScrollView
        horizontal
        showsHorizontalScrollIndicator={false}
        contentContainerStyle={styles.highlightsRow}
      >
        {highlights.map((h) => {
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
        })}
      </ScrollView>
    </AppScreen>
  );
}
