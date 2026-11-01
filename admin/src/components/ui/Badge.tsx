import type { BadgeTone } from '../../types';

const tones: Record<BadgeTone, string> = {
  brand: 'bg-lime-100 text-forest-900',
  ok: 'bg-ok-bg text-ok',
  neutral: 'bg-line text-ink-soft',
  info: 'bg-forest-900/8 text-forest-800',
  warn: 'bg-warn-bg text-warn',
  danger: 'bg-danger-bg text-danger',
};

interface BadgeProps {
  tone?: BadgeTone;
  children: React.ReactNode;
  className?: string;
}

export function Badge({ tone = 'neutral', children, className = '' }: BadgeProps) {
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-semibold whitespace-nowrap ${tones[tone]} ${className}`}
    >
      {children}
    </span>
  );
}
