"use client";

import { useEffect, useRef } from "react";
import type { ChatMessage } from "@/types/api";

export function MessageList({ messages, loading }: { messages: ChatMessage[]; loading?: boolean }) {
  const newestRef = useRef<HTMLElement>(null);
  const newestId = messages.at(-1)?.message_id;

  useEffect(() => {
    newestRef.current?.scrollIntoView?.({ block: "end", behavior: "smooth" });
  }, [newestId]);

  if (loading) {
    return <div className="empty-state" role="status">Loading conversation…</div>;
  }

  if (messages.length === 0) {
    return (
      <div className="empty-state">
        <span className="assistant-avatar" aria-hidden="true">✳</span>
        <strong>What would you like to understand?</strong>
        <span>Ask a health question or share a result you would like explained.</span>
      </div>
    );
  }

  return (
    <div className="message-list" aria-live="polite" aria-relevant="additions text">
      {messages.map((message) => (
        <article
          className={`message ${message.role}`}
          key={message.message_id}
          ref={message.message_id === newestId ? newestRef : undefined}
        >
          <span className="message-meta">{message.role === "assistant" ? "Assistant" : "You"}</span>
          {message.message}
        </article>
      ))}
    </div>
  );
}
