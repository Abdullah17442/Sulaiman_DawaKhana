// @vitest-environment jsdom
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { MessageComposer } from "@/components/message-composer";

function setup(onSend = vi.fn().mockResolvedValue(true)) {
  render(<MessageComposer onSend={onSend} />);
  return { onSend, box: screen.getByRole("textbox", { name: "Your message" }), user: userEvent.setup() };
}

describe("MessageComposer", () => {
  it("sends the trimmed message and clears the box", async () => {
    const { onSend, box, user } = setup();
    await user.type(box, "  Is fever a symptom?  ");
    await user.click(screen.getByRole("button", { name: "Send message" }));

    expect(onSend).toHaveBeenCalledWith("Is fever a symptom?");
    expect(box).toHaveProperty("value", "");
  });

  it("sends with Enter and adds a new line with Shift+Enter", async () => {
    const { onSend, box, user } = setup();
    await user.type(box, "Line one{Shift>}{Enter}{/Shift}Line two{Enter}");

    expect(onSend).toHaveBeenCalledWith("Line one\nLine two");
  });

  it("does not send a blank message", async () => {
    const { onSend, box, user } = setup();
    await user.type(box, "   {Enter}");

    expect(onSend).not.toHaveBeenCalled();
    expect(screen.getByRole("button", { name: "Send message" })).toHaveProperty("disabled", true);
  });

  it("puts the message back in the box when sending fails", async () => {
    const { box, user } = setup(vi.fn().mockResolvedValue(false));
    await user.type(box, "Is fever a symptom?{Enter}");

    expect(box).toHaveProperty("value", "Is fever a symptom?");
  });

  it("stops accepting text at the 4,000-character limit", async () => {
    const { box, user } = setup();
    await user.click(box);
    await user.paste("a".repeat(4010));

    expect((box as HTMLTextAreaElement).value).toHaveLength(4000);
  });

  it("shows how many characters are left only when close to the limit", async () => {
    const { box, user } = setup();
    await user.click(box);
    await user.paste("a".repeat(100));
    expect(screen.queryByText(/characters left/)).toBeNull();

    await user.paste("a".repeat(3800));
    expect(screen.getByText("100 characters left")).toBeTruthy();
  });
});
