import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { Platform } from 'react-native';

import AILoading from '../../features/scanner_ai/AILoading';
import Camera from '../../features/scanner_ai/Camera';
import IdentificationResult from '../../features/scanner_ai/IdentificationResult';
import ObservationSaved from '../../features/scanner_ai/ObservationSaved';
import SaveObservation from '../../features/scanner_ai/SaveObservation';
import ScanHistory from '../../features/scanner_ai/ScanHistory';
import UploadPhoto from '../../features/scanner_ai/UploadPhoto';
import { ScanStackParamList } from '../types';

const Stack = createNativeStackNavigator<ScanStackParamList>();

export function ScanStack() {
  return (
    <Stack.Navigator
      screenOptions={{ headerShown: false }}
      initialRouteName={Platform.OS === 'web' ? 'UploadPhoto' : 'Camera'}
    >
      <Stack.Screen name="Camera" component={Camera} />
      <Stack.Screen name="UploadPhoto" component={UploadPhoto} />
      <Stack.Screen name="AILoading" component={AILoading} />
      <Stack.Screen name="IdentificationResult" component={IdentificationResult} />
      <Stack.Screen name="SaveObservation" component={SaveObservation} />
      <Stack.Screen name="ObservationSaved" component={ObservationSaved} />
      <Stack.Screen name="ScanHistory" component={ScanHistory} />
    </Stack.Navigator>
  );
}
