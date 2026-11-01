import { useMemo } from 'react';
import { TextStyle } from 'react-native';

import { useTheme } from './useTheme';

export const fontFamilies = {
  heading: 'PlayfairDisplay_700Bold',
  headingSemi: 'PlayfairDisplay_600SemiBold',
  body: 'Inter_400Regular',
  bodyMedium: 'Inter_500Medium',
  bodySemi: 'Inter_600SemiBold',
  bodyBold: 'Inter_700Bold',
} as const;

const base = {
  h1: {
    fontFamily: fontFamilies.heading,
    fontSize: 30,
    lineHeight: 38,
  },
  h2: {
    fontFamily: fontFamilies.heading,
    fontSize: 24,
    lineHeight: 32,
  },
  h3: {
    fontFamily: fontFamilies.headingSemi,
    fontSize: 20,
    lineHeight: 28,
  },
  subtitle: {
    fontFamily: fontFamilies.body,
    fontSize: 15,
    lineHeight: 22,
  },
  label: {
    fontFamily: fontFamilies.bodyMedium,
    fontSize: 13,
    lineHeight: 18,
  },
  input: {
    fontFamily: fontFamilies.body,
    fontSize: 15,
    lineHeight: 20,
  },
  button: {
    fontFamily: fontFamilies.bodySemi,
    fontSize: 16,
    lineHeight: 20,
  },
  caption: {
    fontFamily: fontFamilies.body,
    fontSize: 12,
    lineHeight: 16,
  },
  link: {
    fontFamily: fontFamilies.bodyMedium,
    fontSize: 14,
    lineHeight: 20,
  },
} satisfies Record<string, TextStyle>;

type Typography = { [K in keyof typeof base]: TextStyle };

export function useTypography(): Typography {
  const colors = useTheme().colors;
  return useMemo(
    () => ({
      h1: { ...base.h1, color: colors.textOnDark },
      h2: { ...base.h2, color: colors.textPrimary },
      h3: { ...base.h3, color: colors.textPrimary },
      subtitle: { ...base.subtitle, color: colors.textSecondary },
      label: { ...base.label, color: colors.textPrimary },
      input: { ...base.input, color: colors.textPrimary },
      button: { ...base.button },
      caption: { ...base.caption, color: colors.textSecondary },
      link: { ...base.link, color: colors.primary },
    }),
    [colors],
  );
}
