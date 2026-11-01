// useTheme
import { createContext, useContext } from 'react';
import { useColorScheme } from 'react-native';

import { useCitizenStore } from '../store/citizenStore';
import { useThemeStore } from '../store/themeStore';
import {
  ThemeColors,
  animalDarkColors,
  animalLightColors,
  darkColors,
  lightColors,
  resolveMode,
} from './palettes';

export type ThemeFamily = 'plant' | 'animal';

// Phase auth (Welcome + SignIn/SignUp/...) luôn dùng palette mặc định plant Light
export const DefaultThemeOverrideContext = createContext(false);

export function useTheme(): {
  colors: ThemeColors;
  mode: 'light' | 'dark';
  family: ThemeFamily;
} {
  const forceDefault = useContext(DefaultThemeOverrideContext);
  const mode = useThemeStore((s) => s.mode);
  const focus = useCitizenStore((s) => s.focus);
  const scheme = useColorScheme();
  const resolved = forceDefault ? 'light' : resolveMode(mode, scheme);
  const animal = !forceDefault && focus === 'animals';
  return {
    colors: animal
      ? resolved === 'dark'
        ? animalDarkColors
        : animalLightColors
      : resolved === 'dark'
        ? darkColors
        : lightColors,
    mode: resolved,
    family: animal ? 'animal' : 'plant',
  };
}
