import { useMemo } from 'react';
import { Pressable, ScrollView, StyleSheet, Text } from 'react-native';

import { useTheme } from '../../theme/useTheme';
import { radius, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';

export interface PillTabItem {
  key: string;
  label: string;
}

interface PillTabsProps {
  items: PillTabItem[];
  value: string;
  onChange: (key: string) => void;
}

/** Tab dạng viên thuốc: active = dược primary, inactive = nền nhạt (đúng thiết kế) */
export function PillTabs({ items, value, onChange }: PillTabsProps) {
  const { colors, mode } = useTheme();
  const styles = useMemo(
    () =>
      StyleSheet.create({
        row: {
          gap: spacing.sm,
          paddingVertical: spacing.xs,
        },
        pill: {
          paddingHorizontal: spacing.lg,
          height: 36,
          borderRadius: radius.pill,
          alignItems: 'center',
          justifyContent: 'center',
        },
        pillActive: {
          backgroundColor: colors.primary,
        },
        pillIdle: {
          backgroundColor: mode === 'dark' ? colors.accentSoft : '#EDF2E6',
        },
        pressed: {
          opacity: 0.7,
        },
        label: {
          fontFamily: fontFamilies.bodyMedium,
          fontSize: 13,
        },
        labelActive: {
          color: mode === 'dark' ? colors.onPrimary : '#FFFFFF',
        },
        labelIdle: {
          color: colors.textSecondary,
        },
      }),
    [colors, mode],
  );

  return (
    <ScrollView
      horizontal
      showsHorizontalScrollIndicator={false}
      contentContainerStyle={styles.row}
    >
      {items.map((item) => {
        const active = item.key === value;
        return (
          <Pressable
            key={item.key}
            onPress={() => onChange(item.key)}
            style={({ pressed }) => [
              styles.pill,
              active ? styles.pillActive : styles.pillIdle,
              pressed && !active && styles.pressed,
            ]}
          >
            <Text
              style={[styles.label, active ? styles.labelActive : styles.labelIdle]}
            >
              {item.label}
            </Text>
          </Pressable>
        );
      })}
    </ScrollView>
  );
}
