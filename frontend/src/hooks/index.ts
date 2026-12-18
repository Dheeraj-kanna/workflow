"use client";

import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "@/lib/api";
import type { AIModel, Project, ProviderConnection } from "@/types";

export function useProjects() {
  return useQuery({
    queryKey: ["projects"],
    queryFn: () => apiFetch<{ projects: Project[] }>("/projects"),
  });
}

export function useModels() {
  return useQuery({
    queryKey: ["models"],
    queryFn: () => apiFetch<{ models: AIModel[] }>("/models"),
  });
}

export function useProviderConnections() {
  return useQuery({
    queryKey: ["provider-connections"],
    queryFn: () => apiFetch<{ connections: ProviderConnection[] }>("/providers/connections"),
  });
}
