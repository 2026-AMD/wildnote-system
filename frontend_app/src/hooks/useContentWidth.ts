import { useWindowDimensions } from 'react-native';

import { sizes } from '../theme/layout';

export function useContentWidth(): number {
  const { width } = useWindowDimensions();
  return Math.min(width - sizes.screenPaddingX * 2, sizes.maxContentWidth);
}
