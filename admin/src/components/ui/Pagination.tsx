import { ChevronLeft, ChevronRight } from 'lucide-react';

interface PaginationProps {
  offset: number;
  limit: number;
  total?: number;
  count: number;
  onChange: (offset: number) => void;
}

export function Pagination({ offset, limit, total, count, onChange }: PaginationProps) {
  const page = Math.floor(offset / limit) + 1;
  const hasPrev = offset > 0;
  // Live API has no total — assume a next page when the page is full.
  const hasNext = total !== undefined ? offset + count < total : count === limit;
  const lastPage = total !== undefined ? Math.max(1, Math.ceil(total / limit)) : undefined;

  return (
    <div className="flex items-center justify-between px-5 py-3 border-t border-line">
      <span className="text-[13px] text-ink-muted">
        Showing {count === 0 ? 0 : offset + 1}–{offset + count}
        {total !== undefined ? ` of ${total.toLocaleString()}` : '+'}
      </span>
      <div className="flex items-center gap-2">
        {lastPage !== undefined && (
          <span className="text-[13px] text-ink-muted mr-1">
            Page {page} / {lastPage}
          </span>
        )}
        <button
          className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-line-strong text-ink-soft disabled:opacity-40 hover:bg-cream transition-colors"
          disabled={!hasPrev}
          onClick={() => onChange(Math.max(0, offset - limit))}
          aria-label="Previous page"
        >
          <ChevronLeft size={16} />
        </button>
        <button
          className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-line-strong text-ink-soft disabled:opacity-40 hover:bg-cream transition-colors"
          disabled={!hasNext}
          onClick={() => onChange(offset + limit)}
          aria-label="Next page"
        >
          <ChevronRight size={16} />
        </button>
      </div>
    </div>
  );
}
