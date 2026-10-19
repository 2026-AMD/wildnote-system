import { useSafeAreaInsets } from 'react-native-safe-area-context';

/**
 * Chiều cao vùng nội dung cần tránh để không bị tab bar pill nổi che
 * (pill 56 + padding 8 trên/dưới + insets bottom).
 */
export function useTabBarSpace(): number {
  const insets = useSafeAreaInsets();
  return insets.bottom + 72;
}
