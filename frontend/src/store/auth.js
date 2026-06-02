import { create } from "zustand";

import { api } from "../api";

export const useAuth = create((set) => ({
  user: null,
  loading: true,
  async bootstrap() {
    try {
      const user = await api("/auth/me/");
      set({ user, loading: false });
    } catch {
      set({ user: null, loading: false });
    }
  },
  async login(credentials) {
    const user = await api("/auth/login/", { method: "POST", body: JSON.stringify(credentials) });
    set({ user });
  },
  async register(values) {
    const user = await api("/auth/register/", { method: "POST", body: JSON.stringify(values) });
    set({ user });
  },
  async logout() {
    await api("/auth/logout/", { method: "POST" });
    set({ user: null });
  },
}));

