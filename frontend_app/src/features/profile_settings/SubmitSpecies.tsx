// SubmitSpecies
import { Feather, MaterialCommunityIcons } from '@expo/vector-icons';
import { useNavigation } from '@react-navigation/native';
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
import { submitSpeciesProposalApi } from '../../api/mock/mockApi';
import { AppScreen } from '../../components/app/AppScreen';
import { PillTabs } from '../../components/app/PillTabs';
import { Button } from '../../components/common/Button';
import { InputField } from '../../components/common/InputField';
import { useCitizenStore } from '../../store/citizenStore';
import { useIsDesktop } from '../../hooks/useIsDesktop';
import { useRequireAuth } from '../../hooks/useRequireAuth';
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

export default function SubmitSpecies() {
  const navigation = useNavigation<any>();
  const addSubmission = useCitizenStore((s) => s.addSubmission);
  const requireAuth = useRequireAuth();
  const [group, setGroup] = useState('flowers');
  const [commonName, setCommonName] = useState('');
  const [scientificName, setScientificName] = useState('');
  const [location, setLocation] = useState('');
  const [permission, requestPermission] = ImagePicker.useMediaLibraryPermissions();
  const [photoUri, setPhotoUri] = useState<string | null>(null);
  const [photoBase64, setPhotoBase64] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const { colors, family } = useTheme();
  const isDesktop = useIsDesktop();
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
          color: family === 'animal' ? colors.onPrimaryLight : '#034001',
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
        columns: {
          flexDirection: 'row',
          gap: spacing.xxl,
          alignItems: 'flex-start',
        },
        leftCol: {
          flex: 1.4,
        },
        rightCol: {
          width: 360,
        },
        infoCard: {
          backgroundColor: colors.surface,
          borderRadius: radius.xl,
          borderWidth: 1,
          borderColor: colors.border,
          padding: spacing.lg,
          marginTop: spacing.sm,
          gap: spacing.sm,
        },
        infoTitle: {
          fontFamily: fontFamilies.headingSemi,
          fontSize: 17,
          color: colors.textPrimary,
          marginTop: spacing.xs,
        },
        infoText: {
          fontFamily: fontFamilies.body,
          fontSize: 13,
          lineHeight: 19,
          color: colors.textSecondary,
        },
      }),
    [colors, family, isDesktop],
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
      base64: true,
    });
    if (!result.canceled && result.assets?.[0]) {
      const asset = result.assets[0];
      setPhotoUri(asset.uri);
      if (asset.base64) {
        setPhotoBase64(asset.base64);
      } else if (asset.uri.startsWith('data:image/')) {
        setPhotoBase64(asset.uri);
      } else {
        setPhotoBase64(null);
      }
    }
  };

  const goToMySubmissions = () => {
    const state = navigation.getState?.();
    const routeNames: string[] = state?.routeNames ?? [];
    if (routeNames.includes('MySubmissions')) {
      navigation.navigate('MySubmissions');
    } else {
      navigation.navigate('Profile', {
        screen: 'MySubmissions',
        initial: false,
      });
    }
  };

  const submit = async () => {
    if (submitting) return;
    if (!requireAuth()) return;
    const trimmedCommon = commonName.trim();
    const trimmedScientific = scientificName.trim();
    if (!trimmedCommon && !trimmedScientific) {
      setErrorMsg('Please enter a common name or scientific name.');
      setSuccessMsg(null);
      return;
    }
    setSubmitting(true);
    setErrorMsg(null);
    setSuccessMsg(null);
    try {
      const finalCommon = trimmedCommon || trimmedScientific;
      const suggestedKey = finalCommon
        .normalize('NFD')
        .replace(/[\u0300-\u036f]/g, '')
        .replace(/[đĐ]/g, 'd')
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, '_')
        .replace(/^_|_$/g, '');
      const apiRes = await submitSpeciesProposalApi({
        speciesKey: suggestedKey || undefined,
        commonName: finalCommon,
        scientificName: trimmedScientific || undefined,
        description: `Group: ${group}`,
        distributionDescription: location.trim() || 'Vietnam',
        imageBase64: photoBase64 || undefined,
      });
      addSubmission({
        id: apiRes?.id ?? `sub-${Date.now()}`,
        name: finalCommon,
        image: photoUri ? { uri: photoUri } : speciesImages.unknownplant,
        submittedAt: 'Submitted just now',
        status: (apiRes?.status as any) || 'pending',
      });
      setCommonName('');
      setScientificName('');
      setLocation('');
      setPhotoUri(null);
      setPhotoBase64(null);
      setSuccessMsg(`"${finalCommon}" has been submitted for moderator review!`);
      Alert.alert('Submitted!', 'Your species is pending review.', [
        {
          text: 'View my submissions',
          onPress: goToMySubmissions,
        },
        { text: 'Done', style: 'cancel' },
      ]);
      setTimeout(() => {
        goToMySubmissions();
      }, 600);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Could not submit species.');
    } finally {
      setSubmitting(false);
    }
  };

  const formBlock = (
    <>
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

      <InputField
        label="Location (optional)"
        value={location}
        onChangeText={setLocation}
        placeholder="e.g. Tao Dan Park, Ho Chi Minh City"
      />

      <Text style={styles.label}>Date of Observation</Text>
      <View style={styles.select}>
        <Feather name="calendar" size={17} color={colors.textMuted} />
        <Text style={styles.selectText}>{formatLongDate(new Date())}</Text>
        <Feather name="chevron-down" size={17} color={colors.textMuted} />
      </View>

      {errorMsg ? (
        <Text style={{ color: colors.error, fontFamily: fontFamilies.bodyMedium, fontSize: 13, marginBottom: spacing.xs }}>
          {errorMsg}
        </Text>
      ) : null}
      {successMsg ? (
        <Text style={{ color: colors.primary, fontFamily: fontFamilies.bodyMedium, fontSize: 13, marginBottom: spacing.xs }}>
          {successMsg}
        </Text>
      ) : null}

      <Button
        label={submitting ? 'Submitting...' : 'Submit Species'}
        icon="arrow-right"
        onPress={submit}
        disabled={submitting}
        style={styles.submit}
      />
      {!isDesktop ? (
        <View style={styles.tipRow}>
          <MaterialCommunityIcons name="leaf" size={14} color={colors.textMuted} />
          <Text style={styles.tip}>+50 XP bonus for each approved species</Text>
        </View>
      ) : null}
    </>
  );

  if (isDesktop) {
    return (
      <AppScreen title="Submit Species">
        <View style={styles.columns}>
          <View style={styles.leftCol}>{formBlock}</View>
          <View style={styles.rightCol}>
            <View style={styles.infoCard}>
              <MaterialCommunityIcons name="sprout-outline" size={22} color={colors.primary} />
              <Text style={styles.infoTitle}>A little discovery goes a long way</Text>
              <Text style={styles.infoText}>Photos are required — PNG, JPG up to 10MB.</Text>
              <Text style={styles.infoText}>Every approved species earns you +50 XP.</Text>
              <Text style={styles.infoText}>Submissions are reviewed before they go live.</Text>
            </View>
          </View>
        </View>
      </AppScreen>
    );
  }

  return (
    <AppScreen title="Submit Species">
      {formBlock}
    </AppScreen>
  );
}
