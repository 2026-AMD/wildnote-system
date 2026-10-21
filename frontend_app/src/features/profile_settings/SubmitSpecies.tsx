// SubmitSpecies — gửi loài mới, khớp thiết kế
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

import { speciesImages } from '../../api/mock/mockData';
import { AppScreen } from '../../components/app/AppScreen';
import { PillTabs } from '../../components/app/PillTabs';
import { Button } from '../../components/common/Button';
import { InputField } from '../../components/common/InputField';
import { ProfileStackScreenProps } from '../../navigation/types';
import { useCitizenStore } from '../../store/citizenStore';
import { useTheme } from '../../theme/useTheme';
import { radius, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';
import { formatLongDate } from '../../utils/dates';

const GROUP_TABS = [
  { key: 'trees', label: 'Trees' },
  { key: 'flowers', label: 'Flowers' },
  { key: 'herbs', label: 'Herbs' },
  { key: 'other', label: 'Other' },
];

export default function SubmitSpecies({
  navigation,
}: ProfileStackScreenProps<'SubmitSpecies'>) {
  const addSubmission = useCitizenStore((s) => s.addSubmission);
  const [group, setGroup] = useState('flowers');
  const [commonName, setCommonName] = useState('');
  const [scientificName, setScientificName] = useState('');
  const [location, setLocation] = useState('');
  const [permission, requestPermission] = ImagePicker.useMediaLibraryPermissions();
  const [photoUri, setPhotoUri] = useState<string | null>(null);

  const colors = useTheme().colors;
  const styles = useMemo(
    () =>
      StyleSheet.create({
        photoCard: {
          backgroundColor: colors.surface,
          borderWidth: 1.5,
          borderStyle: 'dashed',
          borderColor: colors.primary,
          borderRadius: radius.xl,
          paddingVertical: spacing.xl,
          alignItems: 'center',
          marginTop: spacing.sm,
          marginBottom: spacing.lg,
        },
        pressed: {
          opacity: 0.7,
        },
        photoIcons: {
          marginBottom: spacing.sm,
        },
        plusBadge: {
          position: 'absolute',
          right: -14,
          bottom: -6,
          width: 20,
          height: 20,
          borderRadius: 10,
          backgroundColor: colors.lime,
          alignItems: 'center',
          justifyContent: 'center',
        },
        plusText: {
          color: '#FFFFFF',
          fontSize: 14,
          fontWeight: '700',
          lineHeight: 17,
        },
        photoTitle: {
          fontFamily: fontFamilies.bodySemi,
          fontSize: 15,
          color: colors.textPrimary,
        },
        photoSub: {
          fontFamily: fontFamilies.body,
          fontSize: 11,
          color: colors.textMuted,
          marginTop: 2,
        },
        requiredTag: {
          position: 'absolute',
          top: spacing.sm,
          right: spacing.sm,
          backgroundColor: colors.accentSoft,
          borderRadius: radius.pill,
          paddingHorizontal: spacing.sm,
          paddingVertical: 3,
        },
        requiredText: {
          fontFamily: fontFamilies.bodySemi,
          fontSize: 10,
          color: colors.primary,
        },
        pickedRow: {
          flexDirection: 'row',
          alignItems: 'center',
          gap: spacing.md,
        },
        pickedThumb: {
          width: 52,
          height: 52,
          borderRadius: radius.md,
          backgroundColor: colors.skeleton,
        },
        pickedName: {
          fontFamily: fontFamilies.bodySemi,
          fontSize: 14,
          color: colors.textPrimary,
        },
        pickedHint: {
          fontFamily: fontFamilies.body,
          fontSize: 11,
          color: colors.textMuted,
        },
        label: {
          fontFamily: fontFamilies.bodyMedium,
          fontSize: 13,
          color: colors.textPrimary,
          marginBottom: spacing.sm,
          marginTop: spacing.sm,
        },
        select: {
          flexDirection: 'row',
          alignItems: 'center',
          gap: spacing.sm,
          backgroundColor: colors.surface,
          borderWidth: 1,
          borderColor: colors.border,
          borderRadius: radius.lg,
          height: 52,
          paddingHorizontal: spacing.lg,
          marginBottom: spacing.lg,
        },
        selectText: {
          flex: 1,
          fontFamily: fontFamilies.body,
          fontSize: 14,
          color: colors.textMuted,
        },
        submit: {
          marginTop: spacing.md,
        },
        tipRow: {
          flexDirection: 'row',
          alignItems: 'center',
          justifyContent: 'center',
          gap: 6,
          marginTop: spacing.md,
        },
        tip: {
          fontFamily: fontFamilies.body,
          fontSize: 12,
          color: colors.textMuted,
        },
      }),
    [colors],
  );

  const pickImage = async () => {
    if (!permission?.granted) {
      const res = await requestPermission();
      if (!res.granted) {
        if (!res.canAskAgain) {
          Alert.alert(
            'Photo access needed',
            'Enable photo access in Settings to add photos.',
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
      setPhotoUri(result.assets[0].uri);
    }
  };

  const submit = () => {
    addSubmission({
      id: `sub-${Date.now()}`,
      name: commonName.trim() || scientificName.trim() || 'Unnamed species',
      image: photoUri ? { uri: photoUri } : speciesImages.unknownplant,
      submittedAt: 'Submitted just now',
      status: 'pending',
    });
    Alert.alert('Submitted!', 'Your species is pending review.', [
      { text: 'View my submissions', onPress: () => navigation.navigate('MySubmissions') },
      { text: 'Done', style: 'cancel' },
    ]);
  };

  return (
    <AppScreen title="Submit Species">
      <Pressable
        onPress={pickImage}
        style={({ pressed }) => [styles.photoCard, pressed && styles.pressed]}
      >
        {photoUri ? (
          <View style={styles.pickedRow}>
            <Image source={{ uri: photoUri }} style={styles.pickedThumb} resizeMode="cover" />
            <View>
              <Text style={styles.pickedName}>Photo attached</Text>
              <Text style={styles.pickedHint}>Tap to replace</Text>
            </View>
          </View>
        ) : (
          <>
            <View style={styles.photoIcons}>
              <Feather name="camera" size={26} color={colors.primary} />
              <View style={styles.plusBadge}>
                <Text style={styles.plusText}>+</Text>
              </View>
            </View>
            <Text style={styles.photoTitle}>Add photos</Text>
            <Text style={styles.photoSub}>PNG, JPG up to 10MB</Text>
          </>
        )}
        <View style={styles.requiredTag}>
          <Text style={styles.requiredText}>Required</Text>
        </View>
      </Pressable>

      <InputField label="Common name (optional)" value={commonName} onChangeText={setCommonName} autoCapitalize="words" placeholder="e.g. Lotus" />
      <InputField label="Scientific name (optional)" value={scientificName} onChangeText={setScientificName} placeholder="e.g. Nelumbo nucifera" />

      <Text style={styles.label}>Specific Group</Text>
      <PillTabs items={GROUP_TABS} value={group} onChange={setGroup} />

      <Text style={styles.label}>Location</Text>
      <View style={styles.select}>
        <Feather name="map-pin" size={17} color={colors.textMuted} />
        <Text style={styles.selectText}>{location || 'Select on map or enter manually'}</Text>
        <Feather name="chevron-down" size={17} color={colors.textMuted} />
      </View>

      <Text style={styles.label}>Date of Observation</Text>
      <View style={styles.select}>
        <Feather name="calendar" size={17} color={colors.textMuted} />
        <Text style={styles.selectText}>{formatLongDate(new Date())}</Text>
        <Feather name="chevron-down" size={17} color={colors.textMuted} />
      </View>

      <Button
        label="Submit Species"
        icon="arrow-right"
        onPress={submit}
        style={styles.submit}
      />
      <View style={styles.tipRow}>
        <MaterialCommunityIcons name="leaf" size={14} color={colors.textMuted} />
        <Text style={styles.tip}>+50 XP bonus for each approved species</Text>
      </View>
    </AppScreen>
  );
}
