// CommunityFeed
import { Feather, MaterialCommunityIcons } from '@expo/vector-icons';
import { useNavigation } from '@react-navigation/native';
import { useEffect, useMemo, useRef, useState } from 'react';
import {
  Animated,
  ActivityIndicator,
  Dimensions,
  Easing,
  Image,
  Modal,
  Platform,
  Pressable,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { fetchCommunityFeed } from '../../api/mock/mockApi';
import { AppScreen } from '../../components/app/AppScreen';
import { EmptyState } from '../../components/app/EmptyState';
import { ErrorState } from '../../components/app/ErrorState';
import { PillTabs } from '../../components/app/PillTabs';
import { useIsDesktop } from '../../hooks/useIsDesktop';
import { useTheme } from '../../theme/useTheme';
import { radius, shadows, sizes, spacing } from '../../theme/layout';
import { useRequireAuth } from '../../hooks/useRequireAuth';
import { fontFamilies } from '../../theme/typography';
import { CommunityPost } from '../../types/app';
import { useCitizenStore } from '../../store/citizenStore';
import { usePostsStore } from '../../store/postsStore';
import { useSavedItemsStore } from '../../store/savedItemsStore';

const FEED_TABS = [
  { key: 'foryou', label: 'For you' },
  { key: 'following', label: 'Following' },
  { key: 'yours', label: 'Yours Post' },
];

export default function CommunityFeed() {
  const [posts, setPosts] = useState<CommunityPost[] | null>(null);
  const [tab, setTab] = useState('foryou');
  const [error, setError] = useState(false);
  const [retryTick, setRetryTick] = useState(0);
  const [sheetPostId, setSheetPostId] = useState<string | null>(null);
  const backdrop = useRef(new Animated.Value(0)).current;
  const sheetY = useRef(new Animated.Value(Dimensions.get('window').height)).current;
  const openAnim = useRef<Animated.CompositeAnimation | null>(null);
  const closeAnim = useRef<Animated.CompositeAnimation | null>(null);
  const likedPosts = useCitizenStore((s) => s.likedPosts);
  const toggleLike = useCitizenStore((s) => s.toggleLike);
  const profile = useCitizenStore((s) => s.profile);
  const savedPosts = useSavedItemsStore((s) => s.savedPosts);
  const toggleSavePost = useSavedItemsStore((s) => s.toggleSavePost);
  const userPosts = usePostsStore((s) => s.userPosts);
  const removePost = usePostsStore((s) => s.removePost);
  const requireAuth = useRequireAuth();
  const isDesktop = useIsDesktop();
  const navigation = useNavigation<any>();
  const insets = useSafeAreaInsets();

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
    tabsRow: {
      flexDirection: 'row',
      alignItems: 'center',
      gap: spacing.sm,
    },
    tabsScroll: {
      flex: 1,
    },
    plusBtn: {
      width: 40,
      height: 40,
      borderRadius: radius.md,
      backgroundColor: colors.primary,
      alignItems: 'center',
      justifyContent: 'center',
      ...shadows.button,
    },
    plusPressed: {
      opacity: 0.7,
    },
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
      ...shadows.card,
      ...(isDesktop && { flexGrow: 1, flexBasis: '47%' }),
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
    moreBtn: {
      width: 32,
      height: 32,
      borderRadius: 16,
      alignItems: 'center',
      justifyContent: 'center',
    },
    morePressed: {
      opacity: 0.5,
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
    backdrop: {
      position: 'absolute',
      top: 0,
      left: 0,
      right: 0,
      bottom: 0,
      backgroundColor: 'rgba(3, 20, 3, 0.45)',
    },
    sheet: {
      backgroundColor: colors.surface,
      borderTopLeftRadius: radius.xl,
      borderTopRightRadius: radius.xl,
      padding: spacing.lg,
      paddingBottom: insets.bottom + spacing.lg,
      gap: spacing.md,
      ...shadows.card,
    },
    grabber: {
      alignSelf: 'center',
      width: 44,
      height: 4,
      borderRadius: 2,
      backgroundColor: colors.border,
    },
    deleteBtn: {
      height: sizes.buttonHeight,
      borderRadius: radius.pill,
      backgroundColor: colors.error,
      alignItems: 'center',
      justifyContent: 'center',
    },
    deleteText: {
      fontFamily: fontFamilies.bodySemi,
      fontSize: 16,
      color: '#FFFFFF',
    },
    sheetPressed: {
      opacity: 0.8,
    },
  }), [colors, isDesktop, insets.bottom]);

  const openCreate = () => {
    if (!requireAuth()) return;
    navigation.navigate('CreatePost');
  };

  const openSheet = (id: string) => {
    closeAnim.current?.stop();
    openAnim.current?.stop();
    backdrop.setValue(0);
    sheetY.setValue(Dimensions.get('window').height);
    setSheetPostId(id);
  };

  const closeSheet = (after?: () => void) => {
    openAnim.current?.stop();
    backdrop.setValue(0);
    const anim = Animated.timing(sheetY, {
      toValue: Dimensions.get('window').height,
      duration: 200,
      easing: Easing.in(Easing.cubic),
      useNativeDriver: Platform.OS !== 'web',
    });
    closeAnim.current = anim;
    anim.start(({ finished }) => {
      if (!finished) return;
      setSheetPostId(null);
      after?.();
    });
  };

  useEffect(() => {
    if (!sheetPostId) return;
    const anim = Animated.sequence([
      Animated.timing(backdrop, {
        toValue: 1,
        duration: 120,
        useNativeDriver: Platform.OS !== 'web',
      }),
      Animated.timing(sheetY, {
        toValue: 0,
        duration: 250,
        easing: Easing.out(Easing.cubic),
        useNativeDriver: Platform.OS !== 'web',
      }),
      Animated.timing(backdrop, {
        toValue: 0,
        duration: 180,
        useNativeDriver: Platform.OS !== 'web',
      }),
    ]);
    openAnim.current = anim;
    anim.start();
    return () => anim.stop();
  }, [sheetPostId]);

  const mockVisible = tab === 'following' ? (posts ?? []).slice(0, 1) : posts;
  const visible: CommunityPost[] | null =
    tab === 'yours' ? userPosts : mockVisible ? [...userPosts, ...mockVisible] : null;

  const sheetPost = userPosts.find((p) => p.id === sheetPostId) ?? null;

  const renderPost = (post: CommunityPost) => {
    const liked = !!likedPosts[post.id];
    const saved = !!savedPosts[post.id];
    return (
      <View key={post.id} style={styles.card}>
        <View style={styles.head}>
          {post.mine ? (
            <Image
              source={profile.avatarUri ? { uri: profile.avatarUri } : profile.avatar}
              style={styles.avatar}
            />
          ) : (
            <View style={styles.avatar}>
              <Text style={styles.avatarText}>{post.initials}</Text>
            </View>
          )}
          <View style={styles.headTexts}>
            <Text style={styles.author}>{post.author}</Text>
            <Text style={styles.time}>{post.timeAgo}</Text>
          </View>
          {post.mine ? (
            <Pressable
              onPress={() => openSheet(post.id)}
              hitSlop={8}
              style={({ pressed }) => [styles.moreBtn, pressed && styles.morePressed]}
              accessibilityLabel="Post options"
            >
              <Feather name="more-horizontal" size={18} color={colors.textMuted} />
            </Pressable>
          ) : null}
        </View>

        <Text style={styles.text}>{post.text}</Text>

        {post.image ? (
          <Image source={post.image} style={styles.image} resizeMode="cover" />
        ) : null}

        <View style={styles.footer}>
          <Pressable
            onPress={() => {
              if (!requireAuth()) return;
              toggleLike(post.id);
            }}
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
            onPress={() => {
              if (!requireAuth()) return;
              toggleSavePost(post.id);
            }}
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
  };

  return (
    <AppScreen title="Community">
      <View style={styles.tabsRow}>
        <View style={styles.tabsScroll}>
          <PillTabs items={FEED_TABS} value={tab} onChange={setTab} />
        </View>
        <Pressable
          onPress={openCreate}
          style={({ pressed }) => [styles.plusBtn, pressed && styles.plusPressed]}
          accessibilityLabel="Create post"
        >
          <Feather name="plus" size={22} color={colors.onPrimary} />
        </Pressable>
      </View>

      {error && tab !== 'yours' ? (
        <ErrorState onRetry={() => setRetryTick((t) => t + 1)} />
      ) : !visible ? (
        <ActivityIndicator
          color={colors.primary}
          style={{ marginTop: spacing.xxl }}
        />
      ) : visible.length === 0 ? (
        tab === 'yours' ? (
          <EmptyState
            icon="edit"
            title="No posts yet"
            message="Share your nature discovery with the community."
            actionLabel="Create Post"
            onAction={openCreate}
          />
        ) : (
          <EmptyState
            icon="users"
            title="No posts here yet"
            message="When people share observations, they'll show up here."
          />
        )
      ) : (
        <View style={styles.list}>{visible.map(renderPost)}</View>
      )}

      <Modal
        visible={!!sheetPost}
        transparent
        animationType="none"
        onRequestClose={() => closeSheet()}
      >
        <Animated.View style={[styles.backdrop, { opacity: backdrop }]}>
          <Pressable
            style={StyleSheet.absoluteFill}
            onPress={() => closeSheet()}
            accessibilityLabel="Close"
          />
        </Animated.View>
        <View style={{ flex: 1 }} pointerEvents="box-none">
          <View style={{ flex: 1, justifyContent: 'flex-end' }}>
            <Animated.View
              style={[styles.sheet, { transform: [{ translateY: sheetY }] }]}
            >
              <View style={styles.grabber} />
              <Pressable
                onPress={() => {
                  const id = sheetPost?.id;
                  closeSheet(() => {
                    if (id) navigation.navigate('EditPost', { postId: id });
                  });
                }}
                style={({ pressed }) => [pressed && styles.sheetPressed]}
              >
                <View
                  style={[
                    styles.deleteBtn,
                    { backgroundColor: colors.primary },
                  ]}
                >
                  <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm }}>
                    <Text style={styles.deleteText}>Edit</Text>
                    <Feather name="arrow-right" size={18} color={colors.onPrimary} />
                  </View>
                </View>
              </Pressable>
              <Pressable
                onPress={() => {
                  const id = sheetPost?.id;
                  closeSheet(() => {
                    if (id) removePost(id);
                  });
                }}
                style={({ pressed }) => [pressed && styles.sheetPressed]}
              >
                <View style={styles.deleteBtn}>
                  <Text style={styles.deleteText}>Delete</Text>
                </View>
              </Pressable>
            </Animated.View>
          </View>
        </View>
      </Modal>
    </AppScreen>
  );
}
