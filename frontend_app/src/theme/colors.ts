// Bảng màu lấy từ Figma Auth design (auth.jpg) + palette dự án trong PDF
export const colors = {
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

export type ColorName = keyof typeof colors;
