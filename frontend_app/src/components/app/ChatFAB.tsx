import { MaterialCommunityIcons } from '@expo/vector-icons';
import { useNavigation } from '@react-navigation/native';
import { useMemo } from 'react';
import { Pressable, StyleSheet } from 'react-native';

import { useTabBarSpace } from '../../hooks/useTabBarSpace';
import { useTheme } from '../../theme/useTheme';
import { shadows } from '../../theme/layout';

/** FAB chatbot (robot xanh) — nổi phía trên tab bar, mở màn Chatbot */
export function ChatFAB() {
  const navigation = useNavigation<any>();
  const tabBarSpace = useTabBarSpace();
  const { colors, mode } = useTheme();

  const styles = useMemo(
    () =>
      StyleSheet.create({
        fab: {
          position: 'absolute',
          right: 20,
          width: 52,
          height: 52,
          borderRadius: 26,
          backgroundColor: colors.primary,
          borderWidth: 1.5,
          borderColor: mode === 'dark' ? colors.olive : colors.lime,
          alignItems: 'center',
          justifyContent: 'center',
          ...shadows.button,
        },
        pressed: {
          transform: [{ scale: 0.94 }],
          opacity: 0.9,
        },
      }),
    [colors, mode],
  );

  return (
    <Pressable
      accessibilityLabel="Open chatbot"
      onPress={() => navigation.navigate('Home', { screen: 'Chatbot' })}
      style={({ pressed }) => [
        styles.fab,
        { bottom: tabBarSpace + 4 },
        pressed && styles.pressed,
      ]}
    >
      <MaterialCommunityIcons
        name="robot-outline"
        size={24}
        color={colors.onPrimary}
      />
    </Pressable>
  );
}
