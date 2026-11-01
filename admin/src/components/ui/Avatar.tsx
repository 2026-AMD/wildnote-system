import { UserRound } from 'lucide-react';
import { useEffect, useState } from 'react';

interface AvatarProps {
  name: string;
  src?: string | null;
  size?: number;
  className?: string;
}

// Deterministic soft-green avatar with initials, matching the design's
// colored circles in user tables.
const shades = ['#1d7a17', '#5b7306', '#97bf04', '#14630f', '#0a5207'];

function initials(name: string): string {
  return name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((w) => w[0]?.toUpperCase() ?? '')
    .join('');
}

function shadeFor(name: string): string {
  let hash = 0;
  for (let i = 0; i < name.length; i++) hash = (hash * 31 + name.charCodeAt(i)) % 9973;
  return shades[hash % shades.length];
}

export function Avatar({ name, src, size = 36, className = '' }: AvatarProps) {
  const [imageFailed, setImageFailed] = useState(false);
  const hasName = name.trim().length > 0;
  useEffect(() => setImageFailed(false), [src]);
  return (
    <span
      className={`inline-flex items-center justify-center rounded-full shrink-0 ${className}`}
      style={{
        width: size,
        height: size,
        background: hasName ? shadeFor(name) : '#c8d8b0',
        overflow: 'hidden',
      }}
    >
      {src && !imageFailed ? (
        <img
          src={src}
          alt={`${name || 'User'} profile`}
          className="h-full w-full object-cover"
          onError={() => setImageFailed(true)}
        />
      ) : hasName ? (
        <span
          className="font-semibold text-white"
          style={{ fontSize: Math.max(10, size * 0.36) }}
        >
          {initials(name)}
        </span>
      ) : (
        <UserRound size={size * 0.5} color="#ffffff" />
      )}
    </span>
  );
}
