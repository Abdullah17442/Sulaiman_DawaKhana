// @vitest-environment jsdom
import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { MessageList } from "@/components/message-list";
import { phase0Fixtures } from "@/fixtures/phase0";

describe("MessageList", () => {
  it("scrolls the newest message into view", () => {
    const scrolled: Element[] = [];
    Element.prototype.scrollIntoView = vi.fn(function (this: Element) { scrolled.push(this); });

    render(<MessageList messages={phase0Fixtures.conversation.messages} />);

    const newest = screen.getAllByRole("article").at(-1);
    expect(scrolled.at(-1)).toBe(newest);
  });
});
