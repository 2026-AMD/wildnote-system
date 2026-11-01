// AppStack
import { createNativeStackNavigator } from '@react-navigation/native-stack';

import CitizenShell from './BottomTabNavigator';
import { RootStackParamList } from './types';
import Permissions from '../features/onboarding/Permissions';

const Stack = createNativeStackNavigator<RootStackParamList>();

export function AppStack({
  initial,
}: {
  initial: 'Permissions' | 'CitizenShell';
}) {
  return (
    <Stack.Navigator
      screenOptions={{ headerShown: false }}
      initialRouteName={initial}
    >
      <Stack.Screen name="Permissions" component={Permissions} />
      <Stack.Screen name="CitizenShell" component={CitizenShell} />
    </Stack.Navigator>
  );
}
