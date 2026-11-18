import { Pencil, Plus, Search, Trash2, Trees } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';

import { driver } from '../api/drivers';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { Card } from '../components/ui/Card';
import { EmptyState } from '../components/ui/EmptyState';
import { Pagination } from '../components/ui/Pagination';
import { SpeciesEditorModal } from '../components/species/SpeciesEditorModal';
import { useAuthStore } from '../store/authStore';
import type { Species } from '../types';
import { IUCN_LABELS, IUCN_TONE } from '../types';

const PAGE_SIZE = 10;

export function SpeciesCatalogue() {
  const user = useAuthStore((state) => state.user);
  const permissionCodes = useAuthStore((state) => state.permissionCodes);
  const isSuperAdmin = user?.role === 'SUPER_ADMIN';
  const canCreateSpecies = isSuperAdmin || permissionCodes.includes('biodiversity.species.create');
  const canEditSpecies = isSuperAdmin || permissionCodes.includes('biodiversity.species.update') || permissionCodes.includes('biodiversity.species.create');
  const canManageMedia = isSuperAdmin || permissionCodes.includes('biodiversity.media.manage');
  const [query, setQuery] = useState('');
  const [threatenedOnly, setThreatenedOnly] = useState(false);
  const [missingImages, setMissingImages] = useState(false);
  const [offset, setOffset] = useState(0);
  const [items, setItems] = useState<Species[]>([]);
  const [total, setTotal] = useState<number | undefined>(undefined);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [editorOpen, setEditorOpen] = useState(false);
  const [editorSpecies, setEditorSpecies] = useState<Species | null>(null);
  const [loadingSpeciesId, setLoadingSpeciesId] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await driver.listSpecies({
        q: query,
        threatened: threatenedOnly,
        missingImages,
        offset,
        limit: PAGE_SIZE,
      });
      setItems(result.items);
      setTotal(result.total);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load species.');
    } finally {
      setLoading(false);
    }
  }, [query, threatenedOnly, missingImages, offset]);

  async function editSpecies(id: string) {
    setLoadingSpeciesId(id);
    setError(null);
    try {
      const species = await driver.getSpecies(id);
      setEditorSpecies(species);
      setEditorOpen(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load species details.');
    } finally {
      setLoadingSpeciesId(null);
    }
  }

  async function deleteSpecies(species: Species) {
    if (!window.confirm(`Delete "${species.commonName}" from the catalogue? This cannot be undone.`)) return;
    setError(null);
    try {
      await driver.deleteSpecies(species.id);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not delete species.');
    }
  }

  useEffect(() => {
    const t = setTimeout(() => void load(), 250);
    return () => clearTimeout(t);
  }, [load]);

  // Reset to first page when search/filter changes
  useEffect(() => {
    setOffset(0);
  }, [query, threatenedOnly, missingImages]);

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-xl font-bold text-ink">Species Catalogue</h2>
        <p className="mt-0.5 text-[13px] text-ink-muted">
          Manage the species catalogue shared with the Wildnote Explore app and website.
        </p>
      </div>

      {error && (
        <p role="alert" className="rounded-xl bg-danger-bg px-4 py-3 text-[13px] text-danger">
          {error}
        </p>
      )}

      {/* Toolbar */}
      <Card className="flex flex-wrap items-center gap-3 px-4 py-3">
        <div className="relative flex-1 min-w-52">
          <Search
            size={15}
            className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-ink-muted"
          />
          <input
            type="search"
            placeholder="Search by name, scientific name or ID…"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            className="h-9 w-full rounded-xl border border-line-strong bg-cream pl-9 pr-3 text-[13px] text-ink placeholder:text-ink-muted focus:outline-none focus:ring-2 focus:ring-forest-900/20"
          />
        </div>
        <div className="flex items-center gap-1 rounded-xl border border-line-strong bg-cream p-1">
          {(
            [
              { label: 'All', value: false },
              { label: 'Threatened', value: true },
            ] as const
          ).map(({ label, value }) => (
            <button
              key={label}
              onClick={() => setThreatenedOnly(value)}
              title={value ? 'IUCN Vulnerable, Endangered and Critically Endangered' : 'Every species'}
              className={`rounded-lg px-3 py-1.5 text-[13px] font-medium transition-colors ${
                threatenedOnly === value
                  ? 'bg-forest-900 text-white'
                  : 'text-ink-soft hover:text-ink'
              }`}
            >
              {label}
            </button>
          ))}
        </div>
        <p className="text-[12px] text-ink-muted">
          Threatened = <span className="font-semibold">VU · EN · CR</span> (IUCN)
        </p>
        <label className="flex items-center gap-2 text-[13px] text-ink-soft">
          <input
            type="checkbox"
            checked={missingImages}
            onChange={(event) => setMissingImages(event.target.checked)}
          />
          Missing images
        </label>
        {canCreateSpecies && (
          <Button
            icon={<Plus size={16} />}
            onClick={() => {
              setEditorSpecies(null);
              setEditorOpen(true);
            }}
          >
            Add species
          </Button>
        )}
      </Card>

      {/* Table */}
      <Card className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[820px] text-left">
            <thead>
              <tr className="border-b border-line text-[12px] uppercase tracking-wide text-ink-muted">
                <th className="px-5 py-3 font-semibold">ID</th>
                <th className="px-5 py-3 font-semibold">Image</th>
                <th className="px-5 py-3 font-semibold">Species</th>
                <th className="px-5 py-3 font-semibold">Color</th>
                <th className="px-5 py-3 font-semibold">Status</th>
                <th className="px-5 py-3 font-semibold text-right">Observations</th>
                <th className="px-5 py-3 font-semibold text-right">Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                Array.from({ length: 5 }).map((_, i) => (
                  <tr key={i} className="border-b border-line/70">
                    <td className="px-5 py-3.5" colSpan={7}>
                      <div className="h-6 animate-pulse rounded bg-line/60" />
                    </td>
                  </tr>
                ))
              ) : items.length === 0 ? (
                <tr>
                  <td colSpan={7}>
                    <EmptyState
                      icon={Search}
                      title="No species found"
                      description="Try a different search term or clear the filter."
                    />
                  </td>
                </tr>
              ) : (
                items.map((species) => (
                  <tr
                    key={species.id}
                    className="border-b border-line/70 last:border-0 hover:bg-cream/60 transition-colors"
                  >
                    <td className="px-5 py-3 text-[13px] font-semibold text-ink-muted">
                      {species.id}
                    </td>
                    <td className="px-5 py-3">
                      {species.imageUrl ? (
                        <img src={species.imageUrl} alt="" className="h-11 w-14 rounded-lg border border-line object-cover" />
                      ) : (
                        <span className="flex h-11 w-14 items-center justify-center rounded-lg border border-line bg-cream text-ink-muted">
                          <Trees size={18} />
                        </span>
                      )}
                    </td>
                    <td className="px-5 py-3">
                      <p className="text-[13.5px] font-semibold text-ink">
                        {species.commonName}
                      </p>
                      <p className="text-xs italic text-ink-muted">
                        {species.scientificName}
                      </p>
                    </td>
                    <td className="px-5 py-3">
                      {species.colorHex ? (
                        <span
                          aria-label={`App display color ${species.colorHex}`}
                          title={species.colorHex}
                          className="inline-block h-6 w-6 rounded-full border border-line-strong shadow-inner"
                          style={{ backgroundColor: species.colorHex }}
                        />
                      ) : (
                        <span className="text-xs text-ink-muted">Not set</span>
                      )}
                    </td>
                    <td className="px-5 py-3">
                      <span className="flex items-center gap-1.5">
                        <Badge tone={IUCN_TONE[species.status]}>{species.status}</Badge>
                        <span className="text-[12.5px] text-ink-soft">
                          {IUCN_LABELS[species.status]}
                        </span>
                      </span>
                    </td>
                    <td className="px-5 py-3 text-right text-[13px] font-semibold text-ink">
                      {species.observations.toLocaleString()}
                    </td>
                    <td className="px-5 py-3 text-right">
                      <div className="inline-flex items-center gap-2">
                        {(canEditSpecies || canManageMedia) && (
                          <Button
                            size="sm"
                            variant="secondary"
                            icon={<Pencil size={14} />}
                            loading={loadingSpeciesId === species.id}
                            onClick={() => void editSpecies(species.id)}
                          >
                            {canEditSpecies ? 'Edit' : 'Images'}
                          </Button>
                        )}
                        {canEditSpecies && (
                          <Button
                            size="sm"
                            variant="danger"
                            aria-label={`Delete ${species.commonName}`}
                            onClick={() => void deleteSpecies(species)}
                          >
                            <Trash2 size={14} />
                          </Button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
        <Pagination
          offset={offset}
          limit={PAGE_SIZE}
          total={total}
          count={items.length}
          onChange={setOffset}
        />
      </Card>
      {editorOpen && (
        <SpeciesEditorModal
          open={editorOpen}
          species={editorSpecies}
          canEditSpecies={editorSpecies ? canEditSpecies : canCreateSpecies}
          canManageMedia={canManageMedia}
          onClose={() => setEditorOpen(false)}
          onSaved={() => void load()}
        />
      )}
    </div>
  );
}
