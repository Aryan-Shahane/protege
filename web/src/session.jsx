// Signed-in user state, shared through React context.
import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, getToken, setToken } from "./api.js";

const SessionContext = createContext(null);

export function SessionProvider({ children }) {
  const [user, setUser] = useState(undefined); // undefined = still checking

  useEffect(() => {
    if (!getToken()) {
      setUser(null);
      return;
    }
    let cancelled = false;
    let timer;
    const check = () =>
      api("/auth/me")
        .then((u) => !cancelled && setUser(u))
        .catch((err) => {
          if (cancelled) return;
          if (err.status === 401) {
            setToken(null);
            setUser(null);
          } else {
            // Server briefly unreachable: keep the sign-in and try again.
            timer = setTimeout(check, 2000);
          }
        });
    check();
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, []);

  const signIn = useCallback(({ token, user }) => {
    setToken(token);
    setUser(user);
  }, []);

  const signOut = useCallback(async () => {
    try {
      await api("/auth/signout", { method: "POST" });
    } finally {
      setToken(null);
      setUser(null);
    }
  }, []);

  const refreshUser = useCallback(() => api("/auth/me").then(setUser), []);

  return (
    <SessionContext.Provider value={{ user, signIn, signOut, refreshUser }}>{children}</SessionContext.Provider>
  );
}

export function useSession() {
  return useContext(SessionContext);
}
