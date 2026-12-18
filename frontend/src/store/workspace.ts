import { create } from "zustand";

interface WorkspaceState {
  theme: "dark" | "light";
  activeProjectId: string | null;
  activeConversationId: string | null;
  selectedProvider: string;
  selectedModel: string;
  setTheme: (theme: "dark" | "light") => void;
  toggleTheme: () => void;
  setActiveProjectId: (id: string | null) => void;
  setActiveConversationId: (id: string | null) => void;
  setSelectedModel: (provider: string, model: string) => void;
}

export const useWorkspaceStore = create<WorkspaceState>((set) => ({
  theme: "dark",
  activeProjectId: null,
  activeConversationId: null,
  selectedProvider: "openai",
  selectedModel: "gpt-4o",
  setTheme: (theme) => set({ theme }),
  toggleTheme: () =>
    set((s) => ({ theme: s.theme === "dark" ? "light" : "dark" })),
  setActiveProjectId: (activeProjectId) => set({ activeProjectId }),
  setActiveConversationId: (activeConversationId) => set({ activeConversationId }),
  setSelectedModel: (selectedProvider, selectedModel) =>
    set({ selectedProvider, selectedModel }),
}));
