import { registerRootComponent } from 'expo';
import * as WebBrowser from 'expo-web-browser';
import { Platform } from 'react-native';

// Complete the popup before navigation/auth initialization on the web callback.
const authCompletion = WebBrowser.maybeCompleteAuthSession();

import App from './App';

// registerRootComponent calls AppRegistry.registerComponent('main', () => App);
// It also ensures that whether you load the app in Expo Go or in a native build,
// the environment is set up appropriately
// The callback popup must not refresh the parent window's existing session.
if (Platform.OS !== 'web' || authCompletion.type !== 'success') {
  registerRootComponent(App);
}
