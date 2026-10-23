// EditProfile
import { Feather } from '@expo/vector-icons';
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
import { Button } from '../../components/common/Button';
import { InputField } from '../../components/common/InputField';
import { useIsDesktop } from '../../hooks/useIsDesktop';
import { ProfileStackScreenProps } from '../../navigation/types';
import { useCitizenStore } from '../../store/citizenStore';
import { useTheme } from '../../theme/useTheme';
import { radius, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';

export default function EditProfile({
  navigation,
}: ProfileStackScreenProps<'EditProfile'>) {
  const profile = useCitizenStore((s) => s.profile);
  const updateProfile = useCitizenStore((s) => s.updateProfile);
  const [name, setName] = useState(profile.name);
  const [phone, setPhone] = useState(profile.phone ?? '');
  const [location, setLocation] = useState(profile.location);
  const [avatarUri, setAvatarUri] = useState<string | null>(
    profile.avatarUri ?? null,
  );

  const [permission, requestPermission] = ImagePicker.useMediaLibraryPermissions();

  const colors = useTheme().colors;
  const isDesktop = useIsDesktop();
  const styles = useMemo(() => StyleSheet.create({
    avatarWrap: {
      alignItems: 'center',
      marginTop: spacing.md,
      marginBottom: spacing.xl,
    },
    avatar: {
      width: 96,
      height: 96,
      borderRadius: 48,
      backgroundColor: colors.skeleton,
    },
    cameraBadge: {
      position: 'absolute',
      top: 66,
      left: '50%',
      marginLeft: 20,
      width: 26,
      height: 26,
      borderRadius: 13,
      backgroundColor: colors.primary,
      alignItems: 'center',
      justifyContent: 'center',
      borderWidth: 2,
      borderColor: colors.bg,
    },
    changePhoto: {
      marginTop: spacing.sm,
      fontFamily: fontFamilies.body,
      fontSize: 12,
      color: colors.textSecondary,
    },
    label: {
      fontFamily: fontFamilies.bodyMedium,
      fontSize: 13,
      color: colors.textPrimary,
      marginBottom: spacing.sm,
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
    },
    selectText: {
      flex: 1,
      fontFamily: fontFamilies.body,
      fontSize: 15,
      color: colors.textPrimary,
    },
    columns: {
      flexDirection: 'row',
      gap: spacing.xxxl,
      alignItems: 'flex-start',
    },
    leftCol: {
      flex: 1.4,
    },
    rightCol: {
      width: 340,
    },
    save: {
      marginTop: spacing.xl,
    },
    cancel: {
      marginTop: spacing.sm,
    },
  }), [colors, isDesktop]);

  const pickAvatar = async () => {
    if (!permission?.granted) {
      const req = await requestPermission();
      if (!req.granted) {
        if (!req.canAskAgain) {
          Alert.alert(
            'Photo access is off',
            'Enable photo access in Settings to change your profile photo.',
            [
              { text: 'Open Settings', onPress: () => void Linking.openSettings() },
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
      setAvatarUri(result.assets[0].uri);
    }
  };

  const save = () => {
    updateProfile({
      name: name.trim().length > 0 ? name.trim() : profile.name,
      phone: phone.trim(),
      location,
      avatarUri,
    });
    navigation.goBack();
  };

  const avatarBlock = (
    <Pressable style={styles.avatarWrap} onPress={() => void pickAvatar()}>
      <Image
        source={avatarUri ? { uri: avatarUri } : profile.avatar}
        style={styles.avatar}
        resizeMode="cover"
      />
      <View style={styles.cameraBadge}>
        <Feather name="camera" size={14} color={colors.onPrimary} />
      </View>
      <Text style={styles.changePhoto}>Change profile photo</Text>
    </Pressable>
  );

  const formBlock = (
    <>
      <InputField label="Name" value={name} onChangeText={setName} icon="user" autoCapitalize="words" />
      <InputField label="Email" value={profile.email} onChangeText={() => {}} icon="mail" keyboardType="email-address" editable={false} />
      <InputField
        label="Phone"
        value={phone}
        onChangeText={setPhone}
        placeholder="Add phone number"
        icon="phone"
        keyboardType="phone-pad"
        autoCapitalize="none"
      />

      <Text style={styles.label}>Location</Text>
      <Pressable style={styles.select}>
        <Feather name="map-pin" size={17} color={colors.textMuted} />
        <Text style={styles.selectText}>{location}</Text>
        <Feather name="chevron-down" size={17} color={colors.textMuted} />
      </Pressable>

      <Button
        label="Save Changes"
        icon="check"
        onPress={save}
        style={styles.save}
      />
      <Button
        label="Cancel"
        variant="outline"
        onPress={() => navigation.goBack()}
        style={styles.cancel}
      />
    </>
  );

  if (isDesktop) {
    return (
      <AppScreen title="Edit Profile">
        <View style={styles.columns}>
          <View style={styles.leftCol}>{formBlock}</View>
          <View style={styles.rightCol}>{avatarBlock}</View>
        </View>
      </AppScreen>
    );
  }

  return (
    <AppScreen title="Edit Profile">
      {avatarBlock}
      {formBlock}
    </AppScreen>
  );
}
