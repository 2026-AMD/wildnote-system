import { useState, type ChangeEvent, type FormEvent } from 'react';
import { ImagePlus, Trash2 } from 'lucide-react';

import { driver } from '../../api/drivers';
import { Button } from '../ui/Button';
import { Input, Select, Textarea } from '../ui/Input';
import { Modal } from '../ui/Modal';
import type { IucnStatus, Species, SpeciesInput, SpeciesMedia } from '../../types';

const EMPTY_FORM: SpeciesInput = {
  speciesKey: '',
  commonName: '',
  scientificName: '',
  localName: '',
  colorDescription: '',
  colorHex: null,
  habitatDescription: '',
  distributionDescription: '',
  warningText: '',
  description: '',
  conservationStatus: null,
};

interface SpeciesEditorModalProps {
  open: boolean;
  species: Species | null;
  canEditSpecies: boolean;
  canManageMedia: boolean;
  onClose: () => void;
  onSaved: () => void;
}

export function SpeciesEditorModal({
  open,
  species,
  canEditSpecies,
  canManageMedia,
  onClose,
  onSaved,
}: SpeciesEditorModalProps) {
  const [form, setForm] = useState<SpeciesInput>(() => species ? {
    speciesKey: species.id,
    commonName: species.commonName,
    scientificName: species.scientificName,
    localName: species.localName ?? '',
    colorDescription: species.colorDescription ?? '',
    colorHex: species.colorHex ?? null,
    habitatDescription: species.habitatDescription ?? '',
    distributionDescription: species.distributionDescription ?? '',
    warningText: species.warningText ?? '',
    description: species.description ?? '',
    conservationStatus: species.status === 'Unknown' ? null : species.status,
  } : EMPTY_FORM);
  const [currentSpecies, setCurrentSpecies] = useState<Species | null>(species);
  const [images, setImages] = useState<SpeciesMedia[]>(species?.media ?? []);
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [altText, setAltText] = useState('');
  const [photographer, setPhotographer] = useState('');
  const [licenseName, setLicenseName] = useState('');
  const [saving, setSaving] = useState(false);
  const [removingImage, setRemovingImage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  function update<K extends keyof SpeciesInput>(key: K, value: SpeciesInput[K]) {
    setForm((current) => ({ ...current, [key]: value }));
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    setError(null);
    let recordSaved = false;
    try {
      const input: SpeciesInput = {
        ...form,
        speciesKey: form.speciesKey.trim().toLowerCase(),
        commonName: form.commonName.trim(),
        scientificName: form.scientificName?.trim() || null,
        localName: form.localName?.trim() || null,
        colorDescription: form.colorDescription?.trim() || null,
        habitatDescription: form.habitatDescription?.trim() || null,
        distributionDescription: form.distributionDescription?.trim() || null,
        warningText: form.warningText?.trim() || null,
        description: form.description?.trim() || null,
        conservationStatus: form.conservationStatus === 'Unknown' ? null : form.conservationStatus,
      };
      if (currentSpecies && !canEditSpecies && !imageFile) return;
      const saved = currentSpecies
        ? canEditSpecies
          ? await driver.updateSpecies(currentSpecies.id, input)
          : currentSpecies
        : await driver.createSpecies(input);
      setCurrentSpecies(saved);
      recordSaved = true;
      if (imageFile) {
        if (!canManageMedia) throw new Error('You do not have permission to manage species images.');
        const media = await driver.uploadSpeciesImage(saved.id, imageFile, {
          altText: altText.trim() || null,
          photographer: photographer.trim() || null,
          licenseName: licenseName.trim() || null,
        });
        setImages((current) => [media, ...current]);
      }
      onSaved();
      onClose();
    } catch (err) {
      if (recordSaved) onSaved();
      const message = err instanceof Error ? err.message : 'Could not save this species.';
      setError(recordSaved ? `Species details were saved, but the image could not be uploaded: ${message}` : message);
    } finally {
      setSaving(false);
    }
  }

  async function removeImage(media: SpeciesMedia) {
    if (!canManageMedia || !currentSpecies || !window.confirm('Delete this species image?')) return;
    setRemovingImage(media.id);
    setError(null);
    try {
      await driver.deleteSpeciesImage(currentSpecies.id, media.id);
      setImages((current) => current.filter((item) => item.id !== media.id));
      onSaved();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not delete the species image.');
    } finally {
      setRemovingImage(null);
    }
  }

  const input = (key: keyof SpeciesInput) =>
    (event: ChangeEvent<HTMLInputElement>) => update(key, event.target.value);
  const textarea = (key: keyof SpeciesInput) =>
    (event: ChangeEvent<HTMLTextAreaElement>) => update(key, event.target.value);

  return (
    <Modal
      open={open}
      title={currentSpecies ? `Edit ${currentSpecies.commonName}` : 'Add species'}
      onClose={onClose}
      width="max-w-3xl"
      footer={(
        <>
          <Button type="button" variant="ghost" onClick={onClose}>Cancel</Button>
          <Button
            type="submit"
            form="species-editor-form"
            loading={saving}
            disabled={
              currentSpecies
                ? !canEditSpecies && !(canManageMedia && imageFile)
                : !canEditSpecies || !form.commonName.trim() || !/^[a-z0-9][a-z0-9_-]*$/.test(form.speciesKey.trim())
            }
          >
            {currentSpecies ? canEditSpecies ? 'Save changes' : 'Upload image' : 'Create species'}
          </Button>
        </>
      )}
    >
      <form id="species-editor-form" onSubmit={(event) => void onSubmit(event)} className="max-h-[70vh] space-y-4 overflow-y-auto pr-1">
        {error && (
          <p role="alert" className="rounded-xl bg-danger-bg px-3.5 py-2.5 text-[13px] text-danger">
            {error}
          </p>
        )}
        <div className="grid gap-4 sm:grid-cols-2">
          <Input
            label="Species ID"
            value={form.speciesKey}
            onChange={input('speciesKey')}
            required
            disabled={!!currentSpecies}
            pattern="[a-z0-9][a-z0-9_-]*"
            hint="Lowercase letters, numbers, hyphens or underscores."
          />
          <Input label="Common name" value={form.commonName} onChange={input('commonName')} required maxLength={255} disabled={!canEditSpecies} />
          <Input label="Scientific name" value={form.scientificName ?? ''} onChange={input('scientificName')} maxLength={255} disabled={!canEditSpecies} />
          <Input label="Local name" value={form.localName ?? ''} onChange={input('localName')} maxLength={255} disabled={!canEditSpecies} />
          <Select
            label="Conservation status"
            value={form.conservationStatus ?? 'Unknown'}
            disabled={!canEditSpecies}
            onChange={(event) => update(
              'conservationStatus',
              event.target.value === 'Unknown' ? null : event.target.value as IucnStatus,
            )}
          >
            <option value="Unknown">Not assessed</option>
            <option value="LC">Least Concern</option>
            <option value="NT">Near Threatened</option>
            <option value="VU">Vulnerable</option>
            <option value="EN">Endangered</option>
            <option value="CR">Critically Endangered</option>
            <option value="EW">Extinct in the Wild</option>
            <option value="EX">Extinct</option>
          </Select>
          <Input label="Color / identifying features" value={form.colorDescription ?? ''} onChange={input('colorDescription')} disabled={!canEditSpecies} />
          <label className="block">
            <span className="mb-1.5 block text-[13px] font-medium text-ink-soft">App display color</span>
            <span className="flex items-center gap-2">
              <span className="relative h-10 w-10 shrink-0">
                <span
                  aria-hidden="true"
                  className="absolute inset-0 rounded-full border border-line-strong shadow-inner"
                  style={{ backgroundColor: form.colorHex || '#FFFFFF' }}
                />
                <input
                  aria-label="App display color"
                  type="color"
                  value={form.colorHex || '#FFFFFF'}
                  onChange={(event) => update('colorHex', event.target.value)}
                  disabled={!canEditSpecies}
                  className="absolute inset-0 h-full w-full cursor-pointer rounded-full opacity-0 disabled:cursor-not-allowed"
                />
              </span>
              <span className="font-mono text-xs uppercase text-ink-muted">
                {form.colorHex || 'Select a color'}
              </span>
            </span>
            <span className="mt-1 block text-xs text-ink-muted">This swatch is shown in the client app.</span>
          </label>
        </div>
        <Textarea label="Description" value={form.description ?? ''} onChange={textarea('description')} disabled={!canEditSpecies} />
        <Textarea label="Habitat" value={form.habitatDescription ?? ''} onChange={textarea('habitatDescription')} disabled={!canEditSpecies} />
        <Textarea label="Distribution / location" value={form.distributionDescription ?? ''} onChange={textarea('distributionDescription')} disabled={!canEditSpecies} />
        <Textarea label="Safety warning" value={form.warningText ?? ''} onChange={textarea('warningText')} disabled={!canEditSpecies} />

        <section className="space-y-3 rounded-xl border border-line p-4">
          <div className="flex items-center gap-2 text-sm font-semibold text-ink">
            <ImagePlus size={17} /> Species images
          </div>
          {images.length > 0 && (
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
              {images.map((image) => (
                <div key={image.id} className="overflow-hidden rounded-lg border border-line">
                  <img src={image.imageUrl} alt={image.altText ?? ''} className="h-28 w-full object-cover" />
                  <div className="flex items-start justify-between gap-2 p-2">
                    <div className="min-w-0 text-xs text-ink-muted">
                      <p className="truncate">{image.altText?.split(' — Source: ')[0] || 'Species photo'}</p>
                      {(image.photographer || image.licenseName) && (
                        <p className="truncate" title={`${image.photographer ?? ''} · ${image.licenseName ?? ''}`}>
                          {[image.photographer, image.licenseName].filter(Boolean).join(' · ')}
                        </p>
                      )}
                      {image.altText?.includes(' — Source: https://commons.wikimedia.org/wiki/') && (
                        <a
                          href={image.altText.split(' — Source: ')[1]}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="text-forest-900 underline"
                        >
                          Wikimedia source
                        </a>
                      )}
                    </div>
                    {canManageMedia && <Button
                      type="button"
                      size="sm"
                      variant="danger"
                      aria-label="Delete image"
                      loading={removingImage === image.id}
                      disabled={removingImage !== null}
                      onClick={() => void removeImage(image)}
                    >
                      <Trash2 size={13} />
                    </Button>}
                  </div>
                </div>
              ))}
            </div>
          )}
          {canManageMedia && <Input
            label={currentSpecies ? 'Add image' : 'Image to upload after creating'}
            type="file"
            accept="image/jpeg,image/png,image/webp,image/gif"
            onChange={(event) => setImageFile(event.target.files?.[0] ?? null)}
            hint="JPG, PNG, WebP or GIF; maximum 10 MB."
          />}
          {canManageMedia && <div className="grid gap-4 sm:grid-cols-3">
            <Input label="Image description" value={altText} onChange={(event) => setAltText(event.target.value)} maxLength={500} />
            <Input label="Photographer" value={photographer} onChange={(event) => setPhotographer(event.target.value)} maxLength={255} />
            <Input label="License" value={licenseName} onChange={(event) => setLicenseName(event.target.value)} maxLength={100} />
          </div>}
        </section>
      </form>
    </Modal>
  );
}
