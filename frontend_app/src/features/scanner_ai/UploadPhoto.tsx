// UploadPhoto
import { Feather, MaterialCommunityIcons } from '@expo/vector-icons';
import * as ImagePicker from 'expo-image-picker';
import { useMemo, useState } from 'react';
import {
  Alert,
  Image,
  Linking,
  Pressable,
  StyleSheet,
  Text,
  View,
} from 'react-native';

import { AppScreen } from '../../components/app/AppScreen';
import { SectionTitle } from '../../components/app/SectionTitle';
import { Button } from '../../components/common/Button';
import { useIsDesktop } from '../../hooks/useIsDesktop';
import { ScanStackScreenProps } from '../../navigation/types';
import { useCitizenStore } from '../../store/citizenStore';
import { useTheme } from '../../theme/useTheme';
import { radius, spacing } from '../../theme/layout';
import { fontFamilies, typography } from '../../theme/typography';
import { PlantGroup } from '../../types/app';

const PLANT_TYPES: { key: PlantGroup; label: string; icon: string }[] = [
  { key: 'trees', label: 'Trees', icon: 'tree' },
  { key: 'flowers', label: 'Flowers', icon: 'flower' },
  { key: 'herbs', label: 'Herbs', icon: 'sprout' },
  { key: 'other', label: 'Other', icon: 'leaf-maple' },
];

