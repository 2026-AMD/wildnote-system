// ScanHistory — danh sách quan sát gần đây (All/Success/Fail), khớp thiết kế
import { useNavigation } from '@react-navigation/native';
import { useMemo, useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { getSpeciesById } from '../../api/mock/mockData';
import { AppScreen } from '../../components/app/AppScreen';
import { EmptyState } from '../../components/app/EmptyState';
import { ListRowCard } from '../../components/app/ListRowCard';
import { PillTabs } from '../../components/app/PillTabs';
import { SectionTitle } from '../../components/app/SectionTitle';
import { useCitizenStore } from '../../store/citizenStore';
import { useTheme } from '../../theme/useTheme';
import { spacing } from '../../theme/layout';
import { ObservationStatus } from '../../types/app';

const FILTERS = [
  { key: 'all', label: 'All' },
  { key: 'success', label: 'Success' },
  { key: 'fail', label: 'Fail' },
];

interface ScanHistoryProps {
  title?: string;
  showBack?: boolean;
}

export function ScanHistoryBody({ showBack = true }: ScanHistoryProps) {
  const observations = useCitizenStore((s) => s.observations);
  const [filter, setFilter] = useState('all');
  const navigation = useNavigation<any>();

  const colors = useTheme().colors;
  const styles = useMemo(
    () =>
      StyleSheet.create({
        tabs: {
          marginBottom: spacing.lg,
        },
        list: {
          gap: spacing.md,
          marginTop: spacing.sm,
        },
      }),
    [colors],
  );

  const visible = observations.filter((o) =>
    filter === 'all' ? true : o.status === (filter as ObservationStatus),
  );

  const startScanning = () => {
    // ScanHistory nằm trong 3 stack khác nhau → chuyển về tab Scan (Camera)
    navigation.getParent()?.navigate('Scan', { screen: 'Camera' });
  };

  return (
    <>
      <View style={styles.tabs}>
        <PillTabs items={FILTERS} value={filter} onChange={setFilter} />
      </View>

      {visible.length > 0 ? (
        <SectionTitle small>YOUR RECENT DISCOVERIES</SectionTitle>
      ) : null}

      <View style={styles.list}>
        {visible.length === 0 ? (
          observations.length === 0 ? (
            <EmptyState
              icon="camera"
              title="No scans yet"
              message="Your identified species will show up here."
              actionLabel="Start scanning"
              onAction={startScanning}
            />
          ) : (
            <EmptyState
              icon="filter"
              title="No scans in this filter"
              message="Try another tab to see more observations."
            />
          )
        ) : (
          visible.map((obs) => {
            const species = getSpeciesById(obs.speciesId);
            return (
              <ListRowCard
                key={obs.id}
                image={species.image as number}
                title={species.common}
                subtitle={obs.date}
                statusText={obs.status === 'success' ? 'Success' : 'Fail'}
                statusColor={
                  obs.status === 'success' ? colors.success : colors.error
                }
                showChevron={false}
              />
            );
          })
        )}
      </View>
    </>
  );
}

export default function ScanHistory({ showBack = true }: ScanHistoryProps) {
  return (
    <AppScreen title="Scan History" showBack={showBack}>
      <ScanHistoryBody />
    </AppScreen>
  );
}
