// useRequireAuth
import { useAuthStore } from '../store/authStore';

export function useRequireAuth(): (reason?: 'scan' | 'community') => boolean {
  const isGuest = useAuthStore((s) => s.guest);
  const setPaywallOpen = useAuthStore((s) => s.setPaywallOpen);

  return (reason) => {
    if (isGuest) {
      setPaywallOpen(true, reason ?? 'community');
      return false;
    }
    return true;
  };
}
