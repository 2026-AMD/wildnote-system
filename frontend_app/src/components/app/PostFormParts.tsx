// PostFormParts
import { Feather, MaterialCommunityIcons } from '@expo/vector-icons';
import { useNavigation } from '@react-navigation/native';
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

import { getSpeciesById, speciesCatalog } from '../../api/mock/mockData';
import { Button } from '../common/Button';
import { useTheme } from '../../theme/useTheme';
import { radius, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';

export function PostCaptionBox({
  label,
  value,
  onChange,
  placeholder = 'Share your nature discovery...',
}: {
  label?: string;
  value: string;
  onChange: (v: string) => void;
  placeholder?: string;
}) {
  const colors = useTheme().colors;
  const styles = useMemo(
    () =>
      StyleSheet.create({
        label: {
          fontFamily: fontFamilies.bodyMedium,
          fontSize: 13,
          color: colors.textPrimary,
          marginBottom: spacing.sm,
        },
        box: {
          backgroundColor: colors.surface,
          borderWidth: 1,
          borderColor: colors.border,
          borderRadius: radius.lg,
          padding: spacing.md,
        },
        input: {
          minHeight: 130,
          fontFamily: fontFamilies.body,
          fontSize: 15,
          lineHeight: 21,
          color: colors.textPrimary,
          textAlignVertical: 'top',
        },
        counter: {
          marginTop: spacing.xs,
          alignSelf: 'flex-end',
          fontFamily: fontFamilies.body,
          fontSize: 12,
          color: colors.textMuted,
        },
      }),
    [colors],
  );

  return (
    <View>
      {label ? <Text style={styles.label}>{label}</Text> : null}
      <View style={styles.box}>
        <TextInput
          style={styles.input}
          multiline
          maxLength={500}
          value={value}
          onChangeText={onChange}
          placeholder={placeholder}
          placeholderTextColor={colors.textMuted}
        />
        <Text style={styles.counter}>{value.length}/500</Text>
      </View>
    </View>
  );
}

export function PostMediaPicker({
  uri,
  onPick,
  onRemove,
}: {
  uri: string | null;
  onPick: (uri: string) => void;
  onRemove: () => void;
}) {
  const colors = useTheme().colors;
  const [permission, requestPermission] = ImagePicker.useMediaLibraryPermissions();
  const styles = useMemo(
    () =>
      StyleSheet.create({
        dropZone: {
          minHeight: 180,
          borderRadius: radius.xl,
          borderWidth: 1.5,
          borderStyle: 'dashed',
          borderColor: colors.accent,
          backgroundColor: colors.accentSoft,
          alignItems: 'center',
          justifyContent: 'center',
          gap: 4,
          padding: spacing.lg,
        },
        dropIcon: {
          width: 52,
          height: 52,
          borderRadius: 26,
          backgroundColor: colors.primaryLight,
          alignItems: 'center',
          justifyContent: 'center',
          marginBottom: spacing.xs,
        },
        dropTitle: {
          fontFamily: fontFamilies.bodySemi,
          fontSize: 15,
          color: colors.textPrimary,
        },
        dropSub: {
          fontFamily: fontFamilies.body,
          fontSize: 12,
          color: colors.textSecondary,
        },
        uploadBtn: {
          marginTop: spacing.sm,
          width: 150,
        },
        previewWrap: {
          borderRadius: radius.xl,
          overflow: 'hidden',
          backgroundColor: colors.skeleton,
        },
        preview: {
          width: '100%',
          height: 220,
        },
        remove: {
          position: 'absolute',
          top: spacing.sm,
          right: spacing.sm,
          width: 28,
          height: 28,
          borderRadius: 14,
          backgroundColor: 'rgba(0,0,0,0.45)',
          alignItems: 'center',
          justifyContent: 'center',
        },
        changeBtn: {
          marginTop: spacing.md,
          alignSelf: 'center',
        },
        pressed: {
          opacity: 0.8,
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
      quality: 0.85,
      base64: true,
    });
    if (!result.canceled && result.assets?.[0]) {
      const asset = result.assets[0];
      if (asset.base64) {
        const mime =
          asset.mimeType && asset.mimeType.startsWith('image/')
            ? asset.mimeType
            : 'image/jpeg';
        onPick(`data:${mime};base64,${asset.base64}`);
      } else {
        onPick(asset.uri);
      }
    }
  };

  if (uri) {
    return (
      <View>
        <View style={styles.previewWrap}>
          <Image source={{ uri }} style={styles.preview} resizeMode="cover" />
          <Pressable
            onPress={onRemove}
            hitSlop={8}
            style={({ pressed }) => [styles.remove, pressed && styles.pressed]}
            accessibilityLabel="Remove photo"
          >
            <Feather name="x" size={16} color="#FFFFFF" />
          </Pressable>
        </View>
        <Button
          label="Change photo / video"
          variant="outline"
          icon="image"
          onPress={() => void pickImage()}
          style={styles.changeBtn}
        />
      </View>
    );
  }

  return (
    <Pressable
      onPress={() => void pickImage()}
      style={({ pressed }) => [styles.dropZone, pressed && styles.pressed]}
    >
      <View style={styles.dropIcon}>
        <Feather name="image" size={24} color={colors.primary} />
      </View>
      <Text style={styles.dropTitle}>Add photos or videos</Text>
      <Text style={styles.dropSub}>Show the species you discovered</Text>
      <Button label="Upload" variant="outline" onPress={() => void pickImage()} style={styles.uploadBtn} />
    </Pressable>
  );
}

export function SpeciesRow({
  speciesId,
  speciesName,
  onChangeId,
  onChangeName,
}: {
  speciesId?: string;
  speciesName?: string;
  onChangeId: (id?: string) => void;
  onChangeName: (name?: string) => void;
}) {
  const colors = useTheme().colors;
  const navigation = useNavigation<any>();
  const [open, setOpen] = useState(false);
  const [custom, setCustom] = useState(!speciesId && !!speciesName);
  const styles = useMemo(
    () => ({
      row: {
        flexDirection: 'row' as const,
        alignItems: 'center' as const,
        gap: spacing.md,
        backgroundColor: colors.surface,
        borderWidth: 1,
        borderColor: colors.border,
        borderRadius: radius.lg,
        padding: spacing.md,
      },
      iconCircle: {
        width: 38,
        height: 38,
        borderRadius: 19,
        backgroundColor: colors.primaryLight,
        alignItems: 'center' as const,
        justifyContent: 'center' as const,
      },
      texts: {
        flex: 1,
      },
      title: {
        fontFamily: fontFamilies.bodyMedium,
        fontSize: 14,
        color: colors.textPrimary,
      },
      sub: {
        marginTop: 2,
        fontFamily: fontFamilies.body,
        fontSize: 12,
        color: colors.textSecondary,
      },
      options: {
        backgroundColor: colors.surface,
        borderWidth: 1,
        borderColor: colors.border,
        borderRadius: radius.lg,
        marginTop: spacing.xs,
        overflow: 'hidden' as const,
        maxHeight: 260,
      },
      option: {
        flexDirection: 'row' as const,
        alignItems: 'center' as const,
        justifyContent: 'space-between' as const,
        paddingHorizontal: spacing.lg,
        paddingVertical: spacing.md,
        borderBottomWidth: StyleSheet.hairlineWidth,
        borderBottomColor: colors.border,
      },
      optionText: {
        fontFamily: fontFamilies.body,
        fontSize: 14,
        color: colors.textPrimary,
      },
      optionScientific: {
        fontFamily: fontFamilies.body,
        fontSize: 12,
        color: colors.textMuted,
      },
      otherOption: {
        flexDirection: 'row' as const,
        alignItems: 'center' as const,
        gap: spacing.sm,
        paddingHorizontal: spacing.lg,
        paddingVertical: spacing.md,
        borderBottomWidth: StyleSheet.hairlineWidth,
        borderBottomColor: colors.border,
      },
      otherText: {
        flex: 1,
        fontFamily: fontFamilies.bodyMedium,
        fontSize: 14,
        color: colors.primary,
      },
      customInput: {
        marginTop: spacing.xs,
        backgroundColor: colors.surface,
        borderWidth: 1,
        borderColor: colors.border,
        borderRadius: radius.lg,
        paddingHorizontal: spacing.lg,
        height: 48,
        fontFamily: fontFamilies.body,
        fontSize: 15,
        color: colors.textPrimary,
      },
      submitLink: {
        marginTop: spacing.sm,
        fontFamily: fontFamilies.body,
        fontSize: 12,
        color: colors.primary,
        textAlign: 'center' as const,
      },
      pressed: {
        opacity: 0.7,
      },
    }),
    [colors],
  );

  const species = speciesId ? getSpeciesById(speciesId) : null;
  const sub = species
    ? `${species.common} (${species.scientific})`
    : custom
      ? speciesName || 'Type your own species'
      : 'Add a species (optional)';

  const pickSpecies = (id: string) => {
    if (id === speciesId) {
      onChangeId(undefined);
    } else {
      onChangeId(id);
      onChangeName(undefined);
    }
    setCustom(false);
    setOpen(false);
  };

  const startCustom = () => {
    setCustom(true);
    onChangeId(undefined);
    setOpen(false);
  };

  return (
    <View>
      <Pressable
        onPress={() => setOpen((o) => !o)}
        style={({ pressed }) => [styles.row, pressed && styles.pressed]}
      >
        <View style={styles.iconCircle}>
          <MaterialCommunityIcons name="tag-outline" size={18} color={colors.primary} />
        </View>
        <View style={styles.texts}>
          <Text style={styles.title}>Species</Text>
          <Text style={styles.sub}>{sub}</Text>
        </View>
        <Feather name="chevron-right" size={18} color={colors.textMuted} />
      </Pressable>

      {open ? (
        <ScrollView style={styles.options} nestedScrollEnabled>
          {speciesCatalog.map((sp) => (
            <Pressable
              key={sp.id}
              onPress={() => pickSpecies(sp.id)}
              style={({ pressed }) => [styles.option, pressed && styles.pressed]}
            >
              <Text style={styles.optionText}>{sp.common}</Text>
              <Text style={styles.optionScientific}>{sp.scientific}</Text>
            </Pressable>
          ))}
          <Pressable
            onPress={startCustom}
            style={({ pressed }) => [styles.otherOption, pressed && styles.pressed]}
          >
            <Feather name="edit-2" size={15} color={colors.primary} />
            <Text style={styles.otherText}>Other — type your own</Text>
            <Feather name="chevron-right" size={16} color={colors.textMuted} />
          </Pressable>
        </ScrollView>
      ) : null}

      {custom && !open ? (
        <TextInput
          style={styles.customInput}
          value={speciesName ?? ''}
          onChangeText={onChangeName}
          placeholder="Name of your species"
          placeholderTextColor={colors.textMuted}
          autoCapitalize="words"
          returnKeyType="done"
        />
      ) : null}

      {open || custom ? (
        <Pressable
          onPress={() => {
            setOpen(false);
            navigation.navigate('SubmitSpecies');
          }}
          style={({ pressed }) => [pressed && styles.pressed]}
        >
          <Text style={styles.submitLink}>
            Can't find your species? Submit it for review
          </Text>
        </Pressable>
      ) : null}
    </View>
  );
}

export function LocationRow({
  value,
  onChange,
}: {
  value: string;
  onChange: (v: string) => void;
}) {
  const colors = useTheme().colors;
  const [open, setOpen] = useState(false);
  const styles = useMemo(
    () => ({
      row: {
        flexDirection: 'row' as const,
        alignItems: 'center' as const,
        gap: spacing.md,
        backgroundColor: colors.surface,
        borderWidth: 1,
        borderColor: colors.border,
        borderRadius: radius.lg,
        padding: spacing.md,
      },
      iconCircle: {
        width: 38,
        height: 38,
        borderRadius: 19,
        backgroundColor: colors.primaryLight,
        alignItems: 'center' as const,
        justifyContent: 'center' as const,
      },
      texts: {
        flex: 1,
      },
      title: {
        fontFamily: fontFamilies.bodyMedium,
        fontSize: 14,
        color: colors.textPrimary,
      },
      sub: {
        marginTop: 2,
        fontFamily: fontFamilies.body,
        fontSize: 12,
        color: colors.textSecondary,
      },
      input: {
        marginTop: spacing.xs,
        backgroundColor: colors.surface,
        borderWidth: 1,
        borderColor: colors.border,
        borderRadius: radius.lg,
        paddingHorizontal: spacing.lg,
        height: 48,
        fontFamily: fontFamilies.body,
        fontSize: 15,
        color: colors.textPrimary,
      },
      pressed: {
        opacity: 0.7,
      },
    }),
    [colors],
  );

  return (
    <View>
      <Pressable
        onPress={() => setOpen((o) => !o)}
        style={({ pressed }) => [styles.row, pressed && styles.pressed]}
      >
        <View style={styles.iconCircle}>
          <Feather name="map-pin" size={18} color={colors.primary} />
        </View>
        <View style={styles.texts}>
          <Text style={styles.title}>Location</Text>
          <Text style={styles.sub}>{value || 'Add location (optional)'}</Text>
        </View>
        <Feather name="chevron-right" size={18} color={colors.textMuted} />
      </Pressable>

      {open ? (
        <TextInput
          style={styles.input}
          value={value}
          onChangeText={onChange}
          placeholder="Add location (optional)"
          placeholderTextColor={colors.textMuted}
          returnKeyType="done"
          onBlur={() => setOpen(false)}
        />
      ) : null}
    </View>
  );
}

export function JournalCheckbox({
  checked,
  onChange,
  hint,
}: {
  checked: boolean;
  onChange: (v: boolean) => void;
  hint?: boolean;
}) {
  const colors = useTheme().colors;
  const styles = useMemo(
    () => ({
      row: {
        flexDirection: 'row' as const,
        alignItems: 'center' as const,
        gap: spacing.sm,
      },
      checkbox: {
        width: 22,
        height: 22,
        borderRadius: 6,
        borderWidth: 1.5,
        borderColor: colors.border,
        alignItems: 'center' as const,
        justifyContent: 'center' as const,
      },
      checkboxChecked: {
        backgroundColor: colors.primary,
        borderColor: colors.primary,
      },
      checkMark: {
        color: colors.onPrimary,
        fontSize: 13,
        lineHeight: 15,
      },
      label: {
        flex: 1,
        fontFamily: fontFamilies.body,
        fontSize: 14,
        color: colors.textPrimary,
      },
      hint: {
        marginTop: 2,
        fontFamily: fontFamilies.body,
        fontSize: 12,
        color: colors.textMuted,
      },
    }),
    [colors],
  );

  return (
    <Pressable
      onPress={() => onChange(!checked)}
      style={styles.row}
      hitSlop={8}
    >
      <View style={[styles.checkbox, checked && styles.checkboxChecked]}>
        {checked ? <Text style={styles.checkMark}>✓</Text> : null}
      </View>
      <View style={{ flex: 1 }}>
        <Text style={styles.label}>Share observation to Journal</Text>
        {hint ? (
          <Text style={styles.hint}>
            This post will also be saved to your personal journal.
          </Text>
        ) : null}
      </View>
    </Pressable>
  );
}
