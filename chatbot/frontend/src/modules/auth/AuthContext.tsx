import {
  PropsWithChildren,
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";

import { setAuthToken } from "../../lib/api-client";
import {
  AuthResponse,
  LoginPayload,
  UpdateProfilePayload,
  UserProfile,
  fetchProfile,
  login as loginRequest,
  logout as logoutRequest,
  updateProfile,
} from "./api";

interface AuthContextValue {
  user: UserProfile | null;
  token: string | null;
  loading: boolean;
  login: (payload: LoginPayload) => Promise<void>;
  logout: () => Promise<void>;
  refreshProfile: () => Promise<void>;
  updateUserProfile: (payload: UpdateProfilePayload) => Promise<UserProfile>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

const STORAGE_KEY = "vibe-chatbot-token";

export function AuthProvider({ children }: PropsWithChildren) {
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState(true);

  const applyAuth = useCallback((auth: AuthResponse) => {
    const nextToken = auth.token.access_token;
    setToken(nextToken);
    setUser(auth.profile);
    localStorage.setItem(STORAGE_KEY, nextToken);
    setAuthToken(nextToken);
  }, []);

  const loadProfile = useCallback(async () => {
    try {
      const profile = await fetchProfile();
      setUser(profile);
    } catch (error) {
      console.error("Failed to refresh profile", error);
      setUser(null);
      setToken(null);
      localStorage.removeItem(STORAGE_KEY);
      setAuthToken(null);
      throw error;
    }
  }, []);

  const login = useCallback(
    async (payload: LoginPayload) => {
      const auth = await loginRequest(payload);
      applyAuth(auth);
    },
    [applyAuth],
  );

  const logout = useCallback(async () => {
    try {
      await logoutRequest();
    } catch (error) {
      console.warn("Logout call failed", error);
    } finally {
      setUser(null);
      setToken(null);
      localStorage.removeItem(STORAGE_KEY);
      setAuthToken(null);
    }
  }, []);

  const refreshProfile = useCallback(async () => {
    await loadProfile();
  }, [loadProfile]);

  const updateUserProfile = useCallback(
    async (payload: UpdateProfilePayload) => {
      const profile = await updateProfile(payload);
      setUser(profile);
      return profile;
    },
    [],
  );

  useEffect(() => {
    const storedToken = localStorage.getItem(STORAGE_KEY);
    if (!storedToken) {
      setLoading(false);
      return;
    }

    setAuthToken(storedToken);
    setToken(storedToken);

    loadProfile()
      .catch(() => {
        // Already handled in loadProfile
      })
      .finally(() => setLoading(false));
  }, [loadProfile]);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      token,
      loading,
      login,
      logout,
      refreshProfile,
      updateUserProfile,
    }),
    [user, token, loading, login, logout, refreshProfile, updateUserProfile],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
