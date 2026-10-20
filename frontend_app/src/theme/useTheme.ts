// useTheme — hook trả colors theo theme hiện tại (light/dark/system)
import { useColorScheme } from 'react-native';

import { useThemeStore } from '../store/themeStore';
import {
  ThemeColors,
  darkColors,
  lightColors,
  resolveMode,
} from './palettes';

export function useTheme(): { colors: ThemeColors; mode: 'light' | 'dark' } {
  const mode = useThemeStore((s) => s.mode);
  const scheme = useColorScheme();
  const resolved = resolveMode(mode, scheme);
  return {
    colors: resolved === 'dark' ? darkColors : lightColors,
    mode: resolved,
  };
}
