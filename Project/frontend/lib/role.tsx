"use client";

import { createContext, useCallback, useContext, useMemo, useSyncExternalStore } from "react";

export const ROLES = ["official", "researcher", "public"] as const;
export type Role = (typeof ROLES)[number];

const STORAGE_KEY = "bhuvistara-role";

type RoleContextValue = { role: Role; setRole: (role: Role) => void; detailed: boolean };

const RoleContext = createContext<RoleContextValue>({ role: "researcher", setRole: () => undefined, detailed: true });

const listeners = new Set<() => void>();

function isRole(value: string | null): value is Role {
  return value !== null && (ROLES as readonly string[]).includes(value);
}

function subscribe(callback: () => void) {
  listeners.add(callback);
  window.addEventListener("storage", callback);
  return () => {
    listeners.delete(callback);
    window.removeEventListener("storage", callback);
  };
}

function getSnapshot(): Role {
  const stored = window.localStorage.getItem(STORAGE_KEY);
  return isRole(stored) ? stored : "researcher";
}

function getServerSnapshot(): Role {
  return "researcher";
}

export function RoleProvider({ children }: { children: React.ReactNode }) {
  const role = useSyncExternalStore(subscribe, getSnapshot, getServerSnapshot);

  const setRole = useCallback((next: Role) => {
    window.localStorage.setItem(STORAGE_KEY, next);
    listeners.forEach((listener) => listener());
  }, []);

  const value = useMemo(() => ({ role, setRole, detailed: role !== "public" }), [role, setRole]);
  return <RoleContext.Provider value={value}>{children}</RoleContext.Provider>;
}

export function useRole(): RoleContextValue {
  return useContext(RoleContext);
}
