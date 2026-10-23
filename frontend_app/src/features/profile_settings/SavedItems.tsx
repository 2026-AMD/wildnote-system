// SavedItems
import { Feather } from '@expo/vector-icons';
import { useEffect, useMemo, useState } from 'react';
import {
  ActivityIndicator,
  Image,
  Pressable,
  StyleSheet,
  Text,
  View,
} from 'react-native';

import { fetchCommunityFeed } from '../../api/mock/mockApi';
import { getSpeciesById } from '../../api/mock/mockData';
import { AppScreen } from '../../components/app/AppScreen';
import { EmptyState } from '../../components/app/EmptyState';
import { ErrorState } from '../../components/app/ErrorState';
import { ListRowCard } from '../../components/app/ListRowCard';
import { PillTabs } from '../../components/app/PillTabs';
import { useIsDesktop } from '../../hooks/useIsDesktop';
import { ProfileStackScreenProps } from '../../navigation/types';
import { useSavedItemsStore } from '../../store/savedItemsStore';
import { useTheme } from '../../theme/useTheme';
import { radius, shadows, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';
import { CommunityPost } from '../../types/app';

const TABS = [
  { key: 'posts', label: 'Posts' },
  { key: 'scans', label: 'Scans' },
];

export default function SavedItems({
  navigation,
}: ProfileStackScreenProps<'SavedItems'>) {
  const [tab, setTab] = useState('posts');
  const savedPosts = useSavedItemsStore((s) => s.savedPosts);
  const savedScans = useSavedItemsStore((s) => s.savedScans);
  const toggleSavePost = useSavedItemsStore((s) => s.toggleSavePost);

  const [allPosts, setAllPosts] = useState<CommunityPost[] | null>(null);
  const [error, setError] = useState(false);
  const [retryTick, setRetryTick] = useState(0);

  useEffect(() => {
    let alive = true;
    setAllPosts(null);
    setError(false);
    fetchCommunityFeed()
      .then((d) => {
        if (alive) setAllPosts(d);
      })
      .catch(() => {
        if (alive) setError(true);
      });
    return () => {
      alive = false;
    };
  }, [retryTick]);

  const colors = useTheme().colors;
  const isDesktop = useIsDesktop();
  const styles = useMemo(
    () =>
      StyleSheet.create({
        list: {
          gap: spacing.md,
          marginTop: spacing.md,
          ...(isDesktop && { flexDirection: 'row', flexWrap: 'wrap' }),
        },
        card: {
          backgroundColor: colors.surface,
          borderRadius: radius.xl,
          borderWidth: 1,
          borderColor: colors.border,
          padding: spacing.md,
          ...(isDesktop && { flexGrow: 1, flexBasis: '47%' }),
          ...shadows.card,
        },
        cell: {
          ...(isDesktop && { flexGrow: 1, flexBasis: '47%' }),
        },
        head: {
          flexDirection: 'row',
          alignItems: 'center',
          gap: spacing.sm,
        },
        avatar: {
          width: 36,
          height: 36,
          borderRadius: 18,
          backgroundColor: colors.primaryLight,
          alignItems: 'center',
          justifyContent: 'center',
        },
        avatarText: {
          fontFamily: fontFamilies.bodySemi,
          fontSize: 13,
          color: colors.primary,
        },
        author: {
          flex: 1,
          fontFamily: fontFamilies.bodySemi,
          fontSize: 14,
          color: colors.textPrimary,
        },
        text: {
          fontFamily: fontFamilies.body,
          fontSize: 14,
          lineHeight: 21,
          color: colors.textPrimary,
          marginTop: spacing.sm,
        },
        postImage: {
          width: '100%',
          aspectRatio: 376 / 241,
          borderRadius: radius.lg,
          marginTop: spacing.sm,
          backgroundColor: colors.skeleton,
        },
        unsave: {
          flexDirection: 'row',
          alignItems: 'center',
          gap: 6,
          alignSelf: 'flex-start',
          marginTop: spacing.md,
        },
        unsaveText: {
          fontFamily: fontFamilies.bodyMedium,
          fontSize: 13,
          color: colors.primary,
        },
        loading: {
          marginTop: spacing.xxl,
        },
      }),
    [colors, isDesktop],
  );

  const posts = useMemo(() => {
    if (!allPosts) return null;
    return allPosts.filter((p) => savedPosts[p.id]);
  }, [allPosts, savedPosts]);

  const scans = useMemo(
    () =>
      Object.values(savedScans).sort((a, b) =>
        b.savedAt.localeCompare(a.savedAt),
      ),
    [savedScans],
  );

  return (
    <AppScreen title="Saved Items">
      <PillTabs items={TABS} value={tab} onChange={setTab} />

      {tab === 'posts' ? (
        error ? (
          <ErrorState onRetry={() => setRetryTick((t) => t + 1)} />
        ) : !posts ? (
          <ActivityIndicator color={colors.primary} style={styles.loading} />
        ) : posts.length === 0 ? (
          <EmptyState
            icon="bookmark"
            title="No saved posts yet"
            message="Tap Save on a community post and it will show up here."
          />
        ) : (
          <View style={styles.list}>
            {posts.map((post) => (
              <View key={post.id} style={styles.card}>
                <View style={styles.head}>
                  <View style={styles.avatar}>
                    <Text style={styles.avatarText}>{post.initials}</Text>
                  </View>
                  <Text style={styles.author}>{post.author}</Text>
                </View>
                <Text style={styles.text}>{post.text}</Text>
                {post.image ? (
                  <Image source={post.image} style={styles.postImage} resizeMode="cover" />
                ) : null}
                <Pressable
                  onPress={() => toggleSavePost(post.id)}
                  style={({ pressed }) => [
                    styles.unsave,
                    pressed && { opacity: 0.6 },
                  ]}
                  hitSlop={6}
                >
                  <Feather name="bookmark" size={16} color={colors.primary} />
                  <Text style={styles.unsaveText}>Saved</Text>
                </Pressable>
              </View>
            ))}
          </View>
        )
      ) : scans.length === 0 ? (
        <EmptyState
          icon="maximize"
          title="No saved scans yet"
          message="Tap Save result on an identification screen and it will show up here."
        />
      ) : (
        <View style={styles.list}>
          {scans.map((scan) => {
            const species = getSpeciesById(scan.speciesId);
            const image = scan.imageUri
              ? { uri: scan.imageUri }
              : species?.image;
            return (
              <View key={scan.speciesId} style={styles.cell}>
                <ListRowCard
                  image={image}
                  title={scan.common}
                  subtitle={scan.scientific}
                  meta={`${scan.confidence}% confidence`}
                  onPress={() =>
                    navigation.navigate('Explore', {
                      screen: 'SpeciesDetail',
                      params: { speciesId: scan.speciesId },
                    } as never)
                  }
                />
              </View>
            );
          })}
        </View>
      )}
    </AppScreen>
  );
}
