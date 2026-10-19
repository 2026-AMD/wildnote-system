import { devDriver } from './devDriver';
import { liveDriver } from './liveDriver';
import { AuthDriver } from './types';

// Backend chưa xong → mặc định dùng DevDriver. Khi service_auth chạy:
// set EXPO_PUBLIC_USE_MOCK=0 và EXPO_PUBLIC_API_URL=http://<host>:<port>
export const isDevDriver = process.env.EXPO_PUBLIC_USE_MOCK !== '0';

export const authDriver: AuthDriver = isDevDriver ? devDriver : liveDriver;

export { getDevOtpHint } from './devDriver';
export type { AuthDriver, RegisterInput } from './types';
