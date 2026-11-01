// CitizenShell
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import { useEffect } from 'react';
import { StyleSheet } from 'react-native';

import { renderTabBar } from './TabBar';
import { SIDEBAR_WIDTH, renderDesktopSidebar } from './DesktopSidebar';
import { TabParamList } from './types';
import { ExploreStack } from './stacks/ExploreStack';
import { HomeStack } from './stacks/HomeStack';
import { JournalStack } from './stacks/JournalStack';
import { ProfileStack } from './stacks/ProfileStack';
import { ScanStack } from './stacks/ScanStack';
import { GuestPaywall } from '../components/app/GuestPaywall';
import { useAuthStore } from '../store/authStore';
import { useIsDesktop } from '../hooks/useIsDesktop';

const Tab = createBottomTabNavigator<TabParamList>();

export default function CitizenShell() {
  const resumeAfterAuth = useAuthStore((s) => s.resumeAfterAuth);
  const clearResumeAfterAuth = useAuthStore((s) => s.clearResumeAfterAuth);
  const isDesktop = useIsDesktop();

  const initialTab = resumeAfterAuth === 'scan' ? 'Scan' : undefined;

  useEffect(() => {
    if (resumeAfterAuth) clearResumeAfterAuth();
  }, [resumeAfterAuth, clearResumeAfterAuth]);

  return (
    <>
      <Tab.Navigator
        screenOptions={{
          headerShown: false,
          sceneStyle: isDesktop ? styles.desktopScene : undefined,
        }}
        tabBar={isDesktop ? renderDesktopSidebar : renderTabBar}
        initialRouteName={initialTab}
      >
        <Tab.Screen name="Home" component={HomeStack} />
        <Tab.Screen name="Explore" component={ExploreStack} />
        <Tab.Screen name="Scan" component={ScanStack} />
        <Tab.Screen name="Journal" component={JournalStack} />
        <Tab.Screen name="Profile" component={ProfileStack} />
      </Tab.Navigator>
      <GuestPaywall />
    </>
  );
}

const styles = StyleSheet.create({
  desktopScene: {
    paddingLeft: SIDEBAR_WIDTH,
  },
});
