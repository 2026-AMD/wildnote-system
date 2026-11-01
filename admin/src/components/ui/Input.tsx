import type { InputHTMLAttributes, ReactNode, SelectHTMLAttributes, TextareaHTMLAttributes } from 'react';

interface FieldWrapperProps {
  label?: string;
  hint?: string;
  error?: string;
  children: ReactNode;
}

export function FieldWrapper({ label, hint, error, children }: FieldWrapperProps) {
  return (
    <label className="block">
      {label && (
        <span className="block text-[13px] font-medium text-ink-soft mb-1.5">{label}</span>
      )}
      {children}
      {hint && !error && <span className="block text-xs text-ink-muted mt-1">{hint}</span>}
      {error && <span className="block text-xs text-danger mt-1">{error}</span>}
    </label>
  );
}

const controlBase =
  'w-full h-10 rounded-xl border bg-panel px-3.5 text-sm text-ink placeholder:text-ink-muted transition-colors focus:outline-none focus:ring-2 focus:ring-forest-900/20';

function controlStyle(error?: boolean, hasIconLeft?: boolean) {
  const pad = hasIconLeft ? 'pl-10' : '';
  return error
    ? `${controlBase} border-danger ${pad}`
    : `${controlBase} border-line-strong hover:border-ink-muted ${pad}`;
}

interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  hint?: string;
  error?: string;
  iconLeft?: ReactNode;
}

export function Input({ label, hint, error, iconLeft, className = '', ...rest }: InputProps) {
  return (
    <FieldWrapper label={label} hint={hint} error={error}>
      <span className="relative block">
        {iconLeft && (
          <span className="absolute left-3.5 top-1/2 -translate-y-1/2 text-ink-muted pointer-events-none">
            {iconLeft}
          </span>
        )}
        <input className={`${controlStyle(!!error, !!iconLeft)} ${className}`} {...rest} />
      </span>
    </FieldWrapper>
  );
}

interface TextareaProps extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  label?: string;
  hint?: string;
  error?: string;
}

export function Textarea({ label, hint, error, className = '', ...rest }: TextareaProps) {
  return (
    <FieldWrapper label={label} hint={hint} error={error}>
      <textarea
        className={`${controlStyle(!!error)} h-auto min-h-24 py-2.5 resize-y ${className}`}
        {...rest}
      />
    </FieldWrapper>
  );
}

interface SelectProps extends SelectHTMLAttributes<HTMLSelectElement> {
  label?: string;
  hint?: string;
  error?: string;
}

export function Select({ label, hint, error, className = '', children, ...rest }: SelectProps) {
  return (
    <FieldWrapper label={label} hint={hint} error={error}>
      <select className={`${controlStyle(!!error)} appearance-none pr-9 ${className}`} {...rest}>
        {children}
      </select>
    </FieldWrapper>
  );
}
