// CitizenShell — 5 tab citizen với thanh TabBar kiểu Apple Music (pill nổi, có nhãn)
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';

import { renderTabBar } from './TabBar';
import { TabParamList } from './types';
import { ExploreStack } from './stacks/ExploreStack';
import { HomeStack } from './stacks/HomeStack';
import { JournalStack } from './stacks/JournalStack';
import { ProfileStack } from './stacks/ProfileStack';
import { ScanStack } from './stacks/ScanStack';

const Tab = createBottomTabNavigator<TabParamList>();

export default function CitizenShell() {
  return (
    <Tab.Navigator
      screenOptions={{ headerShown: false }}
      tabBar={renderTabBar}
    >
      <Tab.Screen name="Home" component={HomeStack} />
      <Tab.Screen name="Explore" component={ExploreStack} />
      <Tab.Screen name="Scan" component={ScanStack} />
      <Tab.Screen name="Journal" component={JournalStack} />
      <Tab.Screen name="Profile" component={ProfileStack} />
    </Tab.Navigator>
  );
}
