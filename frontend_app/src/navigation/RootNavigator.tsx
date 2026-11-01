import { NavigationContainer, DefaultTheme, Theme } from '@react-navigation/native';
import { useEffect } from 'react';
import { ActivityIndicator, Platform, StyleSheet, View } from 'react-native';

import { useLoadFonts } from '../theme/fonts';
import { lightColors } from '../theme/palettes';
import { useTheme } from '../theme/useTheme';
import { useAuthStore } from '../store/authStore';
import { useCitizenStore } from '../store/citizenStore';
import { useSavedItemsStore } from '../store/savedItemsStore';
import { useThemeStore } from '../store/themeStore';
import { AppStack } from './AppStack';
import { AuthStack } from './AuthStack';

function buildNavTheme(bg: string, primary: string, surface: string, text: string, border: string): Theme {
  return {
    ...DefaultTheme,
    colors: {
      ...DefaultTheme.colors,
      background: bg,
      primary,
      card: surface,
      text,
      border,
    },
  };
}

export function RootNavigator() {
  const status = useAuthStore((s) => s.status);
  const guest = useAuthStore((s) => s.guest);
  const initialize = useAuthStore((s) => s.initialize);
  const permissionsAsked = useCitizenStore((s) => s.permissionsAsked);
  const hydrateTheme = useThemeStore((s) => s.hydrate);
  const hydrateProfile = useCitizenStore((s) => s.hydrateProfile);
  const hydrateJournal = useCitizenStore((s) => s.hydrateJournal);
  const hydrateObservations = useCitizenStore((s) => s.hydrateObservations);
  const hydrateFocus = useCitizenStore((s) => s.hydrateFocus);
  const hydrateSavedItems = useSavedItemsStore((s) => s.hydrate);
  const { colors } = useTheme();
  const { loaded: fontsLoaded, error: fontsError } = useLoadFonts();

  useEffect(() => {
    void initialize();
    void hydrateTheme();
    void hydrateProfile();
    void hydrateJournal();
    void hydrateObservations();
    void hydrateFocus();
    void hydrateSavedItems();
  }, [initialize, hydrateTheme, hydrateProfile, hydrateJournal, hydrateObservations, hydrateFocus, hydrateSavedItems]);

  const fontsReady = fontsLoaded || !!fontsError;

  if (!fontsReady || status === 'loading') {
    return (
      <View style={[styles.splash, { backgroundColor: colors.bg }]}>
        <ActivityIndicator color={colors.primary} size="large" />
      </View>
    );
  }


  const inAuthPhase = status !== 'authenticated' && !guest;
  // Phase auth luôn dùng palette mặc định (plant Light) tránh xung đột màu
  const navColors = inAuthPhase ? lightColors : colors;
  // Web auth phase
  const navTheme = buildNavTheme(
    inAuthPhase && Platform.OS === 'web' ? 'transparent' : navColors.bg,
    navColors.primary,
    navColors.surface,
    navColors.textPrimary,
    navColors.border,
  );

  return (
    <NavigationContainer theme={navTheme}>
      {status === 'authenticated' || guest ? (
        <AppStack initial={guest ? 'CitizenShell' : permissionsAsked ? 'CitizenShell' : 'Permissions'} />
      ) : (
        <AuthStack />
      )}
    </NavigationContainer>
  );
}

const styles = StyleSheet.create({
  splash: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
  },
});
