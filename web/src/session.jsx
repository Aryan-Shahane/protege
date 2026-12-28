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
    api("/auth/me")
      .then(setUser)
      .catch(() => {
        setToken(null);
        setUser(null);
      });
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
