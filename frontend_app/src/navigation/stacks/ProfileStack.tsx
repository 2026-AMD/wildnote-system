import { createNativeStackNavigator } from '@react-navigation/native-stack';

import CommunityFeed from '../../features/community/CommunityFeed';
import CreatePost from '../../features/community/CreatePost';
import EditPost from '../../features/community/EditPost';
import Event from '../../features/community/Event';
import Challenges from '../../features/community/Challenges';
import Leaderboard from '../../features/community/Leaderboard';
import Map from '../../features/map/MapScreen';
import DeleteAccount from '../../features/profile_settings/DeleteAccount';
import EditProfile from '../../features/profile_settings/EditProfile';
import HelpSupport from '../../features/profile_settings/HelpSupport';
import MySubmissions from '../../features/profile_settings/MySubmissions';
import NewTicket from '../../features/profile_settings/NewTicket';
import Notifications from '../../features/profile_settings/Notifications';
import Profile from '../../features/profile_settings/Profile';
import SavedItems from '../../features/profile_settings/SavedItems';
import Settings from '../../features/profile_settings/Settings';
import TicketSent from '../../features/profile_settings/TicketSent';
import SubmitSpecies from '../../features/profile_settings/SubmitSpecies';
import ScanHistory from '../../features/scanner_ai/ScanHistory';
import { ProfileStackParamList } from '../types';

const Stack = createNativeStackNavigator<ProfileStackParamList>();

export function ProfileStack() {
  return (
    <Stack.Navigator screenOptions={{ headerShown: false }}>
      <Stack.Screen name="ProfileMain" component={Profile} />
      <Stack.Screen name="Settings" component={Settings} />
      <Stack.Screen name="SavedItems" component={SavedItems} />
      <Stack.Screen name="HelpSupport" component={HelpSupport} />
      <Stack.Screen name="NewTicket" component={NewTicket} />
      <Stack.Screen name="TicketSent" component={TicketSent} />
      <Stack.Screen name="EditProfile" component={EditProfile} />
      <Stack.Screen name="DeleteAccount" component={DeleteAccount} />
      <Stack.Screen name="SubmitSpecies" component={SubmitSpecies} />
      <Stack.Screen name="MySubmissions" component={MySubmissions} />
      <Stack.Screen name="Leaderboard" component={Leaderboard} />
      <Stack.Screen name="Notifications" component={Notifications} />
      <Stack.Screen name="ScanHistory" component={ScanHistory} />
      <Stack.Screen name="CommunityFeed" component={CommunityFeed} />
      <Stack.Screen name="CreatePost" component={CreatePost} />
      <Stack.Screen name="EditPost" component={EditPost} />
      <Stack.Screen name="Event" component={Event} />
      <Stack.Screen name="Challenges" component={Challenges} />
      <Stack.Screen name="Map" component={Map} />
    </Stack.Navigator>
  );
}
