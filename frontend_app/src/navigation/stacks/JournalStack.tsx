import { createNativeStackNavigator } from '@react-navigation/native-stack';

import FieldJournal from '../../features/journal_map/FieldJournal';
import JournalDetail from '../../features/journal_map/JournalDetail';
import Map from '../../features/journal_map/Map';
import { JournalStackParamList } from '../types';

const Stack = createNativeStackNavigator<JournalStackParamList>();

export function JournalStack() {
  return (
    <Stack.Navigator screenOptions={{ headerShown: false }}>
      <Stack.Screen name="JournalMain" component={FieldJournal} />
      <Stack.Screen name="JournalDetail" component={JournalDetail} />
      <Stack.Screen name="Map" component={Map} />
    </Stack.Navigator>
  );
}
