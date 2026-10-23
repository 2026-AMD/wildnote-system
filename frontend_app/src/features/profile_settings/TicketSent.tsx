// TicketSent
import { Feather, MaterialCommunityIcons } from '@expo/vector-icons';
import { useMemo } from 'react';
import { StyleSheet, Text, View } from 'react-native';

import { AppScreen } from '../../components/app/AppScreen';
import { Button } from '../../components/common/Button';
import { Logo } from '../../components/common/Logo';
import { ProfileStackScreenProps } from '../../navigation/types';
import { useTheme } from '../../theme/useTheme';
import { radius, shadows, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';

export default function TicketSent({
  navigation,
  route,
}: ProfileStackScreenProps<'TicketSent'>) {
  const { category, submittedAt } = route.params;

  const colors = useTheme().colors;
  const styles = useMemo(
    () =>
      StyleSheet.create({
        logoRow: {
          alignSelf: 'flex-start',
          marginTop: spacing.sm,
        },
        circle: {
          alignSelf: 'center',
          width: 120,
          height: 120,
          borderRadius: 60,
          backgroundColor: colors.primaryLight,
          alignItems: 'center',
          justifyContent: 'center',
          marginTop: spacing.xxxl,
        },
        heading: {
          fontFamily: fontFamilies.heading,
          fontSize: 26,
          lineHeight: 34,
          color: colors.textPrimary,
          textAlign: 'center',
          marginTop: spacing.xl,
        },
        message: {
          fontFamily: fontFamilies.body,
          fontSize: 14,
          lineHeight: 21,
          color: colors.textSecondary,
          textAlign: 'center',
          marginTop: spacing.md,
          marginBottom: spacing.xl,
        },
        summary: {
          backgroundColor: colors.surface,
          borderRadius: radius.lg,
          borderWidth: 1,
          borderColor: colors.border,
          padding: spacing.md,
          gap: spacing.md,
          ...shadows.card,
        },
        summaryRow: {
          flexDirection: 'row',
          alignItems: 'center',
          gap: spacing.md,
        },
        summaryTexts: {
          flex: 1,
        },
        summaryLabel: {
          fontFamily: fontFamilies.bodyMedium,
          fontSize: 13,
          color: colors.textPrimary,
        },
        summaryValue: {
          marginTop: 2,
          fontFamily: fontFamilies.body,
          fontSize: 12,
          color: colors.textSecondary,
        },
        back: {
          marginTop: spacing.xl,
        },
        centerWrap: {
          width: '100%',
          maxWidth: 640,
          alignSelf: 'center',
        },
      }),
    [colors],
  );

  return (
    <AppScreen fab={false}>
      <View style={styles.centerWrap}>
        <View style={styles.logoRow}>
          <Logo size={14} />
        </View>

        <View style={styles.circle}>
          <MaterialCommunityIcons name="sprout" size={52} color={colors.primary} />
        </View>

        <Text style={styles.heading}>Your ticket has been sent!</Text>
        <Text style={styles.message}>
          We've received your quest. Our support team will review it and get back
          to you as soon as possible.
        </Text>

        <View style={styles.summary}>
          <View style={styles.summaryRow}>
            <MaterialCommunityIcons
              name="sprout"
              size={18}
              color={colors.primary}
            />
            <View style={styles.summaryTexts}>
              <Text style={styles.summaryLabel}>Category</Text>
              <Text style={styles.summaryValue}>{category}</Text>
            </View>
          </View>
          <View style={styles.summaryRow}>
            <Feather name="clock" size={18} color={colors.textMuted} />
            <View style={styles.summaryTexts}>
              <Text style={styles.summaryLabel}>Submit at</Text>
              <Text style={styles.summaryValue}>{submittedAt}</Text>
            </View>
          </View>
        </View>

        <Button
          label="Back to Help Center"
          onPress={() => navigation.navigate('HelpSupport')}
          style={styles.back}
        />
      </View>
    </AppScreen>
  );
}
