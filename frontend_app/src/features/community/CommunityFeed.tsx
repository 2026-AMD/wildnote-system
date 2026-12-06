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
  TextInput,
  View,
} from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import {
  ContentReportReason,
  createContentReportApi,
  createPostCommentApi,
  deletePostCommentApi,
  fetchCommunityFeed,
  fetchPostCommentsApi,
  updatePostCommentApi,
} from '../../api/mock/mockApi';
import { AppScreen } from '../../components/app/AppScreen';
import { EmptyState } from '../../components/app/EmptyState';
import { ErrorState } from '../../components/app/ErrorState';
import { PillTabs } from '../../components/app/PillTabs';
import { useIsDesktop } from '../../hooks/useIsDesktop';
import { useTheme } from '../../theme/useTheme';
import { radius, shadows, sizes, spacing } from '../../theme/layout';
import { useRequireAuth } from '../../hooks/useRequireAuth';
import { fontFamilies } from '../../theme/typography';
import { getItem, setItem } from '../../storage/persist';
import { CommunityPost } from '../../types/app';
import { useAuthStore } from '../../store/authStore';
import { useCitizenStore } from '../../store/citizenStore';
import { usePostsStore } from '../../store/postsStore';
import { useSavedItemsStore } from '../../store/savedItemsStore';

const FEED_TABS = [
  { key: 'foryou', label: 'For you' },
  { key: 'likes', label: 'Likes' },
  { key: 'comments', label: 'Comments' },
  { key: 'saved', label: 'Saved Post' },
  { key: 'yours', label: 'Your Post' },
];

