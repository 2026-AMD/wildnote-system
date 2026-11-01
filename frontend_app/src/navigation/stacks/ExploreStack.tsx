import { createNativeStackNavigator } from '@react-navigation/native-stack';

import Explore from '../../features/explore/Explore';
import Filter from '../../features/explore/Filter';
import SpeciesDetail from '../../features/explore/SpeciesDetail';
import { ExploreStackParamList } from '../types';

const Stack = createNativeStackNavigator<ExploreStackParamList>();

export function ExploreStack() {
  return (
    <Stack.Navigator screenOptions={{ headerShown: false }}>
      <Stack.Screen name="ExploreMain" component={Explore} />
      <Stack.Screen name="SpeciesDetail" component={SpeciesDetail} />
      <Stack.Screen name="Filter" component={Filter} />
    </Stack.Navigator>
  );
}
