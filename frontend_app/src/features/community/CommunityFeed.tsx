// CommunityFeed — bảng tin cộng đồng, khớp thiết kế
import { Feather, MaterialCommunityIcons } from '@expo/vector-icons';
import { useEffect, useMemo, useState } from 'react';
import { ActivityIndicator, Image, Pressable, StyleSheet, Text, View } from 'react-native';

import { fetchCommunityFeed } from '../../api/mock/mockApi';
import { AppScreen } from '../../components/app/AppScreen';
import { EmptyState } from '../../components/app/EmptyState';
import { ErrorState } from '../../components/app/ErrorState';
import { PillTabs } from '../../components/app/PillTabs';
import { useTheme } from '../../theme/useTheme';
import { radius, shadows, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';
import { CommunityPost } from '../../types/app';
import { useCitizenStore } from '../../store/citizenStore';
import { useSavedItemsStore } from '../../store/savedItemsStore';

const FEED_TABS = [
  { key: 'foryou', label: 'For you' },
  { key: 'following', label: 'Following' },
];

export default function CommunityFeed() {
  const [posts, setPosts] = useState<CommunityPost[] | null>(null);
  const [tab, setTab] = useState('foryou');
  const [error, setError] = useState(false);
  const [retryTick, setRetryTick] = useState(0);
  const likedPosts = useCitizenStore((s) => s.likedPosts);
  const toggleLike = useCitizenStore((s) => s.toggleLike);
  const savedPosts = useSavedItemsStore((s) => s.savedPosts);
  const toggleSavePost = useSavedItemsStore((s) => s.toggleSavePost);

  useEffect(() => {
    let alive = true;
    setPosts(null);
    setError(false);
    fetchCommunityFeed()
      .then((d) => {
        if (alive) setPosts(d);
      })
      .catch(() => {
        if (alive) setError(true);
      });
    return () => {
      alive = false;
    };
  }, [retryTick]);

  const colors = useTheme().colors;
  const styles = useMemo(() => StyleSheet.create({
    list: {
      gap: spacing.md,
      marginTop: spacing.md,
    },
    card: {
      backgroundColor: colors.surface,
      borderRadius: radius.xl,
      borderWidth: 1,
      borderColor: colors.border,
      padding: spacing.md,
      ...shadows.card,
    },
    head: {
      flexDirection: 'row',
      alignItems: 'center',
      gap: spacing.sm,
    },
    avatar: {
      width: 40,
      height: 40,
      borderRadius: 20,
      backgroundColor: colors.primaryLight,
      alignItems: 'center',
      justifyContent: 'center',
    },
    avatarText: {
      fontFamily: fontFamilies.bodySemi,
      fontSize: 14,
      color: colors.primary,
    },
    headTexts: {
      flex: 1,
    },
    author: {
      fontFamily: fontFamilies.bodySemi,
      fontSize: 14,
      color: colors.textPrimary,
    },
    time: {
      fontFamily: fontFamilies.body,
      fontSize: 11,
      color: colors.textMuted,
    },
    text: {
      fontFamily: fontFamilies.body,
      fontSize: 14,
      lineHeight: 21,
      color: colors.textPrimary,
      marginTop: spacing.sm,
    },
    image: {
      width: '100%',
      aspectRatio: 376 / 241,
      borderRadius: radius.lg,
      marginTop: spacing.sm,
      backgroundColor: colors.skeleton,
    },
    footer: {
      flexDirection: 'row',
      alignItems: 'center',
      gap: spacing.lg,
      marginTop: spacing.md,
    },
    action: {
      flexDirection: 'row',
      alignItems: 'center',
      gap: 6,
    },
    actionPressed: {
      opacity: 0.6,
    },
    actionText: {
      fontFamily: fontFamilies.bodyMedium,
      fontSize: 13,
      color: colors.textSecondary,
    },
    tag: {
      marginLeft: 'auto',
      flexDirection: 'row',
      alignItems: 'center',
      gap: 4,
      backgroundColor: colors.primaryLight,
      borderRadius: radius.pill,
      paddingHorizontal: spacing.sm,
      paddingVertical: 4,
    },
    tagText: {
      fontFamily: fontFamilies.bodyMedium,
      fontSize: 11,
      color: colors.primary,
    },
  }), [colors]);

  const visible = tab === 'following' ? (posts ?? []).slice(0, 1) : posts;

  return (
    <AppScreen title="Community">
      <PillTabs items={FEED_TABS} value={tab} onChange={setTab} />

      {error ? (
        <ErrorState onRetry={() => setRetryTick((t) => t + 1)} />
      ) : !visible ? (
        <ActivityIndicator
          color={colors.primary}
          style={{ marginTop: spacing.xxl }}
        />
      ) : (
        <View style={styles.list}>
          {visible.length === 0 ? (
            <EmptyState
              icon="users"
              title="No posts here yet"
              message="When people share observations, they'll show up here."
            />
          ) : null}
          {visible.map((post) => {
            const liked = !!likedPosts[post.id];
            const saved = !!savedPosts[post.id];
            return (
              <View key={post.id} style={styles.card}>
                <View style={styles.head}>
                  <View style={styles.avatar}>
                    <Text style={styles.avatarText}>{post.initials}</Text>
                  </View>
                  <View style={styles.headTexts}>
                    <Text style={styles.author}>{post.author}</Text>
                    <Text style={styles.time}>{post.timeAgo}</Text>
                  </View>
                </View>

                <Text style={styles.text}>{post.text}</Text>

                {post.image ? (
                  <Image source={post.image} style={styles.image} resizeMode="cover" />
                ) : null}

                <View style={styles.footer}>
                  <Pressable
                    onPress={() => toggleLike(post.id)}
                    style={({ pressed }) => [styles.action, pressed && styles.actionPressed]}
                    hitSlop={6}
                  >
                    <Feather
                      name="heart"
                      size={17}
                      color={liked ? colors.error : colors.textMuted}
                    />
                    <Text style={styles.actionText}>{post.likes + (liked ? 1 : 0)}</Text>
                  </Pressable>

                  <View style={styles.action}>
                    <Feather name="message-circle" size={17} color={colors.textMuted} />
                    <Text style={styles.actionText}>{post.comments}</Text>
                  </View>

                  <Pressable
                    onPress={() => toggleSavePost(post.id)}
                    style={({ pressed }) => [styles.action, pressed && styles.actionPressed]}
                    hitSlop={6}
                    accessibilityLabel={saved ? 'Saved' : 'Save post'}
                  >
                    <Feather
                      name="bookmark"
                      size={17}
                      color={saved ? colors.primary : colors.textMuted}
                    />
                    <Text style={styles.actionText}>{saved ? 'Saved' : 'Save'}</Text>
                  </Pressable>

                  {post.tag ? (
                    <View style={styles.tag}>
                      <MaterialCommunityIcons name="leaf" size={13} color={colors.primary} />
                      <Text style={styles.tagText}>{post.tag}</Text>
                    </View>
                  ) : null}
                </View>
              </View>
            );
          })}
        </View>
      )}
    </AppScreen>
  );
}
