import { useMemo } from 'react';
import { StyleSheet, View } from 'react-native';

import { useTheme } from '../../theme/useTheme';
import { radius } from '../../theme/layout';

interface ProgressBarProps {
  /** 0..1 */
  progress: number;
  height?: number;
}

export function ProgressBar({ progress, height = 6 }: ProgressBarProps) {
  const colors = useTheme().colors;
  const styles = useMemo(
    () =>
      StyleSheet.create({
        track: {
          backgroundColor: colors.skeleton,
          overflow: 'hidden',
          borderRadius: radius.pill,
        },
        fill: {
          backgroundColor: colors.lime,
          height: '100%',
        },
      }),
    [colors],
  );

  const pct = Math.max(0, Math.min(1, progress));
  return (
    <View style={[styles.track, { height, borderRadius: height / 2 }]}>
      <View
        style={[
          styles.fill,
          { width: `${pct * 100}%`, borderRadius: height / 2 },
        ]}
      />
    </View>
  );
}
