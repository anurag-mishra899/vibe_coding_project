import { Loader2, Send } from "lucide-react";
import { useState } from "react";

import { Button } from "../../components/ui/button";
import { Input } from "../../components/ui/input";

interface ChatInputProps {
  onSubmit: (question: string) => Promise<void>;
  disabled?: boolean;
}

export function ChatInput({ onSubmit, disabled = false }: ChatInputProps) {
  const [question, setQuestion] = useState("");
  const [pending, setPending] = useState(false);

  const handleSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const trimmed = question.trim();
    if (!trimmed) {
      return;
    }

    try {
      setPending(true);
      await onSubmit(trimmed);
      setQuestion("");
    } finally {
      setPending(false);
    }
  };

  const effectiveDisabled = disabled || pending;

  return (
    <form onSubmit={handleSubmit} className="flex items-center gap-3">
      <Input
        value={question}
        onChange={(event) => setQuestion(event.target.value)}
        placeholder="Ask me something..."
        disabled={effectiveDisabled}
        className="h-12"
      />
      <Button type="submit" size="icon" disabled={effectiveDisabled}>
        {pending ? (
          <Loader2 className="h-4 w-4 animate-spin" />
        ) : (
          <Send className="h-4 w-4" />
        )}
      </Button>
    </form>
  );
}
