// HelpSupport
import { Feather } from '@expo/vector-icons';
import { useMemo } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import { helpCategories } from '../../api/mock/mockData';
import { AppScreen } from '../../components/app/AppScreen';
import { useIsDesktop } from '../../hooks/useIsDesktop';
import { ProfileStackScreenProps } from '../../navigation/types';
import { useTheme } from '../../theme/useTheme';
import { radius, shadows, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';

export default function HelpSupport({
  navigation,
}: ProfileStackScreenProps<'HelpSupport'>) {
  const colors = useTheme().colors;
  const isDesktop = useIsDesktop();
  const styles = useMemo(
    () =>
      StyleSheet.create({
        heading: {
          fontFamily: fontFamilies.heading,
          fontSize: 26,
          lineHeight: 34,
          color: colors.textPrimary,
          marginTop: spacing.sm,
        },
        sub: {
          fontFamily: fontFamilies.body,
          fontSize: 14,
          color: colors.textSecondary,
          marginTop: spacing.xs,
          marginBottom: spacing.lg,
        },
        list: {
          gap: spacing.md,
          ...(isDesktop && { flexDirection: 'row', flexWrap: 'wrap' }),
        },
        card: {
          flexDirection: 'row',
          alignItems: 'center',
          gap: spacing.md,
          backgroundColor: colors.surface,
          borderRadius: radius.lg,
          borderWidth: 1,
          borderColor: colors.border,
          padding: spacing.md,
          ...(isDesktop && { flexGrow: 1, flexBasis: '47%' }),
          ...shadows.card,
        },
        pressed: {
          opacity: 0.7,
        },
        iconBox: {
          width: 34,
          height: 34,
          borderRadius: radius.md,
          backgroundColor: colors.primaryLight,
          alignItems: 'center',
          justifyContent: 'center',
        },
        texts: {
          flex: 1,
        },
        title: {
          fontFamily: fontFamilies.bodySemi,
          fontSize: 14,
          color: colors.textPrimary,
        },
        subtitle: {
          marginTop: 2,
          fontFamily: fontFamilies.body,
          fontSize: 12,
          color: colors.textSecondary,
        },
      }),
    [colors, isDesktop],
  );

  return (
    <AppScreen title="Help & Support">
      <Text style={styles.heading}>What do you need help with?</Text>
      <Text style={styles.sub}>Choose a category below.</Text>

      <View style={styles.list}>
        {helpCategories.map((cat) => (
          <Pressable
            key={cat.key}
            onPress={() =>
              navigation.navigate('NewTicket', { categoryKey: cat.key })
            }
            style={({ pressed }) => [styles.card, pressed && styles.pressed]}
          >
            <View style={styles.iconBox}>
              <Feather name={cat.icon as never} size={16} color={colors.primary} />
            </View>
            <View style={styles.texts}>
              <Text style={styles.title}>{cat.title}</Text>
              <Text style={styles.subtitle}>{cat.subtitle}</Text>
            </View>
            <Feather name="chevron-right" size={17} color={colors.textMuted} />
          </Pressable>
        ))}
      </View>
    </AppScreen>
  );
}
