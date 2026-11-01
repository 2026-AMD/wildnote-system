import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { useState } from 'react';
import { StyleSheet, View } from 'react-native';

import {
  HeroSlideIndexContext,
  HeroSlideshow,
} from '../components/common/HeroSlideshow';
import ForgotPassword from '../features/authen/ForgotPassword';
import OTPVerification from '../features/authen/OTPVerification';
import ResetPassword from '../features/authen/ResetPassword';
import SignIn from '../features/authen/SignIn';
import SignUp from '../features/authen/SignUp';
import VerificationSuccess from '../features/authen/VerificationSuccess';
import Welcome from '../features/authen/Welcome';
import { DefaultThemeOverrideContext } from '../theme/useTheme';
import { AuthStackParamList } from './types';

const Stack = createNativeStackNavigator<AuthStackParamList>();

export function AuthStack() {
  const [slideIndex, setSlideIndex] = useState(0);

  return (
    <DefaultThemeOverrideContext.Provider value>
      <View style={styles.root}>
        {/* Nền chung phase auth */}
        <HeroSlideshow onIndexChange={setSlideIndex} />
        <HeroSlideIndexContext.Provider value={slideIndex}>
          <Stack.Navigator
            initialRouteName="Welcome"
            screenOptions={{
              headerShown: false,
              animation: 'slide_from_right',
              contentStyle: { backgroundColor: 'transparent' },
            }}
          >
            <Stack.Screen name="Welcome" component={Welcome} />
            <Stack.Screen name="SignIn" component={SignIn} />
            <Stack.Screen name="SignUp" component={SignUp} />
            <Stack.Screen name="ForgotPassword" component={ForgotPassword} />
            <Stack.Screen name="OTPVerification" component={OTPVerification} />
            <Stack.Screen name="VerificationSuccess" component={VerificationSuccess} />
            <Stack.Screen name="ResetPassword" component={ResetPassword} />
          </Stack.Navigator>
        </HeroSlideIndexContext.Provider>
      </View>
    </DefaultThemeOverrideContext.Provider>
  );
}

const styles = StyleSheet.create({
  root: {
    flex: 1,
    backgroundColor: '#021C01',
  },
});
