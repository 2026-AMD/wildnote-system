import { createNativeStackNavigator } from '@react-navigation/native-stack';

import ChangeFocus from '../../features/onboarding/ChangeFocus';
import Home from '../../features/home/Home';
import Map from '../../features/map/MapScreen';
import CommunityFeed from '../../features/community/CommunityFeed';
import CreatePost from '../../features/community/CreatePost';
import EditPost from '../../features/community/EditPost';
import Event from '../../features/community/Event';
import Challenges from '../../features/community/Challenges';
import Notifications from '../../features/profile_settings/Notifications';
import SubmitSpecies from '../../features/profile_settings/SubmitSpecies';
import Chatbot from '../../features/chatbot/Chatbot';
import ScanHistory from '../../features/scanner_ai/ScanHistory';
import { HomeStackParamList } from '../types';

const Stack = createNativeStackNavigator<HomeStackParamList>();

export function HomeStack() {
  return (
    <Stack.Navigator screenOptions={{ headerShown: false }}>
      <Stack.Screen name="HomeMain" component={Home} />
      <Stack.Screen name="ChangeFocus" component={ChangeFocus} />
      <Stack.Screen name="Map" component={Map} />
      <Stack.Screen name="Challenges" component={Challenges} />
      <Stack.Screen name="Event" component={Event} />
      <Stack.Screen name="CommunityFeed" component={CommunityFeed} />
      <Stack.Screen name="CreatePost" component={CreatePost} />
      <Stack.Screen name="EditPost" component={EditPost} />
      <Stack.Screen name="Notifications" component={Notifications} />
      <Stack.Screen name="Chatbot" component={Chatbot} />
      <Stack.Screen name="ScanHistory" component={ScanHistory} />
      <Stack.Screen name="SubmitSpecies" component={SubmitSpecies} />
    </Stack.Navigator>
  );
}
