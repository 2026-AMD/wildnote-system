import { devDriver } from './devDriver';
import { liveDriver } from './liveDriver';
import { AuthDriver } from './types';

export const isDevDriver = process.env.EXPO_PUBLIC_USE_MOCK === '1';

export const authDriver: AuthDriver = isDevDriver ? devDriver : liveDriver;

export { getDevOtpHint } from './devDriver';
export type { AuthDriver, RegisterInput } from './types';
