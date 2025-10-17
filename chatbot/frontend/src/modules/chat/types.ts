export type MessageRole = "user" | "assistant" | "system" | "error";

export interface ChatSession {
  id: number;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface ChatMessage {
  id: number;
  session_id: number;
  role: MessageRole;
  content: string;
  created_at: string;
}
