import type { ReactNode } from 'react';

import { Forbidden } from '../../pages/Forbidden';
import { useCan, type Perm } from '../../rbac/permissions';

// Element-level RBAC guard: renders the page only when the signed-in
// role holds `perm`, otherwise the designed 403 screen.
interface RequirePermProps {
  perm: Perm;
  children: ReactNode;
}

export function RequirePerm({ perm, children }: RequirePermProps) {
  const can = useCan();
  return can(perm) ? <>{children}</> : <Forbidden />;
}
