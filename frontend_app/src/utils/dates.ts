// dates — tiện ích ngày/giờ thật cho journal + calendar

const MONTHS_SHORT = [
  'Jan',
  'Feb',
  'Mar',
  'Apr',
  'May',
  'Jun',
  'Jul',
  'Aug',
  'Sep',
  'Oct',
  'Nov',
  'Dec',
];

const MONTHS_FULL = [
  'January',
  'February',
  'March',
  'April',
  'May',
  'June',
  'July',
  'August',
  'September',
  'October',
  'November',
  'December',
];

export const WEEKDAY_LETTERS = ['M', 'T', 'W', 'T', 'F', 'S', 'S'];

/** 'Oct 19, 2026 - 09:41 AM' */
export function formatObservationDate(d: Date): string {
  const hh24 = d.getHours();
  const ampm = hh24 < 12 ? 'AM' : 'PM';
  const hh = hh24 % 12 === 0 ? 12 : hh24 % 12;
  const mm = String(d.getMinutes()).padStart(2, '0');
  return `${MONTHS_SHORT[d.getMonth()]} ${d.getDate()}, ${d.getFullYear()} - ${String(hh).padStart(2, '0')}:${mm} ${ampm}`;
}

/** '19 October 2026' */
export function formatLongDate(d: Date): string {
  return `${d.getDate()} ${MONTHS_FULL[d.getMonth()]} ${d.getFullYear()}`;
}

/** 'Observations on Oct 12' — dùng cho tiêu đề list theo ngày đã chọn */
export function formatSelectedDayTitle(d: Date, isToday: boolean): string {
  return isToday
    ? "Today's Observations"
    : `Observations on ${MONTHS_SHORT[d.getMonth()]} ${d.getDate()}`;
}

/**
 * Parse ngày từ createdAt (ISO) hoặc chuỗi hiển thị cũ
 * ('Oct 10, 2026 - 11:36 PM'). Trả null nếu không parse được.
 */
export function parseObservationDate(
  dateStr?: string,
  createdAt?: string,
): Date | null {
  if (createdAt) {
    const d = new Date(createdAt);
    return Number.isNaN(d.getTime()) ? null : d;
  }
  if (!dateStr) return null;
  const normalized = dateStr.replace(' - ', ' ');
  const d = new Date(normalized);
  return Number.isNaN(d.getTime()) ? null : d;
}

export function startOfDay(d: Date): Date {
  return new Date(d.getFullYear(), d.getMonth(), d.getDate());
}

export function isSameDay(a: Date, b: Date): boolean {
  return (
    a.getFullYear() === b.getFullYear() &&
    a.getMonth() === b.getMonth() &&
    a.getDate() === b.getDate()
  );
}

export function dayKey(d: Date): string {
  return `${d.getFullYear()}-${d.getMonth() + 1}-${d.getDate()}`;
}

export function monthLabel(d: Date): string {
  return `${MONTHS_FULL[d.getMonth()]} ${d.getFullYear()}`;
}

export function daysInMonth(year: number, month: number): number {
  return new Date(year, month + 1, 0).getDate();
}

/** Offset ô trống đầu lưới (Mon = 0) */
export function mondayOffset(year: number, month: number): number {
  return (new Date(year, month, 1).getDay() + 6) % 7;
}
