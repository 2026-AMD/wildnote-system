// ChangeFocus
import { MaterialCommunityIcons } from '@expo/vector-icons';
import { useMemo } from 'react';
import { Image, Pressable, StyleSheet, Text, View } from 'react-native';

import { speciesImages } from '../../api/mock/mockData';
import { AppHeader } from '../../components/app/AppHeader';
import { Button } from '../../components/common/Button';
import { HomeStackScreenProps } from '../../navigation/types';
import { useCitizenStore } from '../../store/citizenStore';
import { useTheme } from '../../theme/useTheme';
import { radius, shadows, sizes, spacing } from '../../theme/layout';
import { fontFamilies, useTypography } from '../../theme/typography';

const OPTIONS = [
  {
    key: 'plants' as const,
    label: 'Plants',
    sub: 'Discover Nature',
    image: speciesImages.focusPlants,
    icon: 'sprout' as const,
  },
  {
    key: 'animals' as const,
    label: 'Animals',
    sub: 'Discover Wildlife',
    image: speciesImages.focusAnimals,
    icon: 'bird' as const,
  },
];

export default function ChangeFocus({
  navigation,
}: HomeStackScreenProps<'ChangeFocus'>) {
  const focus = useCitizenStore((s) => s.focus);
  const setFocus = useCitizenStore((s) => s.setFocus);

  const colors = useTheme().colors;
  const typography = useTypography();
  const styles = useMemo(() => StyleSheet.create({
  root: {
    flex: 1,
    backgroundColor: colors.bg,
  },
  headerWrap: {
    width: '100%',
    maxWidth: sizes.maxContentWidth,
    alignSelf: 'center',
    paddingHorizontal: spacing.xl,
  },
  body: {
    flex: 1,
    width: '100%',
    maxWidth: sizes.maxContentWidth,
    alignSelf: 'center',
    paddingHorizontal: spacing.xl,
  },
  center: {
    textAlign: 'center',
  },
  sub: {
    marginTop: spacing.sm,
    marginBottom: spacing.xxl,
  },
  cards: {
    flexDirection: 'row',
    gap: spacing.md,
  },
  card: {
    flex: 1,
    borderRadius: radius.xl,
    borderWidth: 2,
    borderColor: colors.border,
    backgroundColor: colors.surface,
    overflow: 'hidden',
  },
  cardSelected: {
    borderColor: colors.primary,
    backgroundColor: colors.accentSoft,
    ...shadows.card,
  },
  cardPressed: {
    opacity: 0.9,
  },
  cardImage: {
    width: '100%',
    height: 130,
    backgroundColor: colors.skeleton,
  },
  cardBody: {
    alignItems: 'center',
    paddingVertical: spacing.md,
    gap: 4,
  },
  cardBodySelected: {
    backgroundColor: colors.accentSoft,
  },
  cardLabel: {
    fontFamily: fontFamilies.headingSemi,
    fontSize: 16,
    color: colors.textPrimary,
  },
  cardSub: {
    fontFamily: fontFamilies.body,
    fontSize: 11,
    color: colors.textSecondary,
  },
  cancel: {
    marginTop: spacing.xxl,
  },
}), [colors]);

  return (
    <View style={styles.root}>
      <View style={styles.headerWrap}>
        <AppHeader showBell={false} />
      </View>

      <View style={styles.body}>
        <Text style={[typography.h1, styles.center, { color: colors.textPrimary }]}>
          Change your focus
        </Text>
        <Text style={[typography.subtitle, styles.center, styles.sub, { color: colors.textSecondary }]}>
          Discover the life around you.
        </Text>

        <View style={styles.cards}>
          {OPTIONS.map((opt) => {
            const selected = focus === opt.key;
            return (
              <Pressable
                key={opt.key}
                onPress={() => setFocus(opt.key)}
                style={({ pressed }) => [
                  styles.card,
                  selected && styles.cardSelected,
                  pressed && styles.cardPressed,
                ]}
              >
                <Image source={opt.image} style={styles.cardImage} resizeMode="cover" />
                <View style={[styles.cardBody, selected && styles.cardBodySelected]}>
                  <MaterialCommunityIcons
                    name={opt.icon}
                    size={22}
                    color={colors.primary}
                  />
                  <Text style={styles.cardLabel}>{opt.label}</Text>
                  <Text style={styles.cardSub}>{opt.sub}</Text>
                </View>
              </Pressable>
            );
          })}
        </View>

        <Button
          label="Cancel"
          variant="outline"
          onPress={() => navigation.goBack()}
          style={styles.cancel}
        />
      </View>
    </View>
  );
}
