// onGlass
import { createContext, ReactNode, useContext } from 'react';

const OnGlassContext = createContext(false);

export function OnGlassProvider({ children }: { children: ReactNode }) {
  return <OnGlassContext.Provider value>{children}</OnGlassContext.Provider>;
}

export function useOnGlass(): boolean {
  return useContext(OnGlassContext);
}
