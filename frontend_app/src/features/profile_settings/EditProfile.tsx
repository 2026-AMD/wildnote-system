// EditProfile — sửa hồ sơ, khớp thiết kế
import { Feather } from '@expo/vector-icons';
import { useState } from 'react';
import { Image, Pressable, StyleSheet, Text, View } from 'react-native';

import { AppScreen } from '../../components/app/AppScreen';
import { Button } from '../../components/common/Button';
import { InputField } from '../../components/common/InputField';
import { ProfileStackScreenProps } from '../../navigation/types';
import { useCitizenStore } from '../../store/citizenStore';
import { colors } from '../../theme/colors';
import { radius, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';

export default function EditProfile({
  navigation,
}: ProfileStackScreenProps<'EditProfile'>) {
  const profile = useCitizenStore((s) => s.profile);
  const [name, setName] = useState(profile.name);
  const [email, setEmail] = useState(profile.email);
  const [location, setLocation] = useState(profile.location);

  return (
    <AppScreen title="Edit Profile">
      <View style={styles.avatarWrap}>
        <Image source={profile.avatar} style={styles.avatar} resizeMode="cover" />
        <View style={styles.cameraBadge}>
          <Feather name="camera" size={14} color="#FFFFFF" />
        </View>
        <Text style={styles.changePhoto}>Change profile photo</Text>
      </View>

      <InputField label="Name" value={name} onChangeText={setName} icon="user" autoCapitalize="words" />
      <InputField label="Email" value={email} onChangeText={setEmail} icon="mail" keyboardType="email-address" editable={false} />

      <Text style={styles.label}>Location</Text>
      <Pressable style={styles.select}>
        <Feather name="map-pin" size={17} color={colors.textMuted} />
        <Text style={styles.selectText}>{location}</Text>
        <Feather name="chevron-down" size={17} color={colors.textMuted} />
      </Pressable>

      <Button
        label="Save Changes"
        icon="check"
        onPress={() => navigation.goBack()}
        style={styles.save}
      />
      <Button
        label="Cancel"
        variant="outline"
        onPress={() => navigation.goBack()}
        style={styles.cancel}
      />
    </AppScreen>
  );
}

const styles = StyleSheet.create({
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
  save: {
    marginTop: spacing.xl,
  },
  cancel: {
    marginTop: spacing.sm,
  },
});
