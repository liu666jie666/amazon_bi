import { defineStore } from "pinia";

export const useAppStore = defineStore("app", {
  state: () => ({
    title: "Amazon BI Bootstrap",
  }),
});
