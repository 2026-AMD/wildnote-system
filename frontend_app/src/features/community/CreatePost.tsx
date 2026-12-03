// CreatePost
import { useNavigation } from '@react-navigation/native';
import { useMemo, useState } from 'react';
import { Alert, Image, StyleSheet, Text, View } from 'react-native';

import { AppScreen } from '../../components/app/AppScreen';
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
import { radius, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';
import { getSpeciesById } from '../../api/mock/mockData';
import { CommunityPost } from '../../types/app';
import { formatObservationDate } from '../../utils/dates';
import { submitCommunityPost } from '../../api/mock/mockApi';

function initialsOf(name: string): string {
  return name
    .split(' ')
    .map((w) => w[0])
    .join('')
    .slice(0, 2)
    .toUpperCase();
}

export default function CreatePost() {
  const navigation = useNavigation<any>();
  const profile = useCitizenStore((s) => s.profile);
  const addPost = usePostsStore((s) => s.addPost);
  const addJournalEntry = useCitizenStore((s) => s.addJournalEntry);

  const [text, setText] = useState('');
  const [imageUri, setImageUri] = useState<string | null>(null);
  const [speciesId, setSpeciesId] = useState<string | undefined>(undefined);
  const [speciesName, setSpeciesName] = useState<string | undefined>(undefined);
  const [location, setLocation] = useState('');
  const [shareToJournal, setShareToJournal] = useState(true);
  const [saving, setSaving] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);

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
    submit: {
      marginTop: spacing.sm,
    },
  }), [colors]);

  const canPublish = text.trim().length > 0;

  const publish = async () => {
    if (!canPublish || saving) return;
    setSaving(true);
    setSubmitError(null);
    try {
      const result = await submitCommunityPost(text, imageUri ?? undefined);
      const customName = speciesName?.trim() || undefined;
      const resolvedImageUri = result.imageUrl ?? (imageUri && !result.imageError ? imageUri : null);
      const post: CommunityPost = {
        id: result.id,
        author: profile.name,
        initials: initialsOf(profile.name),
        timeAgo: 'Just now',
        text: text.trim(),
        image: resolvedImageUri ? { uri: resolvedImageUri } : undefined,
        likes: 0,
        comments: 0,
        tag: speciesId ? getSpeciesById(speciesId).common : customName,
        mine: true,
        speciesId,
        speciesName: speciesId ? undefined : customName,
        location: location.trim() || undefined,
        shareToJournal,
        moderationStatus: 'pending',
      };
      addPost(post);
      if (shareToJournal && (speciesId || customName)) {
        const now = new Date();
        addJournalEntry({
          id: `jr-${Date.now()}`,
          speciesId,
          speciesName: speciesId ? undefined : customName,
          date: formatObservationDate(now),
          createdAt: now.toISOString(),
          location:
            location.trim() ||
            (speciesId ? getSpeciesById(speciesId).locationText : 'Unknown location'),
          notes: post.text,
          photos: resolvedImageUri ? [{ uri: resolvedImageUri }] : [],
        });
      }
      if (result.imageError) Alert.alert('Post submitted for review', result.imageError);
      navigation.goBack();
    } catch (error) {
      setSubmitError(error instanceof Error ? error.message : 'Could not submit your post.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <AppScreen title="Create Post" showBell={false}>
      <View style={styles.form}>
        <View style={styles.userRow}>
          <Image
            source={profile.avatarUri ? { uri: profile.avatarUri } : profile.avatar}
            style={styles.avatar}
          />
          <View>
            <Text style={styles.userName}>{profile.name}</Text>
            <Text style={styles.userSub}>Posting to Community</Text>
          </View>
        </View>

        <PostCaptionBox value={text} onChange={setText} />

        <PostMediaPicker
          uri={imageUri}
          onPick={setImageUri}
          onRemove={() => setImageUri(null)}
        />

        <SpeciesRow
          speciesId={speciesId}
          speciesName={speciesName}
          onChangeId={setSpeciesId}
          onChangeName={setSpeciesName}
        />
        <LocationRow value={location} onChange={setLocation} />

        <JournalCheckbox checked={shareToJournal} onChange={setShareToJournal} />

        {submitError ? (
          <Text style={{ color: colors.error, fontFamily: fontFamilies.body, fontSize: 13 }}>
            {submitError}
          </Text>
        ) : null}

        <Button
          label="Publish Post"
          onPress={() => void publish()}
          loading={saving}
          disabled={!canPublish}
          style={styles.submit}
        />
      </View>
    </AppScreen>
  );
}
