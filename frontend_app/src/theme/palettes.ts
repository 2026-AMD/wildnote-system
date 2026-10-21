// palettes — bảng màu 2 theme: light (Figma Auth, GIỮ NGUYÊN) + dark "Night Forest"
export type ThemeMode = 'light' | 'dark' | 'system';

export const lightColors = {
  bg: '#F7FAF1',
  primary: '#034001',
  primaryPressed: '#022F00',
  primarySoft: '#044002',
  onPrimary: '#FFFFFF',

  primaryLight: '#DDF2AE',
  onPrimaryLight: '#034001',
  accentSoft: '#E9F2C9',
  accent: '#B4D966',
  lime: '#97BF04',
  olive: '#5B7306',

  surface: '#FFFFFF',
  border: '#DCE5D4',
  borderFocused: '#034001',

  textPrimary: '#16361E',
  textSecondary: '#667062',
  textMuted: '#8A9584',
  textOnDark: '#FFFFFF',

  success: '#5B7306',
  successBg: '#E9F2C9',
  error: '#C24E3E',
  errorBg: '#F9E7E3',
  warning: '#A66249',

  disabled: '#A9B79E',
  disabledText: '#EDF1E8',
  skeleton: '#E7EDDF',
  overlay: 'rgba(3, 64, 1, 0.55)',
} as const;

/** Tên token giữ nguyên giữa 2 theme; type widened về string để gán dark */
export type ThemeColors = { [K in keyof typeof lightColors]: string };

export const darkColors: ThemeColors = {
  bg: '#0B140C',
  primary: '#97BF04',
  primaryPressed: '#7FA603',
  primarySoft: '#1E3B1F',
  onPrimary: '#034001',

  primaryLight: '#1F3B21',
  onPrimaryLight: '#B8DC3D',
  accentSoft: '#163018',
  accent: '#6E8F30',
  lime: '#97BF04',
  olive: '#A9C94A',

  surface: '#162417',
  border: '#2C3F2D',
  borderFocused: '#97BF04',

  textPrimary: '#E8F2E4',
  textSecondary: '#A3B3A0',
  textMuted: '#7C8C79',
  textOnDark: '#FFFFFF',

  success: '#A9C94A',
  successBg: '#1E3B1F',
  error: '#E8705E',
  errorBg: '#3A1D18',
  warning: '#D08A6E',

  disabled: '#3A4A3B',
  disabledText: '#6E7F6D',
  skeleton: '#1E2E20',
  overlay: 'rgba(0, 0, 0, 0.6)',
};

export function resolveMode(
  mode: ThemeMode,
  systemScheme: string | null | undefined,
): 'light' | 'dark' {
  if (mode === 'system') return systemScheme === 'dark' ? 'dark' : 'light';
  return mode;
}
