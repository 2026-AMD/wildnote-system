// Permissions — màn giáo dục trước khi vào app (camera + location), khớp thiết kế
import { useMemo } from 'react';
import { Image, ScrollView, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { speciesImages } from '../../api/mock/mockData';
import { Button } from '../../components/common/Button';
import { Logo } from '../../components/common/Logo';
import { RootStackScreenProps } from '../../navigation/types';
import { useCitizenStore } from '../../store/citizenStore';
import { useTheme } from '../../theme/useTheme';
import { radius, sizes, spacing } from '../../theme/layout';
import { typography } from '../../theme/typography';

export default function Permissions({
  navigation,
}: RootStackScreenProps<'Permissions'>) {
  const setPermissionsAsked = useCitizenStore((s) => s.setPermissionsAsked);

  const colors = useTheme().colors;
  const styles = useMemo(() => StyleSheet.create({
  root: {
    flex: 1,
    backgroundColor: colors.bg,
  },
  content: {
    flexGrow: 1,
    paddingHorizontal: spacing.xxl,
    paddingVertical: spacing.lg,
  },
  column: {
    flex: 1,
    width: '100%',
    maxWidth: sizes.maxContentWidth,
    alignSelf: 'center',
  },
  hero: {
    width: '100%',
    aspectRatio: 353 / 254,
    borderRadius: radius.xl,
    marginTop: spacing.xxl,
    marginBottom: spacing.xl,
    backgroundColor: colors.skeleton,
  },
  center: {
    textAlign: 'center',
  },
  btn: {
    marginTop: spacing.lg,
  },
}), [colors]);

  const go = () => {
    setPermissionsAsked(true);
    navigation.replace('CitizenShell', {} as never);
  };

  return (
    <SafeAreaView style={styles.root}>
      <ScrollView
        contentContainerStyle={styles.content}
        showsVerticalScrollIndicator={false}
      >
        <View style={styles.column}>
          <Logo size={13} />

          <Image
            source={speciesImages.permissionsForest}
            style={styles.hero}
            resizeMode="cover"
          />

          <Text style={[typography.h2, styles.center]}>
            Allow Wildnote to access your camera and location?
          </Text>
          <Text style={[typography.subtitle, styles.center]}>
            We need these permissions to help you identify species and save
            your observations.
          </Text>

          <Button label="Allow" arrow onPress={go} style={styles.btn} />
          <Button
            label="Not now"
            variant="outline"
            onPress={go}
            style={styles.btn}
          />
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}
