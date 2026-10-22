import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { useIsDesktop } from './useIsDesktop';

export function useTabBarSpace(): number {
  const insets = useSafeAreaInsets();
  const isDesktop = useIsDesktop();
  return isDesktop ? 0 : insets.bottom + 72;
}