export default function UploadPhoto({
  navigation,
}: ScanStackScreenProps<'UploadPhoto'>) {
  const scanPlantType = useCitizenStore((s) => s.scanPlantType);
  const setScanPlantType = useCitizenStore((s) => s.setScanPlantType);
  const setPickedPhotoUri = useCitizenStore((s) => s.setPickedPhotoUri);
  const [permission, requestPermission] = ImagePicker.useMediaLibraryPermissions();
  const [pickedUri, setPickedUri] = useState<string | null>(null);

  const colors = useTheme().colors;
  const isDesktop = useIsDesktop();
  const styles = useMemo(
    () =>
      StyleSheet.create({
        dropZone: {
          minHeight: isDesktop ? 340 : 250,
          borderRadius: radius.xl,
          borderWidth: 1.5,
          borderStyle: 'dashed',
          borderColor: colors.accent,
          backgroundColor: colors.accentSoft,
          overflow: 'hidden',
          marginTop: spacing.sm,
        },
        pressed: {
          opacity: 0.8,
        },
        dropInner: {
          flex: 1,
          alignItems: 'center',
          justifyContent: 'center',
          gap: spacing.sm,
        },
        cameraCircle: {
          width: 58,
          height: 58,
          borderRadius: 29,
          backgroundColor: colors.primaryLight,
          alignItems: 'center',
          justifyContent: 'center',
          marginBottom: spacing.xs,
        },
        dropTitle: {
          fontFamily: fontFamilies.headingSemi,
          fontSize: 20,
          color: colors.textPrimary,
        },
        pickedImage: {
          width: '100%',
          height: isDesktop ? 340 : 250,
        },
        columns: {
          flexDirection: 'row',
          gap: spacing.xxl,
          alignItems: 'flex-start',
        },
        leftCol: {
          flex: 1,
        },
        rightCol: {
          width: 400,
        },
        label: {
          marginTop: isDesktop ? 0 : spacing.xl,
          marginBottom: spacing.md,
          fontFamily: fontFamilies.bodySemi,
          fontSize: 14,
          color: colors.textPrimary,
        },
        typesRow: {
          flexDirection: 'row',
          gap: spacing.sm,
        },
        typeCard: {
          flex: 1,
          height: 78,
          borderRadius: radius.lg,
          borderWidth: 1.5,
          borderColor: colors.border,
          backgroundColor: colors.surface,
          alignItems: 'center',
          justifyContent: 'center',
          gap: 6,
        },
        typeCardActive: {
          borderColor: colors.primary,
          backgroundColor: colors.accentSoft,
        },
        typeLabel: {
          fontFamily: fontFamilies.bodyMedium,
          fontSize: 11,
          color: colors.textSecondary,
        },
        typeLabelActive: {
          color: colors.primary,
        },
        next: {
          marginTop: isDesktop ? spacing.xl : spacing.xxxl,
        },
      }),
    [colors, isDesktop],
  );

  const permissionDeniedForever =
    !!permission && !permission.granted && !permission.canAskAgain;

  const pickImage = async () => {
    if (!permission?.granted) {
      const res = await requestPermission();
      if (!res.granted) {
        if (!res.canAskAgain) {
          Alert.alert(
            'Photo access needed',
            'Enable photo access in Settings to upload an image.',
            [
              { text: 'Open Settings', onPress: () => Linking.openSettings().catch(() => {}) },
              { text: 'Cancel', style: 'cancel' },
            ],
          );
        }
        return;
      }
    }
    const result = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ['images'],
      quality: 1,
    });
    if (!result.canceled && result.assets?.[0]) {
      const uri = result.assets[0].uri;
      setPickedUri(uri);
      setPickedPhotoUri(uri);
    }
  };

  const dropZoneBlock = (
    <>
      {permissionDeniedForever ? (
        <Pressable
          onPress={() => Linking.openSettings().catch(() => {})}
          style={({ pressed }) => [styles.dropZone, styles.pressed]}
        >
          <View style={styles.dropInner}>
            <View style={styles.cameraCircle}>
              <Feather name="image" size={26} color={colors.primary} />
            </View>
            <Text style={styles.dropTitle}>Photo access is off</Text>
            <Text style={[typography.caption, { color: colors.textSecondary }]}>Tap to open Settings</Text>
          </View>
        </Pressable>
      ) : (
        <Pressable
          onPress={pickImage}
          style={({ pressed }) => [styles.dropZone, pressed && styles.pressed]}
        >
          {pickedUri ? (
            <Image
              source={{ uri: pickedUri }}
              style={styles.pickedImage}
              resizeMode="cover"
            />
          ) : (
            <View style={styles.dropInner}>
              <View style={styles.cameraCircle}>
                <Feather name="camera" size={26} color={colors.primary} />
              </View>
              <Text style={styles.dropTitle}>Tap to upload</Text>
              <Text style={[typography.caption, { color: colors.textSecondary }]}>or choose from gallery</Text>
            </View>
          )}
        </Pressable>
      )}
    </>
  );

  const typeBlock = (
    <>
      <SectionTitle style={styles.label}>Select plant type</SectionTitle>
      <View style={styles.typesRow}>
        {PLANT_TYPES.map((t) => {
          const active = scanPlantType === t.key;
          return (
            <Pressable
              key={t.key}
              onPress={() => setScanPlantType(t.key)}
              style={({ pressed }) => [
                styles.typeCard,
                active && styles.typeCardActive,
                pressed && styles.pressed,
              ]}
            >
              <MaterialCommunityIcons
                name={t.icon as never}
                size={22}
                color={active ? colors.primary : colors.textSecondary}
              />
              <Text style={[styles.typeLabel, active && styles.typeLabelActive]}>
                {t.label}
              </Text>
            </Pressable>
          );
        })}
      </View>

      <Button
        label="Next"
        arrow
        disabled={!pickedUri}
        onPress={() => navigation.navigate('AILoading', { picked: true })}
        style={styles.next}
      />
    </>
  );

  if (isDesktop) {
    return (
      <AppScreen title="Upload Photo">
        <View style={styles.columns}>
          <View style={styles.leftCol}>{dropZoneBlock}</View>
          <View style={styles.rightCol}>{typeBlock}</View>
        </View>
      </AppScreen>
    );
  }

  return (
    <AppScreen title="Upload Photo">
      {dropZoneBlock}
      {typeBlock}
    </AppScreen>
  );
}
