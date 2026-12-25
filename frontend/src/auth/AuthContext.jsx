import React, { createContext, useContext, useEffect, useState } from "react";
import api from "../api/axios";

const AuthContext = createContext(null);

function readStoredUser() {
  const raw = localStorage.getItem("voiceguard_user") || sessionStorage.getItem("voiceguard_user");
  try { return raw ? JSON.parse(raw) : null; } catch { return null; }
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(readStoredUser);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    const verifySession = async () => {
      const token = localStorage.getItem("voiceguard_access_token") || sessionStorage.getItem("voiceguard_access_token");
      if (!token) {
        if (active) {
          setUser(null);
          setLoading(false);
        }
        return;
      }
      try {
        const response = await api.get("/auth/me");
        if (active) setUser(response.data.user);
      } catch {
        localStorage.removeItem("voiceguard_access_token");
        localStorage.removeItem("voiceguard_user");
        sessionStorage.removeItem("voiceguard_access_token");
        sessionStorage.removeItem("voiceguard_user");
        if (active) setUser(null);
      } finally {
        if (active) setLoading(false);
      }
    };
    verifySession();
    return () => { active = false; };
  }, []);

  const login = (accessToken, loggedInUser, remember) => {
    localStorage.removeItem("voiceguard_access_token");
    localStorage.removeItem("voiceguard_user");
    sessionStorage.removeItem("voiceguard_access_token");
    sessionStorage.removeItem("voiceguard_user");
    const storage = remember ? localStorage : sessionStorage;
    storage.setItem("voiceguard_access_token", accessToken);
    storage.setItem("voiceguard_user", JSON.stringify(loggedInUser));
    setUser(loggedInUser);
  };

  const logout = () => {
    localStorage.removeItem("voiceguard_access_token");
    localStorage.removeItem("voiceguard_user");
    sessionStorage.removeItem("voiceguard_access_token");
    sessionStorage.removeItem("voiceguard_user");
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
