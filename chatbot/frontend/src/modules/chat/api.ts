import { apiClient } from "../../lib/api-client";
import { ChatMessage, ChatSession } from "./types";

export async function fetchSessions(): Promise<ChatSession[]> {
  const { data } = await apiClient.get<ChatSession[]>("/sessions");
  return data;
}

export async function createSession(title?: string): Promise<ChatSession> {
  const { data } = await apiClient.post<ChatSession>("/sessions", { title });
  return data;
}

export async function fetchMessages(sessionId: number): Promise<ChatMessage[]> {
  const { data } = await apiClient.get<ChatMessage[]>(`/sessions/${sessionId}/messages`);
  return data;
}
