// CreatePost
import { useNavigation } from '@react-navigation/native';
import { useMemo, useState } from 'react';
import { Image, StyleSheet, Text, View } from 'react-native';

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

  const publish = () => {
    if (!canPublish) return;
    const customName = speciesName?.trim() || undefined;
    const post: CommunityPost = {
      id: `post-${Date.now()}`,
      author: profile.name,
      initials: initialsOf(profile.name),
      timeAgo: 'Just now',
      text: text.trim(),
      image: imageUri ? { uri: imageUri } : undefined,
      likes: 0,
      comments: 0,
      tag: speciesId ? getSpeciesById(speciesId).common : customName,
      mine: true,
      speciesId,
      speciesName: speciesId ? undefined : customName,
      location: location.trim() || undefined,
      shareToJournal,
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
        photos: imageUri ? [{ uri: imageUri }] : [],
      });
    }
    navigation.goBack();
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

        <Button
          label="Publish Post"
          onPress={publish}
          disabled={!canPublish}
          style={styles.submit}
        />
      </View>
    </AppScreen>
  );
}
