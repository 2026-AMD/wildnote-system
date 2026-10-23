// EditPost
import { Feather } from '@expo/vector-icons';
import { useNavigation, useRoute } from '@react-navigation/native';
import { useMemo, useState } from 'react';
import { Image, Pressable, StyleSheet, Text, View } from 'react-native';

import { getSpeciesById } from '../../api/mock/mockData';
import { AppScreen } from '../../components/app/AppScreen';
import { EmptyState } from '../../components/app/EmptyState';
import {
  JournalCheckbox,
  LocationRow,
  PostCaptionBox,
  PostMediaPicker,
  SpeciesRow,
} from '../../components/app/PostFormParts';
import { Button } from '../../components/common/Button';
import { usePostsStore } from '../../store/postsStore';
import { useCitizenStore } from '../../store/citizenStore';
import { useTheme } from '../../theme/useTheme';
import { spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';

export default function EditPost() {
  const navigation = useNavigation<any>();
  const route = useRoute();
  const postId = (route.params as { postId?: string } | undefined)?.postId;

  const profile = useCitizenStore((s) => s.profile);
  const post = usePostsStore((s) => s.userPosts.find((p) => p.id === postId));
  const updatePost = usePostsStore((s) => s.updatePost);
  const removePost = usePostsStore((s) => s.removePost);

  const initialImageUri =
    post?.image && typeof post.image === 'object' && 'uri' in post.image
      ? (post.image as { uri?: string }).uri ?? null
      : null;

  const [text, setText] = useState(post?.text ?? '');
  const [imageUri, setImageUri] = useState<string | null>(initialImageUri);
  const [speciesId, setSpeciesId] = useState<string | undefined>(post?.speciesId);
  const [speciesName, setSpeciesName] = useState<string | undefined>(post?.speciesName);
  const [location, setLocation] = useState(post?.location ?? '');
  const [shareToJournal, setShareToJournal] = useState(post?.shareToJournal ?? true);

  const colors = useTheme().colors;
  const styles = useMemo(() => StyleSheet.create({
    form: {
      width: '100%',
      maxWidth: 680,
      alignSelf: 'center',
      gap: spacing.lg,
    },
    userRow: {
      flexDirection: 'row',
      alignItems: 'center',
      gap: spacing.md,
    },
    avatar: {
      width: 44,
      height: 44,
      borderRadius: 22,
      backgroundColor: colors.primaryLight,
    },
    userName: {
      fontFamily: fontFamilies.bodySemi,
      fontSize: 15,
      color: colors.textPrimary,
    },
    userSub: {
      marginTop: 2,
      fontFamily: fontFamilies.body,
      fontSize: 12,
      color: colors.textMuted,
    },
    trash: {
      width: 40,
      height: 40,
      borderRadius: 20,
      alignItems: 'center',
      justifyContent: 'center',
    },
    pressed: {
      opacity: 0.5,
    },
    submit: {
      marginTop: spacing.sm,
    },
    cancel: {
      marginTop: spacing.xs,
    },
  }), [colors]);

  if (!post) {
    return (
      <AppScreen title="Edit Post" showBell={false}>
        <EmptyState icon="edit" title="Post not found" message="This post may have been deleted." />
      </AppScreen>
    );
  }

  const canSave = text.trim().length > 0;

  const save = () => {
    if (!canSave) return;
    const customName = speciesName?.trim() || undefined;
    updatePost(post.id, {
      text: text.trim(),
      image: imageUri ? { uri: imageUri } : undefined,
      speciesId,
      speciesName: speciesId ? undefined : customName,
      tag: speciesId ? getSpeciesById(speciesId).common : customName,
      location: location.trim() || undefined,
      shareToJournal,
    });
    navigation.goBack();
  };

  const confirmDelete = () => {
    removePost(post.id);
    navigation.goBack();
  };

  return (
    <AppScreen
      title="Edit Post"
      showBell={false}
      headerRight={
        <Pressable
          onPress={confirmDelete}
          hitSlop={12}
          style={({ pressed }) => [styles.trash, pressed && styles.pressed]}
          accessibilityLabel="Delete post"
        >
          <Feather name="trash-2" size={20} color={colors.error} />
        </Pressable>
      }
    >
      <View style={styles.form}>
        <View style={styles.userRow}>
          <Image
            source={profile.avatarUri ? { uri: profile.avatarUri } : profile.avatar}
            style={styles.avatar}
          />
          <View>
            <Text style={styles.userName}>{post.author}</Text>
            <Text style={styles.userSub}>Posted {post.timeAgo.toLowerCase()}</Text>
          </View>
        </View>

        <PostMediaPicker
          uri={imageUri}
          onPick={setImageUri}
          onRemove={() => setImageUri(null)}
        />

        <PostCaptionBox label="Caption" value={text} onChange={setText} />

        <SpeciesRow
          speciesId={speciesId}
          speciesName={speciesName}
          onChangeId={setSpeciesId}
          onChangeName={setSpeciesName}
        />
        <LocationRow value={location} onChange={setLocation} />

        <JournalCheckbox checked={shareToJournal} onChange={setShareToJournal} hint />

        <Button
          label="Save Changes"
          onPress={save}
          disabled={!canSave}
          style={styles.submit}
        />
        <Button
          label="Cancel"
          variant="text"
          onPress={() => navigation.goBack()}
          style={styles.cancel}
        />
      </View>
    </AppScreen>
  );
}
