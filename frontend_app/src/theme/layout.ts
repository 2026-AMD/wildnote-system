export const spacing = {
  xs: 4,
  sm: 8,
  md: 12,
  lg: 16,
  xl: 20,
  xxl: 24,
  xxxl: 32,
  huge: 40,
} as const;

export const radius = {
  sm: 8,
  md: 12,
  lg: 14,
  xl: 20,
  xxl: 28,
  pill: 999,
} as const;

export const sizes = {
  screenPaddingX: 24,
  buttonHeight: 52,
  inputHeight: 52,
  otpBox: 56,
  iconCircle: 72,
  touchMin: 44,
  /** Cột nội dung tối đa — màn rộng (tablet) tự thu về cột giữa, phone giữ nguyên */
  maxContentWidth: 480,
  /** Hàng OTP tối đa — thu trên máy hẹp để không tràn */
  maxOtpRowWidth: 400,
} as const;

/**
 * Tính size 1 ô OTP theo width màn hình.
 * Giữ touch target >= 44dp, không vượt design 56dp trên máy to.
 */
export function calcOtpBoxSize(
  screenWidth: number,
  length: number,
  gap: number,
): number {
  const usable = Math.min(
    screenWidth - sizes.screenPaddingX * 2,
    sizes.maxOtpRowWidth,
  );
  const box = Math.floor((usable - gap * (length - 1)) / length);
  return Math.min(sizes.otpBox, Math.max(sizes.touchMin, box));
}

export const shadows = {
  card: {
    shadowColor: '#034001',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.08,
    shadowRadius: 12,
    elevation: 3,
  },
  button: {
    shadowColor: '#034001',
    shadowOffset: { width: 0, height: 6 },
    shadowOpacity: 0.18,
    shadowRadius: 10,
    elevation: 5,
  },
} as const;
