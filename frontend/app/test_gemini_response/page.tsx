"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { ApiClientError, apiClient } from "@/services/api-client";

type TestMessage = {
  id: string;
  role: "user" | "assistant";
  text: string;
};

export default function TestGeminiResponsePage() {
  const [message, setMessage] = useState("");
  const [conversationId, setConversationId] = useState("");
  const [predictionId, setPredictionId] = useState("");
  const [messages, setMessages] = useState<TestMessage[]>([]);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");

  async function sendMessage(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const text = message.trim();
    if (!text || sending) return;

    setSending(true);
    setError("");
    setMessage("");
    setMessages((current) => [
      ...current,
      { id: `user-${Date.now()}`, role: "user", text },
    ]);

    try {
      const reply = await apiClient.sendMessage({
        message: text,
        conversation_id: conversationId || undefined,
        prediction_id: predictionId || undefined,
      });
      setConversationId(reply.conversation_id);
      setMessages((current) => [
        ...current,
        { id: reply.message_id, role: "assistant", text: reply.message },
      ]);
    } catch (cause: unknown) {
      setError(
        cause instanceof ApiClientError
          ? `${cause.status}${cause.code ? ` (${cause.code})` : ""}: ${cause.message}`
          : "The request failed unexpectedly.",
      );
    } finally {
      setSending(false);
    }
  }

  function startFreshConversation() {
    setConversationId("");
    setPredictionId("");
    setMessages([]);
    setError("");
  }

  return (
    <main className="site-shell">
      <header className="topbar">
        <Link className="brand" href="/">
          <span className="brand-mark" aria-hidden="true">✳</span>
          <span className="brand-name">Temporary Gemini tester</span>
        </Link>
        <Link className="button-secondary" href="/chat">Back to chat</Link>
      </header>

      <section className="chat-shell" aria-labelledby="test-title">
        <header className="chat-heading">
          <span className="eyebrow">Temporary test page</span>
          <h1 id="test-title">Test Gemini responses</h1>
          <p>This sends requests to the real backend chat endpoint, bypassing frontend mock mode.</p>
        </header>

        <section className="chat-card" aria-label="Gemini response test">
          <div className="chat-card-header">
            <span className="assistant-avatar" aria-hidden="true">✳</span>
            <div>
              <strong>Live backend response</strong>
              <small>Messages are stored by the backend. Use synthetic, non-sensitive prompts.</small>
            </div>
          </div>

          <div className="message-list" aria-live="polite" aria-relevant="additions text">
            {messages.length === 0 ? (
              <div className="empty-state">Send a prompt to inspect Gemini&apos;s response.</div>
            ) : (
              messages.map((item) => (
                <article className={`message ${item.role}`} key={item.id}>
                  <span className="message-meta">{item.role === "assistant" ? "Gemini" : "You"}</span>
                  {item.text}
                </article>
              ))
            )}
          </div>

          {error && <p className="error-banner" role="alert">{error}</p>}

          <form className="composer" onSubmit={sendMessage}>
            <label htmlFor="gemini-test-message">Prompt</label>
            <div className="composer-box">
              <textarea
                id="gemini-test-message"
                value={message}
                onChange={(event) => setMessage(event.target.value)}
                placeholder="Enter a prompt to test the assistant instructions..."
                rows={3}
                disabled={sending}
              />
              <button type="submit" disabled={sending || !message.trim()}>
                {sending ? "…" : "Send"}
              </button>
            </div>
          </form>

          <div style={{ display: "grid", gap: 12, padding: "0 20px 20px" }}>
            <label>
              Conversation ID (filled in after the first response)
              <input
                value={conversationId}
                onChange={(event) => setConversationId(event.target.value)}
                placeholder="Optional existing conversation ID"
                disabled={sending}
              />
            </label>
            <label>
              Prediction ID (optional; must belong to this conversation)
              <input
                value={predictionId}
                onChange={(event) => setPredictionId(event.target.value)}
                placeholder="Optional prediction ID"
                disabled={sending}
              />
            </label>
            {conversationId && <small>Conversation: {conversationId}</small>}
            <button type="button" className="upload-row button-secondary" onClick={startFreshConversation} disabled={sending}>
              Clear test and start a new conversation
            </button>
          </div>
        </section>
      </section>
    </main>
  );
}
