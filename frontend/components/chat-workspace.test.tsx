// @vitest-environment jsdom
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ChatWorkspace } from "@/components/chat-workspace";
import { ApiClientError, type ApiClient } from "@/services/api-client";
import { createMockApiClient } from "@/services/mock-api-client";

// The workspace talks to whichever client `@/services` exports; tests swap in the
// in-memory Phase 0 mock (no backend) and override single methods where needed.
const holder = vi.hoisted(() => ({ api: undefined as unknown as ApiClient, demo: false }));

vi.mock("@/services", async () => {
  const { ApiClientError } = await import("@/services/api-client");
  const api = new Proxy({}, { get: (_target, key) => holder.api[key as keyof ApiClient] });
  return { api, ApiClientError, get isMockApi() { return holder.demo; } };
});

vi.mock("next/navigation", () => ({ useRouter: () => ({ replace: vi.fn() }) }));

const never = () => new Promise<never>(() => {});

beforeEach(() => {
  holder.api = createMockApiClient({ latencyMs: 0 });
  holder.demo = false;
});

async function typeMessage(text: string) {
  const user = userEvent.setup();
  await user.type(screen.getByRole("textbox", { name: "Your message" }), `${text}{Enter}`);
  return user;
}

describe("ChatWorkspace", () => {
  it("shows that the assistant is replying while the reply is pending", async () => {
    holder.api.sendMessage = never;
    render(<ChatWorkspace />);
    await typeMessage("Is fever a symptom?");

    expect(screen.getByRole("status").textContent).toBe("Assistant is replying…");
  });

  it("shows that the image is being analyzed while the result is pending", async () => {
    holder.api.predictImage = never;
    render(<ChatWorkspace />);
    await userEvent.setup().upload(
      screen.getByLabelText("Choose an image to analyze"),
      new File([new Uint8Array(3)], "scan.png", { type: "image/png" }),
    );

    expect(screen.getByRole("status").textContent).toBe("Analyzing image…");
  });

  it("explains a service outage without exposing server details", async () => {
    holder.api.sendMessage = () => Promise.reject(new ApiClientError("Traceback: gemini key", 503, "AI_SERVICE_UNAVAILABLE"));
    render(<ChatWorkspace />);
    await typeMessage("Is fever a symptom?");

    expect((await screen.findByRole("alert")).textContent)
      .toBe("The assistant is temporarily unavailable. Please try again in a moment.");
  });

  it("lets the user dismiss an error", async () => {
    holder.api.sendMessage = () => Promise.reject(new ApiClientError("Enter a message.", 400, "VALIDATION_ERROR"));
    render(<ChatWorkspace />);
    const user = await typeMessage("Is fever a symptom?");
    await screen.findByRole("alert");

    await user.click(screen.getByRole("button", { name: "Dismiss error" }));

    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("offers a new conversation when the requested one does not exist", async () => {
    render(<ChatWorkspace conversationId="conv_missing" />);

    const link = await screen.findByRole("link", { name: "Start a new conversation" });
    expect(link.getAttribute("href")).toBe("/chat");
  });

  it("shows a new image result in the results panel next to the chat", async () => {
    render(<ChatWorkspace />);
    await userEvent.setup().upload(
      screen.getByLabelText("Choose an image to analyze"),
      new File([new Uint8Array(3)], "scan.png", { type: "image/png" }),
    );

    const panel = screen.getByRole("region", { name: "Model results" });
    expect(await within(panel).findByText("Image model result")).toBeTruthy();
  });

  it("warns that results are sample data only when running on mock data", () => {
    const notice = "Demo mode: replies and model results are sample data, not real predictions.";
    const { unmount } = render(<ChatWorkspace />);
    expect(screen.queryByText(notice)).toBeNull();
    unmount();

    holder.demo = true;
    render(<ChatWorkspace />);
    expect(screen.getByText(notice)).toBeTruthy();
  });
});
