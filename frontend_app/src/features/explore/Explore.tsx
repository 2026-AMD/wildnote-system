// Explore
import { Feather, MaterialCommunityIcons } from '@expo/vector-icons';
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { ActivityIndicator, Pressable, StyleSheet, Text, View } from 'react-native';
import type { NativeScrollEvent, NativeSyntheticEvent } from 'react-native';

import { fetchSpeciesList, fetchSpeciesPage } from '../../api/mock/mockApi';
import { AppScreen } from '../../components/app/AppScreen';
import { EmptyState } from '../../components/app/EmptyState';
import { ErrorState } from '../../components/app/ErrorState';
import { PillTabs } from '../../components/app/PillTabs';
import { SearchBar } from '../../components/app/SearchBar';
import { SpeciesCard } from '../../components/app/SpeciesCard';
import { useIsDesktop } from '../../hooks/useIsDesktop';
import { ExploreStackScreenProps } from '../../navigation/types';
import { useCitizenStore } from '../../store/citizenStore';
import { useTheme } from '../../theme/useTheme';
import { spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';
import { PlantGroup, Species } from '../../types/app';

const GROUP_TABS = [
  { key: 'all', label: 'All' },
  { key: 'animals', label: 'Animals' },
  { key: 'trees', label: 'Trees' },
  { key: 'flowers', label: 'Flowers' },
  { key: 'herbs', label: 'Herbs' },
];

/** Số card mỗi trang: mobile 2 cột × 3 hàng = 6, desktop 3 cột × 3 hàng = 9. */
const PAGE_SIZE_MOBILE = 6;
const PAGE_SIZE_DESKTOP = 9;
/** Kích hoạt load-more khi còn dưới ngưỡng này (px) tới đáy nội dung. */
const LOAD_MORE_THRESHOLD_PX = 600;
/** Giới hạn số trang tự lấp mỗi chuỗi kích hoạt (chống loop với tab hiếm loài). */
const MAX_AUTO_FILL_PAGES = 20;

/** Gộp danh sách loài mới vào danh sách đã tải, loại trùng theo id (giữ thứ tự cũ trước). */
function mergeSpecies(existing: Species[], incoming: Species[]): Species[] {
  const seen = new Set(existing.map((s) => s.id));
  const merged = [...existing];
  for (const species of incoming) {
    if (!seen.has(species.id)) {
      seen.add(species.id);
      merged.push(species);
    }
  }
  return merged;
}

export default function Explore({
  navigation,
}: ExploreStackScreenProps<'ExploreMain'>) {
  const scanPlantType = useCitizenStore((s) => s.scanPlantType);
  const [tab, setTab] = useState<string>(
    ['animals', 'trees', 'flowers', 'herbs'].includes(scanPlantType) ? scanPlantType : 'all',
  );
  const [query, setQuery] = useState('');
  const isDesktop = useIsDesktop();
  const pageSize = isDesktop ? PAGE_SIZE_DESKTOP : PAGE_SIZE_MOBILE;

  // null = đang tải trang đầu; mảng rỗng = đã tải mà không có loài nào khớp.
  const [loaded, setLoaded] = useState<Species[] | null>(null);
  const [hasMore, setHasMore] = useState(false);
  const [visibleLimit, setVisibleLimit] = useState(pageSize);
  const [loadingMore, setLoadingMore] = useState(false);
  const [error, setError] = useState(false);
  const [retryTick, setRetryTick] = useState(0);

  // Ref đồng bộ cho thao tác async (tránh closure cũ khi cuộn liên tục).
  const pageSizeRef = useRef(pageSize);
  const loadedRef = useRef<Species[]>([]);
  const hasMoreRef = useRef(false);
  const loadingRef = useRef(false);
  const fullLoadedRef = useRef(false); // đã tải toàn bộ catalogue (khi search)
  const fullFetchRunningRef = useRef(false);
  const autoFillRef = useRef(0); // số trang đã tự lấp trong chuỗi hiện tại
  const viewportHeightRef = useRef(0);
  const contentHeightRef = useRef(0);

  useEffect(() => {
    pageSizeRef.current = pageSize;
  }, [pageSize]);

  useEffect(() => {
    if (['animals', 'trees', 'flowers', 'herbs'].includes(scanPlantType)) {
      setTab(scanPlantType);
    } else if ((scanPlantType as string) === 'animal') {
      setTab('animals');
    }
  }, [scanPlantType]);

  // Lọc theo tab + từ khóa (giữ nguyên hành vi cũ: tên, overview, tags).
  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return (loaded ?? []).filter((s) => {
      const groupOk = tab === 'all' || s.group === (tab as PlantGroup);
      const queryOk =
        !q ||
        s.common.toLowerCase().includes(q) ||
        s.scientific.toLowerCase().includes(q) ||
        (s.overview ? s.overview.toLowerCase().includes(q) : false) ||
        (s.tags ? s.tags.some((t) => t.toLowerCase().includes(q)) : false);
      return groupOk && queryOk;
    }).filter((species, index, items) =>
      items.findIndex((candidate) => candidate.id === species.id) === index,
    );
  }, [loaded, tab, query]);

  // Tải trang đầu tiên (6/9 loài) — chạy khi mount và khi bấm retry.
  useEffect(() => {
    let alive = true;
    setLoaded(null);
    setError(false);
    setHasMore(false);
    setVisibleLimit(pageSizeRef.current);
    loadedRef.current = [];
    hasMoreRef.current = false;
    fullLoadedRef.current = false;
    autoFillRef.current = 0;
    fetchSpeciesPage(pageSizeRef.current, 0)
      .then(({ items, hasMore: more }) => {
        if (!alive || fullLoadedRef.current) return;
        loadedRef.current = items;
        hasMoreRef.current = more;
        setLoaded(items);
        setHasMore(more);
      })
      .catch(() => {
        if (alive) setError(true);
      });
    return () => {
      alive = false;
    };
  }, [retryTick]);

  // Đổi tab: reset cửa sổ render về 1 trang, GIỮ dữ liệu đã tải (không refetch).
  useEffect(() => {
    setVisibleLimit(pageSizeRef.current);
    autoFillRef.current = 0;
  }, [tab]);

  // Search: khi có từ khóa mà chưa tải hết catalogue thì tải toàn bộ một lần
  // (giữ nguyên hành vi tìm theo overview/tags), các lần sau chỉ lọc client-side.
  const trimmedQuery = query.trim();
  useEffect(() => {
    if (!trimmedQuery) return;
    if (!hasMore) return;
    if (fullLoadedRef.current || fullFetchRunningRef.current) return;
    fullFetchRunningRef.current = true;
    fetchSpeciesList()
      .then((all) => {
        fullLoadedRef.current = true;
        loadedRef.current = all;
        hasMoreRef.current = false;
        setLoaded(all);
        setHasMore(false);
        autoFillRef.current = 0;
      })
      .catch(() => {
        // Giữ nguyên dữ liệu đã tải để lọc tiếp; lần gõ kế sẽ thử lại.
      })
      .finally(() => {
        fullFetchRunningRef.current = false;
      });
  }, [trimmedQuery, hasMore]);

  // Tải trang kế tiếp (offset = số đã tải), không có thì im lặng (lần cuộn sau thử lại).
  const fetchNextPage = useCallback(async () => {
    if (loadingRef.current || fullLoadedRef.current || !hasMoreRef.current) return;
    loadingRef.current = true;
    setLoadingMore(true);
    try {
      const { items, hasMore: more } = await fetchSpeciesPage(
        pageSizeRef.current,
        loadedRef.current.length,
      );
      if (fullLoadedRef.current) return;
      const merged = mergeSpecies(loadedRef.current, items);
      loadedRef.current = merged;
      hasMoreRef.current = more;
      setLoaded(merged);
      setHasMore(more);
    } catch {
      // Lỗi load-more: không vỡ trang, lần cuộn sau thử lại.
    } finally {
      loadingRef.current = false;
      setLoadingMore(false);
    }
  }, []);

  // Tự lấp: filter ra ít card hơn cửa sổ mà còn dữ liệu ở server → tải trang kế tiếp.
  // Giới hạn MAX_AUTO_FILL_PAGES mỗi chuỗi kích hoạt để tránh loop vô hạn.
  useEffect(() => {
    if (loaded == null || error) return;
    if (!hasMore) return;
    if (loadingRef.current || fullFetchRunningRef.current) return;
    if (filtered.length >= visibleLimit) return;
    if (autoFillRef.current >= MAX_AUTO_FILL_PAGES) return;
    autoFillRef.current += 1;
    void fetchNextPage();
  }, [loaded, error, hasMore, loadingMore, filtered, visibleLimit, fetchNextPage]);

  // Kích hoạt khi người dùng cuộn tới gần đáy.
  const loadMore = () => {
    if (loaded == null || error || loadingRef.current) return;
    autoFillRef.current = 0; // chuỗi kích hoạt mới
    if (filtered.length > visibleLimit) {
      // Dữ liệu đã có sẵn trong RAM — chỉ mở rộng cửa sổ render, không request.
      setVisibleLimit((v) => v + pageSizeRef.current);
      return;
    }
    if (!hasMoreRef.current) return;
    void fetchNextPage().then(() => {
      setVisibleLimit((v) => v + pageSizeRef.current);
    });
  };

  const handleScroll = (event: NativeSyntheticEvent<NativeScrollEvent>) => {
    const { layoutMeasurement, contentOffset, contentSize } = event.nativeEvent;
    const distanceToBottom =
      contentSize.height - contentOffset.y - layoutMeasurement.height;
    if (distanceToBottom <= LOAD_MORE_THRESHOLD_PX) loadMore();
  };

  // Edge: nội dung chưa tràn viewport (ít card / card thấp) thì không cuộn được
  // → onScroll không bắn → so chiều cao nội dung vs khung scroll để tự load thêm.
  const checkViewportFill = () => {
    if (viewportHeightRef.current > 0 && contentHeightRef.current > 0 &&
        contentHeightRef.current <= viewportHeightRef.current) {
      loadMore();
    }
  };

  const handleContentSizeChange = (_width: number, contentHeight: number) => {
    contentHeightRef.current = contentHeight;
    checkViewportFill();
  };

  const handleScrollLayout = (event: { nativeEvent: { layout: { height: number } } }) => {
    viewportHeightRef.current = event.nativeEvent.layout.height;
    checkViewportFill();
  };

  const colors = useTheme().colors;
  const styles = useMemo(() => StyleSheet.create({
    topRow: {
      flexDirection: 'row',
      alignItems: 'center',
      justifyContent: 'space-between',
      marginTop: spacing.sm,
      marginBottom: spacing.md,
    },
    brandRow: {
      flexDirection: 'row',
      alignItems: 'center',
      gap: 6,
    },
    brand: {
      fontFamily: fontFamilies.headingSemi,
      fontSize: 22,
      color: colors.textPrimary,
    },
    topIcons: {
      flexDirection: 'row',
      gap: spacing.lg,
      alignItems: 'center',
    },
    tabs: {
      marginTop: spacing.md,
      marginBottom: spacing.md,
    },
    searchRow: {
      flexDirection: 'row',
      alignItems: 'center',
      gap: spacing.md,
      marginTop: spacing.sm,
      marginBottom: spacing.sm,
    },
    searchFill: {
      flex: 1,
    },
    grid: {
      flexDirection: 'row',
      flexWrap: 'wrap',
      gap: spacing.md,
    },
    stateBox: {
      paddingVertical: spacing.huge,
      alignItems: 'center',
      justifyContent: 'center',
    },
    loadMoreBox: {
      paddingVertical: spacing.md,
      alignItems: 'center',
    },
    cell: {
      width: isDesktop ? '31.6%' : '47.6%',
    },
  }), [colors, isDesktop]);

  // Cửa sổ render: chỉ hiện tối đa visibleLimit card, cuộn tới hạn thì mở rộng.
  const visible = filtered.slice(0, visibleLimit);

  return (
    <AppScreen
      showBack={false}
      showBell={false}
      onScroll={handleScroll}
      onContentSizeChange={handleContentSizeChange}
      onLayout={handleScrollLayout}
    >
      {isDesktop ? (
        <View style={styles.searchRow}>
          <View style={styles.searchFill}>
            <SearchBar
              value={query}
              onChangeText={setQuery}
              editable
              placeholder="Search plants, species, or features..."
            />
          </View>
          <View style={styles.topIcons}>
            <Pressable hitSlop={10} onPress={() => navigation.navigate('Filter')}>
              <Feather name="sliders" size={20} color={colors.textPrimary} />
            </Pressable>
            <Pressable hitSlop={10}>
              <Feather name="bell" size={20} color={colors.textPrimary} />
            </Pressable>
          </View>
        </View>
      ) : (
        <>
          <View style={styles.topRow}>
            <View style={styles.brandRow}>
              <MaterialCommunityIcons name="leaf" size={20} color={colors.primary} />
              <Text style={styles.brand}>Wildnote</Text>
            </View>
            <View style={styles.topIcons}>
              <Pressable hitSlop={10} onPress={() => navigation.navigate('Filter')}>
                <Feather name="sliders" size={20} color={colors.textPrimary} />
              </Pressable>
              <Pressable hitSlop={10}>
                <Feather name="bell" size={20} color={colors.textPrimary} />
              </Pressable>
            </View>
          </View>

          <SearchBar
            value={query}
            onChangeText={setQuery}
            editable
            placeholder="Search plants, species, or features..."
          />
        </>
      )}

      <View style={styles.tabs}>
        <PillTabs items={GROUP_TABS} value={tab} onChange={setTab} />
      </View>

      {error ? (
        <ErrorState onRetry={() => setRetryTick((t) => t + 1)} />
      ) : loaded == null ? (
        <View style={styles.stateBox}>
          <ActivityIndicator color={colors.primary} />
        </View>
      ) : visible.length === 0 ? (
        <EmptyState
          icon="search"
          title="No species found"
          message="Try a different search or category."
          actionLabel="Clear filters"
          onAction={() => {
            setQuery('');
            setTab('all');
          }}
        />
      ) : (
        <>
          <View style={styles.grid}>
            {visible.map((s) => (
              <View key={s.id} style={styles.cell}>
                <SpeciesCard
                  species={s}
                  onPress={() =>
                    navigation.navigate('SpeciesDetail', { speciesId: s.id, species: s })
                  }
                />
              </View>
            ))}
          </View>
          {loadingMore ? (
            <View style={styles.loadMoreBox}>
              <ActivityIndicator color={colors.primary} size="small" />
            </View>
          ) : null}
        </>
      )}
    </AppScreen>
  );
}
