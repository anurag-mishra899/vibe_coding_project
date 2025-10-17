import { AlertTriangle, Bot, User } from "lucide-react";
import ReactMarkdown from "react-markdown";
import rehypeRaw from "rehype-raw";
import rehypeSanitize, { defaultSchema } from "rehype-sanitize";
import remarkGfm from "remark-gfm";

import { cn } from "../../lib/utils";
import type { ChatMessage } from "./types";
import { normalizeContent } from "./content";

interface MessageBubbleProps {
  message: ChatMessage;
}

const baseBubble =
  "max-w-[80%] rounded-2xl px-4 py-2 text-sm leading-relaxed shadow-sm";

const sanitizerSchema = {
  ...defaultSchema,
  tagNames: [...(defaultSchema.tagNames || []), "u"],
  attributes: {
    ...defaultSchema.attributes,
    span: [...(defaultSchema.attributes?.span || []), "className"],
    code: [
      ...(defaultSchema.attributes?.code || []),
      "className",
      "data-language",
    ],
  },
};

export function MessageBubble({ message }: MessageBubbleProps) {
  const isUser = message.role === "user";
  const isError = message.role === "error";
  const Icon = isError ? AlertTriangle : isUser ? User : Bot;
  const { markdown } = normalizeContent(message.content);

  return (
    <div
      className={cn(
        "flex w-full items-end gap-3",
        isUser ? "justify-end" : "justify-start",
      )}
    >
      {!isUser && (
        <span className="flex h-9 w-9 items-center justify-center rounded-full bg-muted text-foreground">
          <Icon className="h-5 w-5" />
        </span>
      )}

      <div
        className={cn(
          baseBubble,
          "prose prose-sm max-w-none",
          isUser && "bg-primary text-primary-foreground rounded-br-sm prose-invert",
          !isUser &&
            !isError &&
            "bg-muted text-foreground rounded-bl-sm prose-headings:text-foreground prose-strong:text-foreground",
          isError && "rounded-bl-sm bg-red-50 text-red-700 border border-red-200",
        )}
      >
        <ReactMarkdown
          remarkPlugins={[remarkGfm]}
          rehypePlugins={[
            rehypeRaw,
            [rehypeSanitize, sanitizerSchema as any],
          ]}
          components={{
            code({ inline, className, children, ...props }) {
              if (inline) {
                return (
                  <code className="rounded bg-background/20 px-1 py-0.5" {...props}>
                    {children}
                  </code>
                );
              }
              return (
                <pre className="overflow-x-auto rounded-lg bg-background/10 p-3" {...props}>
                  <code className={className}>{children}</code>
                </pre>
              );
            },
          }}
        >
          {markdown}
        </ReactMarkdown>
      </div>

      {isUser && (
        <span className="flex h-9 w-9 items-center justify-center rounded-full bg-primary text-primary-foreground">
          <Icon className="h-5 w-5" />
        </span>
      )}
    </div>
  );
}
