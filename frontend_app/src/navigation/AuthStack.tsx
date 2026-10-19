import { createNativeStackNavigator } from '@react-navigation/native-stack';

import ForgotPassword from '../features/authen/ForgotPassword';
import OTPVerification from '../features/authen/OTPVerification';
import ResetPassword from '../features/authen/ResetPassword';
import SignIn from '../features/authen/SignIn';
import SignUp from '../features/authen/SignUp';
import VerificationSuccess from '../features/authen/VerificationSuccess';
import Welcome from '../features/authen/Welcome';
import { AuthStackParamList } from './types';

const Stack = createNativeStackNavigator<AuthStackParamList>();

export function AuthStack() {
  return (
    <Stack.Navigator
      initialRouteName="Welcome"
      screenOptions={{
        headerShown: false,
        animation: 'slide_from_right',
        contentStyle: { backgroundColor: '#F7FAF1' },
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
  );
}
