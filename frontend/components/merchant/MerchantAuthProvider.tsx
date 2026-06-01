"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";

import {
  fetchMerchantMe,
  merchantLogin,
} from "@/lib/merchant-api-client";
import {
  clearMerchantAuth,
  getMerchantToken,
  getStoredMerchant,
  saveMerchantAuth,
} from "@/lib/merchant-auth-storage";
import type { User } from "@/types/user";

interface MerchantAuthContextValue {
  merchant: User | null;
  loading: boolean;
  login: (username: string, password: string) => Promise<void>;
  logout: () => void;
}

const MerchantAuthContext = createContext<MerchantAuthContextValue | null>(
  null,
);

export function MerchantAuthProvider({ children }: { children: React.ReactNode }) {
  const [merchant, setMerchant] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const stored = getStoredMerchant();
    if (stored && getMerchantToken()) {
      setMerchant(stored);
      void fetchMerchantMe()
        .then((me) => {
          setMerchant(me);
          saveMerchantAuth(getMerchantToken()!, me);
        })
        .catch(() => {
          clearMerchantAuth();
          setMerchant(null);
        })
        .finally(() => setLoading(false));
    } else {
      setLoading(false);
    }
  }, []);

  const login = useCallback(async (username: string, password: string) => {
    const res = await merchantLogin(username, password);
    saveMerchantAuth(res.access_token, res.user);
    setMerchant(res.user);
  }, []);

  const logout = useCallback(() => {
    clearMerchantAuth();
    setMerchant(null);
  }, []);

  const value = useMemo(
    () => ({ merchant, loading, login, logout }),
    [merchant, loading, login, logout],
  );

  return (
    <MerchantAuthContext.Provider value={value}>
      {children}
    </MerchantAuthContext.Provider>
  );
}

export function useMerchantAuth() {
  const ctx = useContext(MerchantAuthContext);
  if (!ctx) {
    throw new Error("useMerchantAuth must be used within MerchantAuthProvider");
  }
  return ctx;
}
