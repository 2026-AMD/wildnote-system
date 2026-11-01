// FieldJournal
import { Feather } from '@expo/vector-icons';
import { useNavigation } from '@react-navigation/native';
import { useMemo, useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import { getSpeciesById, speciesImages } from '../../api/mock/mockData';
import { AppScreen } from '../../components/app/AppScreen';
import { EmptyState } from '../../components/app/EmptyState';
import { ListRowCard } from '../../components/app/ListRowCard';
import { SectionTitle } from '../../components/app/SectionTitle';
import { useIsDesktop } from '../../hooks/useIsDesktop';
import { JournalStackScreenProps } from '../../navigation/types';
import { useCitizenStore } from '../../store/citizenStore';
import { useTheme } from '../../theme/useTheme';
import { radius, shadows, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';
import {
  WEEKDAY_LETTERS,
  dayKey,
  daysInMonth,
  formatSelectedDayTitle,
  isSameDay,
  mondayOffset,
  monthLabel,
  parseObservationDate,
  startOfDay,
} from '../../utils/dates';

interface CalendarGridProps {
  year: number;
  month: number;
  today: Date;
  selected: Date;
  obsDayKeys: Set<string>;
  onSelectDay: (d: Date) => void;
}

function CalendarGrid({
  year,
  month,
  today,
  selected,
  obsDayKeys,
  onSelectDay,
}: CalendarGridProps) {
  const colors = useTheme().colors;
  const styles = useMemo(
    () =>
      StyleSheet.create({
        calendarCard: {
          backgroundColor: colors.surface,
          borderRadius: radius.xl,
          borderWidth: 1,
          borderColor: colors.border,
          padding: spacing.md,
          ...shadows.card,
        },
        weekRow: {
          flexDirection: 'row',
          marginBottom: spacing.xs,
        },
        weekday: {
          flex: 1,
          textAlign: 'center',
          fontFamily: fontFamilies.bodySemi,
          fontSize: 12,
          color: colors.textMuted,
        },
        dayRow: {
          flexDirection: 'row',
        },
        dayCell: {
          flex: 1,
          alignItems: 'center',
        },
        dayCircle: {
          width: 34,
          height: 34,
          borderRadius: 17,
          alignItems: 'center',
          justifyContent: 'center',
        },
        dayToday: {
          borderWidth: 1.5,
          borderColor: colors.primary,
        },
        daySelected: {
          backgroundColor: colors.primary,
        },
        dayText: {
          fontFamily: fontFamilies.bodyMedium,
          fontSize: 13,
          color: colors.textPrimary,
        },
        dayTextToday: {
          color: colors.primary,
        },
        dayTextSelected: {
          color: colors.onPrimary,
        },
        obsDot: {
          width: 4,
          height: 4,
          borderRadius: 2,
          backgroundColor: colors.lime,
          marginTop: 2,
        },
        dotSpace: {
          height: 4,
          marginTop: 2,
        },
      }),
    [colors],
  );

  const cells: (number | null)[] = [
    ...Array(mondayOffset(year, month)).fill(null),
    ...Array.from({ length: daysInMonth(year, month) }, (_, i) => i + 1),
  ];
  while (cells.length % 7 !== 0) cells.push(null);

  const rows: (number | null)[][] = [];
  for (let i = 0; i < cells.length; i += 7) rows.push(cells.slice(i, i + 7));

  return (
    <View style={styles.calendarCard}>
      <View style={styles.weekRow}>
        {WEEKDAY_LETTERS.map((w, i) => (
          <Text key={`w-${i}`} style={styles.weekday}>
            {w}
          </Text>
        ))}
      </View>
      {rows.map((row, ri) => (
        <View key={`r-${ri}`} style={styles.dayRow}>
          {row.map((day, di) => {
            if (day == null) {
              return <View key={`d-${ri}-${di}`} style={styles.dayCell} />;
            }
            const date = new Date(year, month, day);
            const isSelected = isSameDay(date, selected);
            const isToday = isSameDay(date, today);
            const hasObs = obsDayKeys.has(dayKey(date));
            return (
              <Pressable
                key={`d-${ri}-${di}`}
                style={styles.dayCell}
                accessibilityRole="button"
                accessibilityLabel={`${day} ${monthLabel(date)}`}
                onPress={() => onSelectDay(date)}
              >
                <View
                  style={[
                    styles.dayCircle,
                    isToday && !isSelected && styles.dayToday,
                    isSelected && styles.daySelected,
                  ]}
                >
                  <Text
                    style={[
                      styles.dayText,
                      isToday && !isSelected && styles.dayTextToday,
                      isSelected && styles.dayTextSelected,
                    ]}
                  >
                    {day}
                  </Text>
                </View>
                {hasObs ? <View style={styles.obsDot} /> : <View style={styles.dotSpace} />}
              </Pressable>
            );
          })}
        </View>
      ))}
    </View>
  );
}

export default function FieldJournal({
  navigation,
}: JournalStackScreenProps<'JournalMain'>) {
  const journal = useCitizenStore((s) => s.journal);
  const rootNavigation = useNavigation<any>();
  const isDesktop = useIsDesktop();

  const today = useMemo(() => startOfDay(new Date()), []);
  const [viewMonth, setViewMonth] = useState(
    () => new Date(today.getFullYear(), today.getMonth(), 1),
  );
  const [selected, setSelected] = useState<Date>(today);

  const obsDayKeys = useMemo(() => {
    const set = new Set<string>();
    for (const entry of journal) {
      const d = parseObservationDate(entry.date, entry.createdAt);
      if (d) set.add(dayKey(d));
    }
    return set;
  }, [journal]);

  const dayEntries = useMemo(
    () =>
      journal.filter((entry) => {
        const d = parseObservationDate(entry.date, entry.createdAt);
        return d != null && isSameDay(d, selected);
      }),
    [journal, selected],
  );

  const colors = useTheme().colors;
  const styles = useMemo(
    () =>
      StyleSheet.create({
        monthRow: {
          flexDirection: 'row',
          alignItems: 'center',
          justifyContent: 'space-between',
          marginTop: spacing.sm,
          marginBottom: spacing.md,
        },
        month: {
          fontFamily: fontFamilies.heading,
          fontSize: 24,
          color: colors.textPrimary,
        },
        monthArrows: {
          flexDirection: 'row',
          alignItems: 'center',
          gap: spacing.lg,
        },
        todayPill: {
          backgroundColor: colors.accentSoft,
          borderRadius: radius.pill,
          paddingHorizontal: spacing.md,
          paddingVertical: 4,
        },
        todayPillText: {
          fontFamily: fontFamilies.bodySemi,
          fontSize: 12,
          color: colors.primary,
        },
        pressed: {
          opacity: 0.7,
        },
        sideBySide: {
          flexDirection: 'row',
          gap: spacing.lg,
          alignItems: 'flex-start',
        },
        calCol: {
          width: 340,
        },
        detailCol: {
          flex: 1,
        },
        section: {
          marginTop: isDesktop ? 0 : spacing.xl,
          marginBottom: spacing.md,
        },
        list: {
          gap: spacing.md,
        },
      }),
    [colors, isDesktop],
  );

  const selectedIsToday = isSameDay(selected, today);
  const viewingOtherMonth =
    viewMonth.getFullYear() !== today.getFullYear() ||
    viewMonth.getMonth() !== today.getMonth();

  const shiftMonth = (delta: number) => {
    setViewMonth(
      (m) => new Date(m.getFullYear(), m.getMonth() + delta, 1),
    );
  };

  const goToday = () => {
    setViewMonth(new Date(today.getFullYear(), today.getMonth(), 1));
    setSelected(today);
  };

  const monthRowBlock = (
    <View style={styles.monthRow}>
      <Text style={styles.month}>{monthLabel(viewMonth)}</Text>
      <View style={styles.monthArrows}>
        {viewingOtherMonth ? (
          <Pressable
            onPress={goToday}
            hitSlop={8}
            style={({ pressed }) => [styles.todayPill, pressed && styles.pressed]}
          >
            <Text style={styles.todayPillText}>Today</Text>
          </Pressable>
        ) : null}
        <Pressable onPress={() => shiftMonth(-1)} hitSlop={12} accessibilityLabel="Previous month">
          <Feather name="chevron-left" size={20} color={colors.textSecondary} />
        </Pressable>
        <Pressable onPress={() => shiftMonth(1)} hitSlop={12} accessibilityLabel="Next month">
          <Feather name="chevron-right" size={20} color={colors.textSecondary} />
        </Pressable>
      </View>
    </View>
  );

  const calendarBlock = (
    <CalendarGrid
      year={viewMonth.getFullYear()}
      month={viewMonth.getMonth()}
      today={today}
      selected={selected}
      obsDayKeys={obsDayKeys}
      onSelectDay={setSelected}
    />
  );

  const detailBlock = (
    <>
      <SectionTitle style={styles.section}>
        {formatSelectedDayTitle(selected, selectedIsToday)}
      </SectionTitle>
      <View style={styles.list}>
        {dayEntries.length === 0 ? (
          journal.length === 0 ? (
            <EmptyState
              icon="book"
              title="No observations yet"
              message="Scans you save to your journal will appear here."
              actionLabel="Start scanning"
              onAction={() =>
                rootNavigation.getParent()?.navigate('Scan', {
                  screen: 'Camera',
                })
              }
            />
          ) : (
            <>
              <EmptyState
                icon="calendar"
                title="No observations on this day"
                message="Pick another day, or save a new scan to your journal."
                actionLabel="Start scanning"
                onAction={() =>
                  rootNavigation.getParent()?.navigate('Scan', {
                    screen: 'Camera',
                  })
                }
              />
              {journal.length > 0 ? (
                <View style={{ marginTop: spacing.xl }}>
                  <SectionTitle>All Saved Observations ({journal.length})</SectionTitle>
                  {journal.map((entry) => {
                    const species = entry.speciesId ? getSpeciesById(entry.speciesId) : null;
                    const title = entry.speciesName ?? species?.common ?? 'Unknown species';
                    const image =
                      entry.photos?.[0] ??
                      (species ? (species.image as number) : speciesImages.unknownplant);
                    return (
                      <ListRowCard
                        key={entry.id}
                        image={image as number}
                        title={title}
                        subtitle={entry.date}
                        onPress={() =>
                          navigation.navigate('JournalDetail', { entryId: entry.id })
                        }
                      />
                    );
                  })}
                </View>
              ) : null}
            </>
          )
        ) : (
          dayEntries.map((entry) => {
            const species = entry.speciesId ? getSpeciesById(entry.speciesId) : null;
            const title = entry.speciesName ?? species?.common ?? 'Unknown species';
            const image =
              entry.photos?.[0] ??
              (species ? (species.image as number) : speciesImages.unknownplant);
            return (
              <ListRowCard
                key={entry.id}
                image={image as number}
                title={title}
                subtitle={entry.date}
                onPress={() =>
                  navigation.navigate('JournalDetail', { entryId: entry.id })
                }
              />
            );
          })
        )}
      </View>
    </>
  );

  if (isDesktop) {
    return (
      <AppScreen title="Journal" showBack={false}>
        <View style={styles.sideBySide}>
          <View style={styles.calCol}>
            {monthRowBlock}
            {calendarBlock}
          </View>
          <View style={styles.detailCol}>{detailBlock}</View>
        </View>
      </AppScreen>
    );
  }

  return (
    <AppScreen title="Journal" showBack={false}>
      {monthRowBlock}
      {calendarBlock}
      {detailBlock}
    </AppScreen>
  );
}
