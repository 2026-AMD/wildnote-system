import { useWindowDimensions } from 'react-native';

import { sizes } from '../theme/layout';

/**
 * Chiều rộng nội dung dùng chung cho các màn auth/welcome:
 * phone = full width (trừ padding 2 bên), tablet/laptop = maxContentWidth, căn giữa.
 */
export function useContentWidth(): number {
  const { width } = useWindowDimensions();
  return Math.min(width - sizes.screenPaddingX * 2, sizes.maxContentWidth);
}
