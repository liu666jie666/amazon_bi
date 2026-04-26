import { defineStore } from "pinia";

import { clearAccessToken, getAccessToken, setAccessToken } from "@/api/http";

export const useAuthStore = defineStore("auth", {
  state: () => ({
    token: getAccessToken(),
  }),
  getters: {
    isLoggedIn: (state) => Boolean(state.token),
  },
  actions: {
    setToken(token: string) {
      this.token = token;
      setAccessToken(token);
    },
    logout() {
      this.token = "";
      clearAccessToken();
    },
  },
});
