import { NavigationContainer, DefaultTheme } from '@react-navigation/native';
import { useEffect } from 'react';
import { ActivityIndicator, StyleSheet, View } from 'react-native';

import { useLoadFonts } from '../theme/fonts';
import { colors } from '../theme/colors';
import { useAuthStore } from '../store/authStore';
import { useCitizenStore } from '../store/citizenStore';
import { AppStack } from './AppStack';
import { AuthStack } from './AuthStack';

const navTheme = {
  ...DefaultTheme,
  colors: {
    ...DefaultTheme.colors,
    background: colors.bg,
    primary: colors.primary,
    card: colors.surface,
    text: colors.textPrimary,
    border: colors.border,
  },
};

export function RootNavigator() {
  const status = useAuthStore((s) => s.status);
  const initialize = useAuthStore((s) => s.initialize);
  const permissionsAsked = useCitizenStore((s) => s.permissionsAsked);
  const { loaded: fontsLoaded, error: fontsError } = useLoadFonts();

  useEffect(() => {
    void initialize();
  }, [initialize]);

  const fontsReady = fontsLoaded || !!fontsError;

  if (!fontsReady || status === 'loading') {
    return (
      <View style={styles.splash}>
        <ActivityIndicator color={colors.primary} size="large" />
      </View>
    );
  }

  return (
    <NavigationContainer theme={navTheme}>
      {status === 'authenticated' ? (
        <AppStack initial={permissionsAsked ? 'CitizenShell' : 'Permissions'} />
      ) : (
        <AuthStack />
      )}
    </NavigationContainer>
  );
}

const styles = StyleSheet.create({
  splash: {
    flex: 1,
    backgroundColor: colors.bg,
    alignItems: 'center',
    justifyContent: 'center',
  },
});