const REPORT_REASONS: { code: ContentReportReason; label: string }[] = [
  { code: 'spam', label: 'Spam or misleading' },
  { code: 'inappropriate_content', label: 'Inappropriate content' },
  { code: 'harassment', label: 'Harassment or abuse' },
  { code: 'misinformation', label: 'Incorrect species info' },
  { code: 'other', label: 'Other' },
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

  const authUser = useAuthStore((s) => s.user);
  const currentUserName = authUser?.displayName?.trim() || profile.name || 'You';

  const [commentedPostIds, setCommentedPostIds] = useState<Record<string, boolean>>({});
  const [commentModalVisible, setCommentModalVisible] = useState(false);
  const [commentTargetPostId, setCommentTargetPostId] = useState<string | null>(null);
  const [commentInput, setCommentInput] = useState('');
  const [editingCommentId, setEditingCommentId] = useState<string | null>(null);
  const [reportTarget, setReportTarget] = useState<{
    subjectType: 'post' | 'comment';
    subjectId: string;
    preview: string;
  } | null>(null);
  const [reportReason, setReportReason] = useState<ContentReportReason>('inappropriate_content');
  const [reportDetails, setReportDetails] = useState('');
  const [reportSubmitting, setReportSubmitting] = useState(false);
  const [reportError, setReportError] = useState<string | null>(null);
  const [reportSuccess, setReportSuccess] = useState(false);

  const [commentsByPost, setCommentsByPost] = useState<
    Record<
      string,
      Array<{
        id: string;
        postId: string;
        author: string;
        text: string;
        createdAt: string;
        mine: boolean;
        status?: string;
        moderationReason?: string | null;
      }>
    >
  >({
    'p-1': [
      { id: 'c-seed-1', postId: 'p-1', author: 'Minh Chau', text: 'The lotus blossoms look so peaceful and vibrant!', createdAt: '2h ago', mine: false },
    ],
    'p-2': [
      { id: 'c-seed-2', postId: 'p-2', author: 'Thao Nguyen', text: 'Such bright, vivid colors!', createdAt: '5h ago', mine: false },
    ],
  });

  useEffect(() => {
    getItem('wildnote.commented_posts').then((raw) => {
      if (raw) {
        try {
          setCommentedPostIds(JSON.parse(raw));
        } catch {}
      }
    });
    getItem('wildnote.post_comments_map').then((raw) => {
      if (raw) {
        try {
          const parsed = JSON.parse(raw);
          if (parsed && typeof parsed === 'object') {
            setCommentsByPost((prev) => ({ ...prev, ...parsed }));
          }
        } catch {}
      }
    });
  }, []);

  useEffect(() => {
    let alive = true;
    setPosts(null);
    setError(false);

    const loadFeedAndComments = (isInitial: boolean) => {
      fetchCommunityFeed()
        .then((d) => {
          if (!alive) return;
          setPosts(d);
          for (const p of d) {
            if (/^[0-9a-f]{8}-[0-9a-f]{4}-/i.test(p.id)) {
              void fetchPostCommentsApi(p.id).then((remote) => {
                if (!alive || !remote) return;
                const mapped = remote.map((rc) => ({
                  id: rc.id,
                  postId: p.id,
                  author: rc.authorDisplayName || 'Citizen',
                  text: rc.body,
                  createdAt: rc.createdAt ? new Date(rc.createdAt).toLocaleDateString() : 'Recent',
                  mine: !!authUser?.id && rc.authorUserId === authUser.id,
                  status: rc.status,
                  moderationReason: rc.moderationReason ?? null,
                }));
                setCommentsByPost((prev) => {
                  const updated = { ...prev, [p.id]: mapped };
                  setItem('wildnote.post_comments_map', JSON.stringify(updated)).catch(() => {});
                  return updated;
                });
              });
            }
          }
        })
        .catch(() => {
          if (alive && isInitial) setError(true);
        });
    };

    loadFeedAndComments(true);
    const interval = setInterval(() => loadFeedAndComments(false), 10000);
    return () => {
      alive = false;
      clearInterval(interval);
    };
  }, [retryTick, authUser?.id]);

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
    commentsPreviewBox: {
      marginTop: spacing.sm,
      backgroundColor: colors.accentSoft,
      borderRadius: radius.md,
      padding: spacing.sm,
      gap: 3,
    },
    commentLine: {
      flexDirection: 'row',
      flexWrap: 'wrap',
    },
    commentAuthor: {
      fontFamily: fontFamilies.bodySemi,
      fontSize: 12,
      color: colors.textPrimary,
    },
    commentText: {
      fontFamily: fontFamilies.body,
      fontSize: 12,
      color: colors.textSecondary,
    },
    viewMoreComments: {
      fontFamily: fontFamilies.bodyMedium,
      fontSize: 11,
      color: colors.primary,
      marginTop: 2,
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

  const allPosts = useMemo(() => {
    const serverPosts = posts ?? [];
    const localById = new Map(userPosts.map((p) => [p.id, p]));
    const mergedServer = serverPosts.map((sp) => {
      const local = localById.get(sp.id);
      if (!local) return sp;
      return {
        ...local,
        ...sp,
        image: sp.image ?? local.image,
        mine: true,
        tag: local.tag,
        speciesId: local.speciesId,
        speciesName: local.speciesName,
        location: local.location,
        shareToJournal: local.shareToJournal,
      };
    });
    const serverIds = new Set(serverPosts.map((p) => p.id));
    const localOnly = userPosts.filter((p) => !serverIds.has(p.id));
    return [...localOnly, ...mergedServer];
  }, [userPosts, posts]);

  const visible: CommunityPost[] | null = useMemo(() => {
    if (!posts && userPosts.length === 0) return null;
    if (tab === 'yours') return userPosts;
    if (tab === 'likes') return allPosts.filter((p) => !!likedPosts[p.id]);
    if (tab === 'comments') {
      return allPosts.filter((p) =>
        Object.prototype.hasOwnProperty.call(commentsByPost, p.id)
          ? (commentsByPost[p.id]?.length ?? 0) > 0
          : p.comments > 0,
      );
    }
    if (tab === 'saved') return allPosts.filter((p) => !!savedPosts[p.id]);
    return allPosts;
  }, [tab, allPosts, userPosts, likedPosts, commentsByPost, savedPosts, posts]);

  const openCommentModal = (postId: string) => {
    if (!requireAuth()) return;
    setCommentTargetPostId(postId);
    setCommentInput('');
    setEditingCommentId(null);
    setCommentModalVisible(true);
    if (/^[0-9a-f]{8}-[0-9a-f]{4}-/i.test(postId)) {
      void fetchPostCommentsApi(postId).then((remote) => {
        if (!remote) return;
        const mapped = remote.map((rc) => ({
          id: rc.id,
          postId,
          author: rc.authorDisplayName || 'Citizen',
          text: rc.body,
          createdAt: rc.createdAt ? new Date(rc.createdAt).toLocaleDateString() : 'Recent',
          mine: !!authUser?.id && rc.authorUserId === authUser.id,
          status: rc.status,
          moderationReason: rc.moderationReason ?? null,
        }));
        setCommentsByPost((prev) => {
          const updated = { ...prev, [postId]: mapped };
          setItem('wildnote.post_comments_map', JSON.stringify(updated)).catch(() => {});
          return updated;
        });
      });
    }
  };

  const openReportModal = (target: {
    subjectType: 'post' | 'comment';
    subjectId: string;
    preview: string;
  }) => {
    if (!requireAuth()) return;
    setCommentModalVisible(false);
    setReportReason('inappropriate_content');
    setReportDetails('');
    setReportError(null);
    setReportSuccess(false);
    setReportTarget(target);
  };

  const submitReport = async () => {
    if (!reportTarget || reportSubmitting) return;
    setReportSubmitting(true);
    setReportError(null);
    try {
      await createContentReportApi({
        subjectType: reportTarget.subjectType,
        subjectId: reportTarget.subjectId,
        reasonCode: reportReason,
        details: reportDetails,
      });
      setReportSuccess(true);
    } catch (err) {
      const msg =
        (err as { response?: { data?: { detail?: string } }; message?: string })?.response?.data?.detail ??
        (err instanceof Error ? err.message : null) ??
        'Could not submit your report. Please try again.';
      setReportError(msg);
    } finally {
      setReportSubmitting(false);
    }
  };

  // Delete a comment
  const deleteComment = (commentId: string) => {
    if (!commentTargetPostId) return;
    const postId = commentTargetPostId;
    void deletePostCommentApi(postId, commentId);
    setCommentsByPost((prev) => {
      const updatedComments = prev[postId]?.filter((c) => c.id !== commentId) ?? [];
      const updated = { ...prev, [postId]: updatedComments };
      setItem('wildnote.post_comments_map', JSON.stringify(updated)).catch(() => {});
      return updated;
    });
  };

  // Start editing a comment
  const startEditComment = (comment: { id: string; text: string }) => {
    setEditingCommentId(comment.id);
    setCommentInput(comment.text);
  };

  // Submit new comment or save edited comment
  const submitComment = async () => {
    if (!commentTargetPostId || !commentInput.trim()) return;
    const postId = commentTargetPostId;
    const trimmed = commentInput.trim();
    if (editingCommentId) {
      void updatePostCommentApi(postId, editingCommentId, trimmed);
      // edit existing comment
      setCommentsByPost((prev) => {
        const comments = prev[postId]?.map((c) =>
          c.id === editingCommentId ? { ...c, text: trimmed } : c,
        );
        const updated = { ...prev, [postId]: comments ?? [] };
        setItem('wildnote.post_comments_map', JSON.stringify(updated)).catch(() => {});
        return updated;
      });
      setEditingCommentId(null);
    } else {
      const remoteCreated = await createPostCommentApi(postId, trimmed);
      // create new comment
      const newComment = {
        id: remoteCreated?.id ?? `c-${Date.now()}`,
        postId,
        author: remoteCreated?.authorDisplayName || currentUserName,
        text: trimmed,
        createdAt: 'Just now',
        mine: true,
      };
      setCommentsByPost((prev) => {
        const existing = prev[postId] ?? [];
        const updated = { ...prev, [postId]: [...existing, newComment] };
        setItem('wildnote.post_comments_map', JSON.stringify(updated)).catch(() => {});
        return updated;
      });
    }
    // record that user has commented on this post
    const next = { ...commentedPostIds, [postId]: true };
    setCommentedPostIds(next);
    setItem('wildnote.commented_posts', JSON.stringify(next)).catch(() => {});
    setCommentModalVisible(false);
    setCommentTargetPostId(null);
    setCommentInput('');
    setEditingCommentId(null);
  };

  const sheetPost = userPosts.find((p) => p.id === sheetPostId) ?? null;

  const renderPost = (post: CommunityPost) => {
    const liked = !!likedPosts[post.id];
    const saved = !!savedPosts[post.id];
    const hasLoadedComments = Object.prototype.hasOwnProperty.call(commentsByPost, post.id);
    const allPostComments = commentsByPost[post.id] ?? [];
    const postComments = allPostComments.filter((c) => c.status !== 'hidden');
    const myHiddenComments = allPostComments.filter((c) => c.status === 'hidden' && c.mine);
    const commentCount = hasLoadedComments ? postComments.length : post.comments;
    const hasMyActiveComment = hasLoadedComments
      ? postComments.some((c) => c.mine)
      : !!commentedPostIds[post.id];
    const previewComments = postComments.slice(-2);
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
            <Text style={styles.time}>
              {post.timeAgo}
              {post.moderationStatus === 'pending' ? ' · Awaiting review' : ''}
            </Text>
          </View>
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: 2 }}>
            <Pressable
              onPress={() =>
                openReportModal({
                  subjectType: 'post',
                  subjectId: post.id,
                  preview: post.text,
                })
              }
              hitSlop={8}
              style={({ pressed }) => [styles.moreBtn, pressed && styles.morePressed]}
              accessibilityLabel="Report post"
            >
              <Feather name="flag" size={16} color={colors.textMuted} />
            </Pressable>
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

          <Pressable
            onPress={() => openCommentModal(post.id)}
            style={({ pressed }) => [styles.action, pressed && styles.actionPressed]}
            hitSlop={6}
          >
            <Feather
              name="message-circle"
              size={17}
              color={hasMyActiveComment ? colors.primary : colors.textMuted}
            />
            <Text
              style={[
                styles.actionText,
                hasMyActiveComment && { color: colors.primary, fontFamily: fontFamilies.bodySemi },
              ]}
            >
              {commentCount}
            </Text>
          </Pressable>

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

        {/* Comments preview on the card */}
        {previewComments.length > 0 && (
          <View style={styles.commentsPreviewBox}>
            {previewComments.map((c) => (
              <View key={c.id} style={styles.commentLine}>
                <Text style={styles.commentAuthor}>{c.author} </Text>
                <Text style={styles.commentText}>{c.text}</Text>
              </View>
            ))}
            {postComments.length > 2 && (
              <Pressable onPress={() => openCommentModal(post.id)}>
                <Text style={styles.viewMoreComments}>
                  View all {postComments.length} comments
                </Text>
              </Pressable>
            )}
          </View>
        )}

        {myHiddenComments.map((hc) => (
          <View
            key={`hidden-${hc.id}`}
            style={{
              marginTop: spacing.xs,
              marginHorizontal: spacing.md,
              marginBottom: spacing.sm,
              padding: spacing.sm,
              borderRadius: radius.md,
              backgroundColor: colors.errorBg,
              borderWidth: 1,
              borderColor: colors.error,
            }}
          >
            <Text style={{ fontFamily: fontFamilies.bodySemi, fontSize: 12, color: colors.error }}>
              Your comment &ldquo;{hc.text}&rdquo; was hidden by a moderator
            </Text>
            <Text style={{ fontFamily: fontFamilies.body, fontSize: 12, color: colors.textPrimary, marginTop: 2 }}>
              Reason: {hc.moderationReason || 'Violates community guidelines'}
            </Text>
          </View>
        ))}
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
        ) : tab === 'likes' ? (
          <EmptyState
            icon="heart"
            title="No liked posts"
            message="Tap the heart on any post to see it here."
          />
        ) : tab === 'comments' ? (
          <EmptyState
            icon="message-circle"
            title="No commented posts"
            message="You haven't commented on any posts yet. Tap the comment icon on any post to join the conversation."
          />
        ) : tab === 'saved' ? (
          <EmptyState
            icon="bookmark"
            title="No saved posts"
            message="Posts you save will appear here."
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

      {/* Comment Modal */}
      <Modal
        visible={commentModalVisible}
        transparent
        animationType="fade"
        onRequestClose={() => setCommentModalVisible(false)}
      >
        <View style={[styles.backdrop, { opacity: 1, backgroundColor: 'rgba(0,0,0,0.5)', justifyContent: 'center', alignItems: 'center', padding: spacing.lg }]}>
          <View style={{ backgroundColor: colors.surface, borderRadius: radius.xl, padding: spacing.xl, width: '100%', maxWidth: 440, gap: spacing.md, ...shadows.card }}>
            <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' }}>
              <Text style={{ fontFamily: fontFamilies.headingSemi, fontSize: 18, color: colors.textPrimary }}>
                {editingCommentId ? 'Edit Comment' : 'Add a Comment'}
              </Text>
              <Pressable onPress={() => { setCommentModalVisible(false); setEditingCommentId(null); }} hitSlop={8}>
                <Feather name="x" size={20} color={colors.textMuted} />
              </Pressable>
            </View>

            {/* Existing comments list */}
            {commentTargetPostId && (commentsByPost[commentTargetPostId] ?? []).filter((c) => c.status !== 'hidden' || c.mine).length > 0 && (
              <View style={{ gap: spacing.sm, maxHeight: 200 }}>
                {(commentsByPost[commentTargetPostId] ?? []).filter((c) => c.status !== 'hidden' || c.mine).map((c) => (
                  <View key={c.id} style={{ flexDirection: 'row', alignItems: 'flex-start', gap: spacing.sm }}>
                    <View style={{ flex: 1 }}>
                      <Text style={{ fontFamily: fontFamilies.bodySemi, fontSize: 13, color: c.status === 'hidden' ? colors.error : colors.textPrimary }}>
                        {c.author} <Text style={{ fontFamily: fontFamilies.body, fontSize: 11, color: colors.textMuted }}>{c.createdAt}</Text>
                      </Text>
                      <Text style={{ fontFamily: fontFamilies.body, fontSize: 13, color: colors.textSecondary }}>{c.text}</Text>
                      {c.status === 'hidden' ? (
                        <Text style={{ fontFamily: fontFamilies.bodyMedium, fontSize: 11, color: colors.error, marginTop: 2 }}>
                          Hidden by moderator · Reason: {c.moderationReason || 'Violates community guidelines'}
                        </Text>
                      ) : null}
                    </View>
                    {(c.status !== 'hidden' || c.mine) && (
                      <View style={{ flexDirection: 'row', gap: 8 }}>
                        {c.status !== 'hidden' && (
                          <Pressable
                            onPress={() =>
                              openReportModal({
                                subjectType: 'comment',
                                subjectId: c.id,
                                preview: c.text,
                              })
                            }
                            hitSlop={6}
                            accessibilityLabel="Report comment"
                          >
                            <Feather name="flag" size={14} color={colors.textMuted} />
                          </Pressable>
                        )}
                        {c.mine && c.status !== 'hidden' && (
                          <Pressable onPress={() => startEditComment(c)} hitSlop={6}>
                            <Feather name="edit-2" size={14} color={colors.primary} />
                          </Pressable>
                        )}
                        {c.mine && (
                          <Pressable onPress={() => deleteComment(c.id)} hitSlop={6}>
                            <Feather name="trash-2" size={14} color={colors.error} />
                          </Pressable>
                        )}
                      </View>
                    )}
                  </View>
                ))}
              </View>
            )}

            {/* Edit banner */}
            {editingCommentId && (
              <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm, backgroundColor: colors.primaryLight, borderRadius: radius.sm, padding: spacing.sm }}>
                <Feather name="edit-2" size={13} color={colors.primary} />
                <Text style={{ fontFamily: fontFamilies.bodyMedium, fontSize: 12, color: colors.primary, flex: 1 }}>Editing comment...</Text>
                <Pressable onPress={() => { setEditingCommentId(null); setCommentInput(''); }} hitSlop={6}>
                  <Feather name="x" size={14} color={colors.primary} />
                </Pressable>
              </View>
            )}

            <TextInput
              style={{
                backgroundColor: colors.bg,
                borderRadius: radius.md,
                borderWidth: 1,
                borderColor: colors.border,
                padding: spacing.md,
                color: colors.textPrimary,
                fontFamily: fontFamilies.body,
                fontSize: 14,
                minHeight: 80,
                textAlignVertical: 'top',
              }}
              placeholder="Write your thought about this post..."
              placeholderTextColor={colors.textMuted}
              value={commentInput}
              onChangeText={setCommentInput}
              multiline
              autoFocus
            />

            <View style={{ flexDirection: 'row', justifyContent: 'flex-end', gap: spacing.sm, marginTop: spacing.xs }}>
              <Pressable
                onPress={() => { setCommentModalVisible(false); setEditingCommentId(null); }}
                style={{ paddingHorizontal: spacing.lg, paddingVertical: 10, borderRadius: radius.pill }}
              >
                <Text style={{ fontFamily: fontFamilies.bodySemi, color: colors.textSecondary, fontSize: 14 }}>Cancel</Text>
              </Pressable>
              <Pressable
                onPress={submitComment}
                disabled={!commentInput.trim()}
                style={({ pressed }) => [
                  {
                    backgroundColor: commentInput.trim() ? colors.primary : colors.border,
                    paddingHorizontal: spacing.xl,
                    paddingVertical: 10,
                    borderRadius: radius.pill,
                  },
                  pressed && { opacity: 0.8 },
                ]}
              >
                <Text style={{ fontFamily: fontFamilies.bodySemi, color: colors.onPrimary, fontSize: 14 }}>
                  {editingCommentId ? 'Save' : 'Post'}
                </Text>
              </Pressable>
            </View>
          </View>
        </View>
      </Modal>

      {/* Report Modal */}
      <Modal
        visible={!!reportTarget}
        transparent
        animationType="fade"
        onRequestClose={() => {
          if (!reportSubmitting) setReportTarget(null);
        }}
      >
        <View style={[styles.backdrop, { opacity: 1, backgroundColor: 'rgba(0,0,0,0.5)', justifyContent: 'center', alignItems: 'center', padding: spacing.lg }]}>
          <View style={{ backgroundColor: colors.surface, borderRadius: radius.xl, padding: spacing.xl, width: '100%', maxWidth: 440, gap: spacing.md, ...shadows.card }}>
            <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' }}>
              <Text style={{ fontFamily: fontFamilies.headingSemi, fontSize: 18, color: colors.textPrimary }}>
                {reportTarget?.subjectType === 'comment' ? 'Report Comment' : 'Report Post'}
              </Text>
              <Pressable
                onPress={() => {
                  if (!reportSubmitting) setReportTarget(null);
                }}
                hitSlop={8}
              >
                <Feather name="x" size={20} color={colors.textMuted} />
              </Pressable>
            </View>

            {reportTarget?.preview ? (
              <Text
                numberOfLines={2}
                style={{
                  fontFamily: fontFamilies.body,
                  fontSize: 13,
                  color: colors.textSecondary,
                  backgroundColor: colors.bg,
                  padding: spacing.sm,
                  borderRadius: radius.md,
                }}
              >
                {reportTarget.preview}
              </Text>
            ) : null}

            {reportSuccess ? (
              <>
                <View
                  style={{
                    backgroundColor: colors.primaryLight,
                    borderRadius: radius.md,
                    padding: spacing.md,
                    gap: 4,
                  }}
                >
                  <Text style={{ fontFamily: fontFamilies.bodySemi, fontSize: 14, color: colors.primary }}>
                    Report submitted
                  </Text>
                  <Text style={{ fontFamily: fontFamilies.body, fontSize: 13, color: colors.textPrimary }}>
                    Report submitted. Our moderators will review it shortly.
                  </Text>
                </View>
                <View style={{ flexDirection: 'row', justifyContent: 'flex-end' }}>
                  <Pressable
                    onPress={() => setReportTarget(null)}
                    style={{
                      backgroundColor: colors.primary,
                      paddingHorizontal: spacing.xl,
                      paddingVertical: 10,
                      borderRadius: radius.pill,
                    }}
                  >
                    <Text style={{ fontFamily: fontFamilies.bodySemi, color: colors.onPrimary, fontSize: 14 }}>
                      Done
                    </Text>
                  </Pressable>
                </View>
              </>
            ) : (
              <>
                <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.xs }}>
                  {REPORT_REASONS.map((reason) => {
                    const selected = reportReason === reason.code;
                    return (
                      <Pressable
                        key={reason.code}
                        onPress={() => setReportReason(reason.code)}
                        style={{
                          paddingHorizontal: spacing.md,
                          paddingVertical: 7,
                          borderRadius: radius.pill,
                          borderWidth: 1,
                          borderColor: selected ? colors.primary : colors.border,
                          backgroundColor: selected ? colors.primaryLight : colors.bg,
                        }}
                      >
                        <Text
                          style={{
                            fontFamily: selected ? fontFamilies.bodySemi : fontFamilies.bodyMedium,
                            fontSize: 12.5,
                            color: selected ? colors.primary : colors.textSecondary,
                          }}
                        >
                          {reason.label}
                        </Text>
                      </Pressable>
                    );
                  })}
                </View>

                <TextInput
                  style={{
                    backgroundColor: colors.bg,
                    borderRadius: radius.md,
                    borderWidth: 1,
                    borderColor: colors.border,
                    padding: spacing.md,
                    color: colors.textPrimary,
                    fontFamily: fontFamilies.body,
                    fontSize: 14,
                    minHeight: 80,
                    textAlignVertical: 'top',
                  }}
                  placeholder="Additional details (optional)..."
                  placeholderTextColor={colors.textMuted}
                  value={reportDetails}
                  onChangeText={setReportDetails}
                  maxLength={2000}
                  multiline
                />

                {reportError ? (
                  <Text style={{ fontFamily: fontFamilies.bodyMedium, fontSize: 12.5, color: colors.error }}>
                    {reportError}
                  </Text>
                ) : null}

                <View style={{ flexDirection: 'row', justifyContent: 'flex-end', gap: spacing.sm }}>
                  <Pressable
                    onPress={() => setReportTarget(null)}
                    disabled={reportSubmitting}
                    style={{ paddingHorizontal: spacing.lg, paddingVertical: 10, borderRadius: radius.pill }}
                  >
                    <Text style={{ fontFamily: fontFamilies.bodySemi, color: colors.textSecondary, fontSize: 14 }}>
                      Cancel
                    </Text>
                  </Pressable>
                  <Pressable
                    onPress={() => void submitReport()}
                    disabled={reportSubmitting}
                    style={({ pressed }) => [
                      {
                        backgroundColor: colors.error,
                        paddingHorizontal: spacing.xl,
                        paddingVertical: 10,
                        borderRadius: radius.pill,
                        opacity: reportSubmitting ? 0.6 : 1,
                      },
                      pressed && { opacity: 0.8 },
                    ]}
                  >
                    <Text style={{ fontFamily: fontFamilies.bodySemi, color: '#FFFFFF', fontSize: 14 }}>
                      {reportSubmitting ? 'Submitting...' : 'Submit Report'}
                    </Text>
                  </Pressable>
                </View>
              </>
            )}
          </View>
        </View>
      </Modal>

      {/* Post options sheet */}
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
