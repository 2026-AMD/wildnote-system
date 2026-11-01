// NewTicket
import { Feather, MaterialCommunityIcons } from '@expo/vector-icons';
import * as ImagePicker from 'expo-image-picker';
import { useMemo, useState } from 'react';
import {
  Alert,
  Image,
  Linking,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';

import { getHelpCategory, helpCategories } from '../../api/mock/mockData';
import { createSupportTicketApi } from '../../api/mock/mockApi';
import { AppScreen } from '../../components/app/AppScreen';
import { Button } from '../../components/common/Button';
import { InputField } from '../../components/common/InputField';
import { useIsDesktop } from '../../hooks/useIsDesktop';
import { ProfileStackScreenProps } from '../../navigation/types';
import { useTheme } from '../../theme/useTheme';
import { radius, shadows, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';

const pad2 = (n: number) => String(n).padStart(2, '0');

export default function NewTicket({
  navigation,
  route,
}: ProfileStackScreenProps<'NewTicket'>) {
  const category = getHelpCategory(route.params?.categoryKey ?? 'observation');
  const [categoryKey, setCategoryKey] = useState(category.key);
  const activeCategory = getHelpCategory(categoryKey);
  const [subject, setSubject] = useState<string | null>(null);
  const [description, setDescription] = useState('');
  const [location, setLocation] = useState('');
  const [photos, setPhotos] = useState<string[]>([]);
  const [open, setOpen] = useState<'category' | 'subject' | null>(null);

  const [permission, requestPermission] = ImagePicker.useMediaLibraryPermissions();

  const colors = useTheme().colors;
  const isDesktop = useIsDesktop();
  const styles = useMemo(
    () =>
      StyleSheet.create({
        addPhotos: {
          flexDirection: 'row',
          alignItems: 'center',
          gap: spacing.md,
          backgroundColor: colors.primaryLight,
          borderRadius: radius.lg,
          borderWidth: 1,
          borderStyle: 'dashed',
          borderColor: colors.accent,
          padding: spacing.lg,
          marginBottom: spacing.xl,
        },
        addPhotosPressed: {
          opacity: 0.8,
        },
        addPhotosTexts: {
          flex: 1,
        },
        addPhotosTitle: {
          fontFamily: fontFamilies.bodySemi,
          fontSize: 15,
          color: colors.textPrimary,
        },
        addPhotosSub: {
          marginTop: 2,
          fontFamily: fontFamilies.body,
          fontSize: 12,
          color: colors.textSecondary,
        },
        thumb: {
          width: 52,
          height: 52,
          borderRadius: radius.md,
          backgroundColor: colors.skeleton,
        },
        fieldLabel: {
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
        fieldGap: {
          marginBottom: spacing.lg,
        },
        options: {
          backgroundColor: colors.surface,
          borderWidth: 1,
          borderColor: colors.border,
          borderRadius: radius.lg,
          marginTop: spacing.xs,
          overflow: 'hidden',
          ...shadows.card,
        },
        option: {
          paddingHorizontal: spacing.lg,
          paddingVertical: spacing.md,
          borderBottomWidth: StyleSheet.hairlineWidth,
          borderBottomColor: colors.border,
        },
        optionText: {
          fontFamily: fontFamilies.body,
          fontSize: 14,
          color: colors.textSecondary,
        },
        optionTextActive: {
          color: colors.primary,
          fontFamily: fontFamilies.bodySemi,
        },
        description: {
          backgroundColor: colors.surface,
          borderWidth: 1,
          borderColor: colors.border,
          borderRadius: radius.lg,
          minHeight: 120,
          padding: spacing.md,
          fontFamily: fontFamilies.body,
          fontSize: 15,
          lineHeight: 20,
          color: colors.textPrimary,
          textAlignVertical: 'top',
          marginBottom: spacing.lg,
        },
        columns: {
          flexDirection: 'row',
          gap: spacing.xxl,
          alignItems: 'flex-start',
        },
        leftCol: {
          flex: 1.5,
        },
        rightCol: {
          width: 380,
        },
        submit: {
          marginTop: spacing.md,
        },
      }),
    [colors, isDesktop],
  );

  const pickPhoto = async () => {
    if (!permission?.granted) {
      const req = await requestPermission();
      if (!req.granted) {
        if (!req.canAskAgain) {
          Alert.alert(
            'Photo access is off',
            'Enable photo access in Settings to attach photos to your ticket.',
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
      setPhotos((p) => [...p, result.assets![0].uri]);
    }
  };

  const canSubmit = photos.length > 0 && !!subject && description.trim().length > 0;

  const submit = async () => {
    const now = new Date();
    const submittedAt = `${now.getFullYear()} - ${pad2(now.getMonth() + 1)} - ${pad2(
      now.getDate(),
    )} ${pad2(now.getHours())}:${pad2(now.getMinutes())}`;
    const mappedCategory =
      categoryKey === 'account'
        ? 'account'
        : categoryKey === 'technical'
          ? 'bug'
          : categoryKey === 'observation'
            ? 'feature'
            : 'other';
    await createSupportTicketApi({
      subject: subject || activeCategory.title,
      message: location.trim()
        ? `${description.trim()}\n\nLocation: ${location.trim()}`
        : description.trim(),
      category: mappedCategory,
    });
    navigation.navigate('TicketSent', {
      category: activeCategory.title,
      submittedAt,
    });
  };

  const leftBlock = (
    <>
      <Pressable
        onPress={() => void pickPhoto()}
        style={({ pressed }) => [
          styles.addPhotos,
          pressed && styles.addPhotosPressed,
        ]}
      >
        <Feather name="camera" size={22} color={colors.primary} />
        <View style={styles.addPhotosTexts}>
          <Text style={styles.addPhotosTitle}>Add photos</Text>
          <Text style={styles.addPhotosSub}>
            {photos.length > 0 ? `${photos.length} attached` : 'Required'}
          </Text>
        </View>
        {photos.slice(0, 2).map((uri) => (
          <Image key={uri} source={{ uri }} style={styles.thumb} resizeMode="cover" />
        ))}
        <Feather name="plus" size={20} color={colors.primary} />
      </Pressable>

      <Text style={styles.fieldLabel}>Category</Text>
      <Pressable
        style={styles.select}
        onPress={() => setOpen(open === 'category' ? null : 'category')}
      >
        <MaterialCommunityIcons name="sprout" size={18} color={colors.primary} />
        <Text style={styles.selectText}>{activeCategory.title}</Text>
        <Feather
          name={open === 'category' ? 'chevron-up' : 'chevron-down'}
          size={17}
          color={colors.textMuted}
        />
      </Pressable>
      {open === 'category' ? (
        <View style={[styles.options, styles.fieldGap]}>
          {helpCategories.map((opt) => (
            <Pressable
              key={opt.key}
              style={styles.option}
              onPress={() => {
                setCategoryKey(opt.key);
                setSubject(null);
                setOpen(null);
              }}
            >
              <Text
                style={[
                  styles.optionText,
                  opt.key === categoryKey && styles.optionTextActive,
                ]}
              >
                {opt.title}
              </Text>
            </Pressable>
          ))}
        </View>
      ) : null}

      <Text style={styles.fieldLabel}>Subject</Text>
      <Pressable
        style={styles.select}
        onPress={() => setOpen(open === 'subject' ? null : 'subject')}
      >
        <Text style={styles.selectText}>{subject ?? 'Choose a subject'}</Text>
        <Feather
          name={open === 'subject' ? 'chevron-up' : 'chevron-down'}
          size={17}
          color={colors.textMuted}
        />
      </Pressable>
      {open === 'subject' ? (
        <View style={[styles.options, styles.fieldGap]}>
          {activeCategory.subjects.map((opt) => (
            <Pressable
              key={opt}
              style={styles.option}
              onPress={() => {
                setSubject(opt);
                setOpen(null);
              }}
            >
              <Text
                style={[styles.optionText, opt === subject && styles.optionTextActive]}
              >
                {opt}
              </Text>
            </Pressable>
          ))}
        </View>
      ) : null}

      <Text style={[styles.fieldLabel, { marginTop: spacing.lg }]}>
        Description
      </Text>
      <TextInput
        style={styles.description}
        value={description}
        onChangeText={setDescription}
        multiline
        placeholder="Describe your issue..."
        placeholderTextColor={colors.textMuted}
      />
    </>
  );

  const rightBlock = (
    <>
      <InputField
        label="Location (optional)"
        value={location}
        onChangeText={setLocation}
        placeholder="Select on map or enter manually"
        icon="map-pin"
        autoCapitalize="words"
      />

      <Button
        label="Submit Ticket"
        icon="arrow-right"
        disabled={!canSubmit}
        onPress={submit}
        style={styles.submit}
      />
    </>
  );

  if (isDesktop) {
    return (
      <AppScreen title="Help & Support">
        <View style={styles.columns}>
          <View style={styles.leftCol}>{leftBlock}</View>
          <View style={styles.rightCol}>{rightBlock}</View>
        </View>
      </AppScreen>
    );
  }

  return (
    <AppScreen title="Help & Support">
      {leftBlock}
      {rightBlock}
    </AppScreen>
  );
}
