"use client";

import { useState, type FormEvent, type KeyboardEvent } from "react";

/** Matches the backend's ChatMessageRequest max_length. */
export const MAX_MESSAGE_LENGTH = 4000;
const LENGTH_WARNING_AT = 200;

export function MessageComposer({
  disabled,
  onSend,
}: {
  disabled?: boolean;
  /** Resolves to false when the message was not delivered, so the draft can be restored. */
  onSend: (message: string) => Promise<boolean>;
}) {
  const [message, setMessage] = useState("");
  const remaining = MAX_MESSAGE_LENGTH - message.length;

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmed = message.trim();
    if (!trimmed || disabled) return;
    setMessage("");
    const sent = await onSend(trimmed);
    if (!sent) setMessage((current) => current || trimmed);
  }

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      event.currentTarget.form?.requestSubmit();
    }
  }

  return (
    <form className="composer" onSubmit={submit}>
      <div className="composer-box">
        <textarea
          aria-label="Your message"
          placeholder="Write your message…"
          value={message}
          maxLength={MAX_MESSAGE_LENGTH}
          onChange={(event) => setMessage(event.target.value)}
          onKeyDown={handleKeyDown}
          disabled={disabled}
          rows={1}
        />
        <button type="submit" aria-label="Send message" disabled={disabled || !message.trim()}>↑</button>
      </div>
      <p className="composer-hint">
        Press Enter to send · Shift + Enter for a new line
        {remaining <= LENGTH_WARNING_AT && (
          <> · <span className="composer-count" aria-live="polite">{remaining} characters left</span></>
        )}
      </p>
    </form>
  );
}
