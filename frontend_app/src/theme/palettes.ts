// palettes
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

export type ThemeColors = { [K in keyof typeof lightColors]: string };

export const animalLightColors: ThemeColors = {
  bg: '#FFF8F2',
  primary: '#8B5E3C',
  primaryPressed: '#6F4E32',
  primarySoft: '#F5E6D9',
  onPrimary: '#FFFFFF',

  primaryLight: '#DCC7B2',
  onPrimaryLight: '#5A3E2B',
  accentSoft: '#FBE8DD',
  accent: '#E07A5F',
  lime: '#C9A57E',
  olive: '#A67C52',

  surface: '#FFFFFF',
  border: '#E6DCCB',
  borderFocused: '#C9A57E',

  textPrimary: '#3E2F23',
  textSecondary: '#6B5B4D',
  textMuted: '#9A8B7A',
  textOnDark: '#F5EDE6',

  success: '#8B5E3C',
  successBg: '#F8EDE4',
  error: '#C65D4A',
  errorBg: '#FDE8E6',
  warning: '#D4A373',

  disabled: '#C98A66',
  disabledText: '#E8E1D9',
  skeleton: '#F2E8DC',
  overlay: 'rgba(198, 164, 120, 0.55)',
};

export const animalDarkColors: ThemeColors = {
  bg: '#1F1A16',
  primary: '#cbb799',
  primaryPressed: '#6F4E32',
  primarySoft: '#5A4330',
  onPrimary: '#FFFFFF',

  primaryLight: '#4A382E',
  onPrimaryLight: '#E8DCCB',
  accentSoft: '#3B2E24',
  accent: '#A67052',
  lime: '#6B503A',
  olive: '#8B6B48',

  surface: '#2A231D',
  border: '#a07856',
  borderFocused: '#8B5E3C',

  textPrimary: '#E8DCCB',
  textSecondary: '#C9B8A6',
  textMuted: '#cbb799d2',
  textOnDark: '#F5EDE6',

  success: '#8B6B4A',
  successBg: '#3B2E24',
  error: '#C65D4A',
  errorBg: '#3B2E24',
  warning: '#D4A373',

  disabled: '#6B5B4D',
  disabledText: '#8B7A6A',
  skeleton: '#3B3228',
  overlay: 'rgba(139, 94, 60, 0.55)',
};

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
