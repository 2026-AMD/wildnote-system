import { useMemo } from 'react';
import { Image, Pressable, StyleSheet, Text, View } from 'react-native';

import { useTheme } from '../../theme/useTheme';
import { radius, shadows, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';
import { Species } from '../../types/app';

interface SpeciesCardProps {
  species: Species;
  onPress?: () => void;
}

/** Card loài trong lưới Explore: ảnh trên + tên serif + tên khoa học */
export function SpeciesCard({ species, onPress }: SpeciesCardProps) {
  const colors = useTheme().colors;
  const styles = useMemo(
    () =>
      StyleSheet.create({
        card: {
          flex: 1,
          backgroundColor: colors.surface,
          borderRadius: radius.lg,
          borderWidth: 1,
          borderColor: colors.border,
          overflow: 'hidden',
          ...shadows.card,
        },
        pressed: {
          opacity: 0.85,
        },
        image: {
          width: '100%',
          height: 118,
          backgroundColor: colors.skeleton,
        },
        body: {
          paddingHorizontal: spacing.md,
          paddingVertical: spacing.sm + 2,
        },
        name: {
          fontFamily: fontFamilies.headingSemi,
          fontSize: 15,
          color: colors.textPrimary,
        },
        scientific: {
          marginTop: 2,
          fontFamily: fontFamilies.body,
          fontSize: 11,
          color: colors.textMuted,
        },
      }),
    [colors],
  );

  return (
    <Pressable
      onPress={onPress}
      style={({ pressed }) => [styles.card, pressed && styles.pressed]}
    >
      <Image source={species.image} style={styles.image} resizeMode="cover" />
      <View style={styles.body}>
        <Text style={styles.name} numberOfLines={1}>
          {species.common}
        </Text>
        <Text style={styles.scientific} numberOfLines={1}>
          {species.scientific}
        </Text>
      </View>
    </Pressable>
  );
}
