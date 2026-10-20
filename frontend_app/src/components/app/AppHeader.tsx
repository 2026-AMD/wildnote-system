import { Feather } from '@expo/vector-icons';
import { ReactNode, useMemo } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import { useTheme } from '../../theme/useTheme';
import { spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';

interface AppHeaderProps {
  title?: string;
  showBack?: boolean;
  onBack?: () => void;
  showBell?: boolean;
  onBell?: () => void;
  right?: ReactNode;
  /** Title đậm kiểu trang chủ Wildnote */
  serifLogo?: boolean;
}

export function AppHeader({
  title,
  showBack = true,
  onBack,
  showBell = true,
  onBell,
  right,
  serifLogo = false,
}: AppHeaderProps) {
  const colors = useTheme().colors;
  const styles = useMemo(
    () =>
      StyleSheet.create({
        row: {
          flexDirection: 'row',
          alignItems: 'center',
          height: 52,
          paddingHorizontal: spacing.sm,
        },
        side: {
          width: 76,
          flexDirection: 'row',
          alignItems: 'center',
        },
        sideRight: {
          justifyContent: 'flex-end',
        },
        iconBtn: {
          width: 40,
          height: 40,
          borderRadius: 20,
          alignItems: 'center',
          justifyContent: 'center',
        },
        pressed: {
          opacity: 0.5,
        },
        title: {
          flex: 1,
          textAlign: 'center',
          fontFamily: fontFamilies.headingSemi,
          fontSize: 19,
          color: colors.textPrimary,
        },
        titleLogo: {
          fontFamily: fontFamilies.heading,
          fontSize: 20,
        },
        titleSpacer: {
          flex: 1,
        },
      }),
    [colors],
  );

  return (
    <View style={styles.row}>
      <View style={styles.side}>
        {showBack ? (
          <Pressable
            onPress={onBack}
            hitSlop={12}
            style={({ pressed }) => [styles.iconBtn, pressed && styles.pressed]}
          >
            <Feather name="arrow-left" size={22} color={colors.textPrimary} />
          </Pressable>
        ) : null}
      </View>

      {title ? (
        <Text
          style={[styles.title, serifLogo && styles.titleLogo]}
          numberOfLines={1}
        >
          {title}
        </Text>
      ) : (
        <View style={styles.titleSpacer} />
      )}

      <View style={[styles.side, styles.sideRight]}>
        {right}
        {showBell ? (
          <Pressable
            onPress={onBell}
            hitSlop={12}
            style={({ pressed }) => [styles.iconBtn, pressed && styles.pressed]}
          >
            <Feather name="bell" size={20} color={colors.textPrimary} />
          </Pressable>
        ) : null}
      </View>
    </View>
  );
}
