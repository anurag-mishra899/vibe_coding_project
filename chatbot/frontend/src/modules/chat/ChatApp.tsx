import { isAxiosError } from "axios";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";

import { Loader2, LogOut, Plus, Settings2, UserCircle2 } from "lucide-react";

import { Button } from "../../components/ui/button";
import { ScrollArea } from "../../components/ui/scroll-area";
import { useAuth } from "../auth/AuthContext";
import {
  createSession,
  fetchMessages,
  fetchSessions,
} from "./api";
import { streamChatMessage } from "./stream";
import { ChatInput } from "./ChatInput";
import { MessageBubble } from "./MessageBubble";
import type { ChatMessage, ChatSession } from "./types";

const SAMPLE_QUESTIONS = [
  "How can I reduce my monthly expenses without feeling deprived?",
  "What's the best way to build an emergency fund quickly?",
  "How should I balance paying off debt versus investing?",
  "Can you suggest a simple budget for a family of four?",
];

function sortSessions(sessions: ChatSession[]): ChatSession[] {
  return [...sessions].sort(
    (a, b) =>
      new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime(),
  );
}

export function ChatApp() {
  const navigate = useNavigate();
  const { user, logout, token } = useAuth();

  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [selectedSessionId, setSelectedSessionId] = useState<number | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [loadingSessions, setLoadingSessions] = useState(true);
  const [loadingMessages, setLoadingMessages] = useState(false);
  const [sending, setSending] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);
  const bottomRef = useRef<HTMLDivElement>(null);
  const [menuOpen, setMenuOpen] = useState(false);

  const loadSessions = useCallback(async () => {
    setLoadingSessions(true);
    try {
      const data = await fetchSessions();
      const sorted = sortSessions(data);
      setSessions(sorted);
      setSelectedSessionId((prev) => {
        if (prev && sorted.some((session) => session.id === prev)) {
          return prev;
        }
        return sorted[0]?.id ?? null;
      });
    } catch (error) {
      console.error("Failed to load sessions", error);
    } finally {
      setLoadingSessions(false);
    }
  }, []);

  const loadMessages = useCallback(
    async (sessionId: number | null) => {
      if (!sessionId) {
        setMessages([]);
        return;
      }
      setLoadingMessages(true);
      try {
        const data = await fetchMessages(sessionId);
        setMessages(data);
      } catch (error) {
        console.error("Failed to load messages", error);
        if (isAxiosError(error) && error.response?.status === 404) {
          await loadSessions();
        }
      } finally {
        setLoadingMessages(false);
      }
    },
    [loadSessions],
  );

  useEffect(() => {
    loadSessions();
  }, [loadSessions]);

  useEffect(() => {
    if (!loadingSessions && sessions.length === 0) {
      (async () => {
        try {
          const created = await createSession();
          setSessions([created]);
          setSelectedSessionId(created.id);
          setMessages([]);
        } catch (error) {
          console.error("Failed to create initial session", error);
        }
      })();
    }
  }, [loadingSessions, sessions.length]);

  useEffect(() => {
    loadMessages(selectedSessionId ?? null);
  }, [selectedSessionId, loadMessages]);

  useEffect(() => {
    const handleClick = (event: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) {
        setMenuOpen(false);
      }
    };
    const handleKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setMenuOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClick);
    document.addEventListener("keydown", handleKey);
    return () => {
      document.removeEventListener("mousedown", handleClick);
      document.removeEventListener("keydown", handleKey);
    };
  }, []);

  useEffect(() => {
    requestAnimationFrame(() => {
      bottomRef.current?.scrollIntoView({ behavior: "smooth" });
    });
  }, [messages]);

  const handleMenuAction = useCallback(
    async (action: "profile" | "logout") => {
      setMenuOpen(false);
      if (action === "profile") {
        navigate("/profile");
        return;
      }
      await logout();
      navigate("/login", { replace: true });
    },
    [logout, navigate],
  );

  const handleCreateSession = useCallback(async () => {
    try {
      const created = await createSession();
      setSessions((prev) => sortSessions([created, ...prev]));
      setSelectedSessionId(created.id);
      setMessages([]);
    } catch (error) {
      console.error("Failed to create session", error);
    }
  }, []);

  const handleSelectSession = useCallback(
    (sessionId: number) => {
      if (sending) {
        return;
      }
      setSelectedSessionId(sessionId);
    },
    [sending],
  );

  const handleQuestion = useCallback(
    async (question: string) => {
      const activeSessionId = selectedSessionId;
      if (!activeSessionId || !question.trim() || !token) {
        return;
      }

      const timestamp = new Date().toISOString();
      const tempUserId = Date.now();
      const tempAssistantId = tempUserId + 1;

      const tempUserMessage: ChatMessage = {
        id: tempUserId,
        session_id: activeSessionId,
        role: "user",
        content: question,
        created_at: timestamp,
      };

      const tempAssistantMessage: ChatMessage = {
        id: tempAssistantId,
        session_id: activeSessionId,
        role: "assistant",
        content: "Thinking..",
        created_at: timestamp,
      };

      setMessages((prev) => [...prev, tempUserMessage, tempAssistantMessage]);
      setSending(true);

      let accumulated = "";

      try {
        await streamChatMessage(activeSessionId, question, {
          token,
          onEvent: (event) => {
            if (event.type === "token") {
              accumulated += event.value;
              setMessages((prev) =>
                prev.map((msg) =>
                  msg.id === tempAssistantId
                    ? { ...msg, content: accumulated }
                    : msg,
                ),
              );
            } else if (event.type === "status") {
              setMessages((prev) =>
                prev.map((msg) =>
                  msg.id === tempAssistantId
                    ? { ...msg, content: "Thinking.." }
                    : msg,
                ),
              );
            } else if (event.type === "complete") {
              const assistant = event.message as ChatMessage | undefined;
              if (assistant) {
                setMessages((prev) =>
                  prev.map((msg) =>
                    msg.id === tempAssistantId
                      ? {
                          ...msg,
                          id: Number(assistant.id ?? msg.id),
                          session_id: assistant.session_id ?? msg.session_id,
                          content: assistant.content,
                          created_at: assistant.created_at,
                        }
                      : msg,
                  ),
                );
                setSessions((prev) =>
                  sortSessions(
                    prev.map((session) =>
                      session.id === activeSessionId
                        ? { ...session, updated_at: assistant.created_at }
                        : session,
                    ),
                  ),
                );
              }
            } else if (event.type === "error") {
              setMessages((prev) =>
                prev.map((msg) =>
                  msg.id === tempAssistantId
                    ? { ...msg, content: event.message || "Something went wrong." }
                    : msg,
                ),
              );
            }
          },
        });
      } catch (error) {
        console.error(error);
        if (isAxiosError(error) && error.response?.status === 401) {
          await logout();
          navigate("/login", { replace: true });
          return;
        }
        setMessages((prev) =>
          prev.map((msg) =>
            msg.id === tempAssistantId
              ? {
                  ...msg,
                  content:
                    "Something went wrong while fetching the answer. Please try again.",
                }
              : msg,
          ),
        );
      } finally {
        setSending(false);
        void loadSessions();
      }
    },
    [loadSessions, logout, navigate, selectedSessionId, token],
  );

  const showEmptyState = messages.length === 0 && !loadingMessages;

  const selectedSession = useMemo(
    () => sessions.find((session) => session.id === selectedSessionId) ?? null,
    [sessions, selectedSessionId],
  );

  return (
    <div className="flex h-screen flex-col bg-[hsl(var(--background))]">
      <header className="bg-yellow-400 px-6 py-4 shadow">
        <div className="flex items-center justify-between">
          <h1 className="text-2xl font-semibold text-gray-900">Personal Finance Chatbot</h1>
          <div className="relative" ref={menuRef}>
            <Button
              type="button"
              variant="ghost"
              className="flex items-center gap-2 text-gray-900 hover:bg-yellow-300"
              onClick={() => setMenuOpen((prev) => !prev)}
            >
              {user?.avatar_url ? (
                <img
                  src={user.avatar_url}
                  alt={user.full_name ?? user.username}
                  className="h-8 w-8 rounded-full object-cover"
                />
              ) : (
                <UserCircle2 className="h-5 w-5" />
              )}
              <span className="text-sm font-medium">
                {user?.full_name ?? user?.username ?? "Profile"}
              </span>
            </Button>
            {menuOpen && (
              <div className="absolute right-0 z-50 mt-2 w-48 rounded-md border border-border bg-background py-2 shadow-lg">
                <p className="px-4 pb-2 text-xs font-semibold uppercase text-muted-foreground">
                  Account
                </p>
                <button
                  type="button"
                  className="flex w-full items-center gap-2 px-4 py-2 text-left text-sm hover:bg-muted"
                  onClick={() => handleMenuAction("profile")}
                >
                  <Settings2 className="h-4 w-4" />
                  View Profile
                </button>
                <div className="my-2 border-t border-border" />
                <button
                  type="button"
                  className="flex w-full items-center gap-2 px-4 py-2 text-left text-sm text-red-600 hover:bg-red-50 hover:text-red-700"
                  onClick={() => handleMenuAction("logout")}
                >
                  <LogOut className="h-4 w-4" />
                  Logout
                </button>
              </div>
            )}
          </div>
        </div>
      </header>

      <div className="flex flex-1 overflow-hidden">
        <aside className="w-72 border-r border-border bg-background">
          <div className="flex items-center justify-between px-4 py-3">
            <h2 className="text-sm font-semibold uppercase tracking-wide text-muted-foreground">
              Conversations
            </h2>
            <Button size="sm" variant="secondary" onClick={handleCreateSession}>
              <Plus className="mr-1 h-4 w-4" />
              New Chat
            </Button>
          </div>
          <div className="space-y-1 px-2 pb-4">
            {loadingSessions ? (
              <div className="flex items-center justify-center py-6 text-sm text-muted-foreground">
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Loading chats...
              </div>
            ) : sessions.length === 0 ? (
              <div className="px-2 text-sm text-muted-foreground">
                No conversations yet. Start a new one!
              </div>
            ) : (
              sessions.map((session) => (
                <Button
                  key={session.id}
                  variant={session.id === selectedSessionId ? "secondary" : "ghost"}
                  className="w-full justify-start text-left"
                  onClick={() => handleSelectSession(session.id)}
                >
                  <div className="flex flex-col">
                    <span className="truncate text-sm font-medium">{session.title}</span>
                    <span className="text-xs text-muted-foreground">
                      {new Date(session.updated_at).toLocaleString()}
                    </span>
                  </div>
                </Button>
              ))
            )}
          </div>
        </aside>

        <main className="flex flex-1 flex-col px-4 pb-6 pt-4">
          <div className="mb-4 rounded-lg bg-secondary px-4 py-3 text-sm text-secondary-foreground">
            {user?.full_name ? `Welcome back, ${user.full_name}!` : "Welcome back to your finance assistant."}
          </div>

          <div className="flex h-full flex-1 flex-col overflow-hidden rounded-lg border border-border bg-background shadow-sm">
            {loadingMessages ? (
              <div className="flex flex-1 items-center justify-center text-sm text-muted-foreground">
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Loading messages...
              </div>
            ) : showEmptyState ? (
              <div className="flex flex-1 items-center justify-center p-6">
                <div className="w-full max-w-xl rounded-lg border border-dashed border-border bg-muted/30 p-8 text-center">
                  <h2 className="text-lg font-semibold text-foreground">
                    Ready to improve your finances?
                  </h2>
                  <p className="mt-2 text-sm text-muted-foreground">Ask me anything about budgeting, investing, or saving, or try one of these starter prompts.</p>

                  <div className="mt-4 grid gap-3 md:grid-cols-2">
                    {SAMPLE_QUESTIONS.map((question) => (
                      <button
                        key={question}
                        type="button"
                        className="rounded-lg border border-border bg-background px-4 py-3 text-left text-sm font-medium text-foreground transition hover:border-primary hover:bg-primary/5"
                        onClick={() => {
                          void handleQuestion(question);
                        }}
                        disabled={sending || !selectedSession}
                      >
                        {question}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            ) : (
              <>
                <div className="flex-1 overflow-hidden">
                  <ScrollArea className="h-full">
                    <div className="space-y-3 p-4">
                      {messages.map((message) => (
                        <MessageBubble key={message.id} message={message} />
                      ))}
                      <div ref={bottomRef} />
                    </div>
                  </ScrollArea>
                </div>
              </>
            )}

            <div className="border-t border-border p-4">
              <ChatInput
                onSubmit={handleQuestion}
                disabled={sending || !selectedSession}
              />
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}


