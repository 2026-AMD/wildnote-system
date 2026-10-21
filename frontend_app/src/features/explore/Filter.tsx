// Filter — bộ lọc khám phá, khớp thiết kế
import { Feather } from '@expo/vector-icons';
import { useMemo, useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';

import { AppScreen } from '../../components/app/AppScreen';
import { PillTabs } from '../../components/app/PillTabs';
import { SectionTitle } from '../../components/app/SectionTitle';
import { Button } from '../../components/common/Button';
import { ExploreStackScreenProps } from '../../navigation/types';
import { useCitizenStore } from '../../store/citizenStore';
import { useTheme } from '../../theme/useTheme';
import { radius, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';
import { PlantGroup } from '../../types/app';

const GROUP_TABS = [
  { key: 'all', label: 'All' },
  { key: 'trees', label: 'Trees' },
  { key: 'flowers', label: 'Flowers' },
  { key: 'herbs', label: 'Herbs' },
  { key: 'other', label: 'Other' },
];

const HABITATS = [
  { key: 'forest', label: 'Forest' },
  { key: 'wetland', label: 'Wetland' },
  { key: 'urban', label: 'Urban' },
  { key: 'other', label: 'Other' },
];

export default function Filter({
  navigation,
}: ExploreStackScreenProps<'Filter'>) {
  const setScanPlantType = useCitizenStore((s) => s.setScanPlantType);
  const [group, setGroup] = useState('all');
  const [habitat, setHabitat] = useState('forest');

  const colors = useTheme().colors;
  const styles = useMemo(() => StyleSheet.create({
    label: {
      marginTop: spacing.xl,
      marginBottom: spacing.sm,
    },
    field: {
      flexDirection: 'row',
      alignItems: 'center',
      gap: spacing.sm,
      backgroundColor: colors.surface,
      borderWidth: 1,
      borderColor: colors.border,
      borderRadius: radius.lg,
      height: 52,
      paddingHorizontal: spacing.lg,
    },
    select: {
      justifyContent: 'space-between',
    },
    fieldText: {
      flex: 1,
      fontFamily: fontFamilies.body,
      fontSize: 14,
      color: colors.textMuted,
    },
    actions: {
      flexDirection: 'row',
      gap: spacing.md,
      marginTop: spacing.xxxl,
    },
    actionBtn: {
      flex: 1,
    },
  }), [colors]);

  const apply = () => {
    if (group !== 'all') setScanPlantType(group as PlantGroup);
    navigation.goBack();
  };

  const reset = () => {
    setGroup('all');
    setHabitat('forest');
  };

  return (
    <AppScreen title="Filter">
      <SectionTitle small style={styles.label}>
        Select Group
      </SectionTitle>
      <PillTabs items={GROUP_TABS} value={group} onChange={setGroup} />

      <SectionTitle small style={styles.label}>
        Habitat
      </SectionTitle>
      <PillTabs items={HABITATS} value={habitat} onChange={setHabitat} />

      <SectionTitle small style={styles.label}>
        Location
      </SectionTitle>
      <View style={styles.field}>
        <Feather name="map-pin" size={17} color={colors.textMuted} />
        <Text style={styles.fieldText}>Select on map or enter manually</Text>
      </View>

      <SectionTitle small style={styles.label}>
        Conservation status
      </SectionTitle>
      <View style={[styles.field, styles.select]}>
        <Text style={styles.fieldText}>All</Text>
        <Feather name="chevron-down" size={17} color={colors.textMuted} />
      </View>

      <View style={styles.actions}>
        <Button
          label="Apply"
          icon="check"
          onPress={apply}
          style={styles.actionBtn}
        />
        <Button
          label="Reset"
          variant="outline"
          onPress={reset}
          style={styles.actionBtn}
        />
      </View>
    </AppScreen>
  );
}
