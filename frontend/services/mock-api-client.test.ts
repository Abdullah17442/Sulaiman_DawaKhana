import { describe, expect, it } from "vitest";
import { phase0Fixtures } from "@/fixtures/phase0";
import { ApiClientError } from "@/services/api-client";
import { createMockApiClient } from "@/services/mock-api-client";

const SEEDED_ID = phase0Fixtures.conversation.conversation_id;

function client() {
  return createMockApiClient({ latencyMs: 0 });
}

async function expectApiError(promise: Promise<unknown>, status: number, code: string) {
  const error = await promise.then(
    () => { throw new Error("expected the call to fail"); },
    (cause: unknown) => cause,
  );
  expect(error).toBeInstanceOf(ApiClientError);
  expect(error).toMatchObject({ status, code });
}

function imageFile(type = "image/png") {
  return new File([new Uint8Array([1, 2, 3])], "scan.png", { type });
}

describe("Phase 0 fixtures", () => {
  it("seed a conversation that the mock can load", async () => {
    const conversation = await client().getConversation(SEEDED_ID);
    expect(conversation.conversation_id).toBe(SEEDED_ID);
    expect(conversation.messages.length).toBeGreaterThan(0);
    expect(conversation.predictions?.length).toBeGreaterThan(0);
  });

  it("are not mutated by mock calls", async () => {
    const api = client();
    const before = phase0Fixtures.conversation.messages.length;
    await api.sendMessage({ message: "Hello", conversation_id: SEEDED_ID });
    expect(phase0Fixtures.conversation.messages).toHaveLength(before);
  });
});

describe("response shapes (API-Contract.md §5)", () => {
  const PREDICTION_KEYS = ["confidence", "conversation_id", "created_at", "guidance", "model_type", "prediction", "prediction_id"];

  it("returns a chat reply with exactly the contract's fields", async () => {
    const reply = await client().sendMessage({ message: "Hello" });
    expect(Object.keys(reply).sort()).toEqual(["conversation_id", "created_at", "message", "message_id", "role"]);
    expect(Number.isNaN(Date.parse(reply.created_at))).toBe(false);
  });

  it("returns image and text predictions with exactly the contract's fields", async () => {
    const api = client();
    expect(Object.keys(await api.predictImage(imageFile())).sort()).toEqual(PREDICTION_KEYS);
    expect(Object.keys(await api.predictText({ text: "Fever" })).sort()).toEqual(PREDICTION_KEYS);
  });
});

describe("sendMessage", () => {
  it("starts a new conversation when no conversation_id is given", async () => {
    const api = client();
    const reply = await api.sendMessage({ message: "What is COVID-19?" });

    expect(reply.role).toBe("assistant");
    expect(reply.conversation_id).not.toBe(SEEDED_ID);
    const conversation = await api.getConversation(reply.conversation_id);
    expect(conversation.messages.map((m) => m.role)).toEqual(["user", "assistant"]);
    expect(conversation.messages[0].message).toBe("What is COVID-19?");
  });

  it("appends to an existing conversation", async () => {
    const api = client();
    const before = (await api.getConversation(SEEDED_ID)).messages.length;

    const reply = await api.sendMessage({ message: "And now?", conversation_id: SEEDED_ID });

    expect(reply.conversation_id).toBe(SEEDED_ID);
    expect((await api.getConversation(SEEDED_ID)).messages).toHaveLength(before + 2);
  });

  it("rejects an empty message with SCHEMA_VALIDATION_ERROR", async () => {
    await expectApiError(client().sendMessage({ message: "" }), 422, "SCHEMA_VALIDATION_ERROR");
  });

  it("names the invalid field and the problem in the error details", async () => {
    const error = await client().sendMessage({ message: "" }).catch((cause: unknown) => cause);
    expect(error).toMatchObject({
      details: [{ field: "message", issue: "String should have at least 1 character" }],
    });
  });

  it("rejects a message over 4,000 characters with SCHEMA_VALIDATION_ERROR", async () => {
    await expectApiError(client().sendMessage({ message: "a".repeat(4001) }), 422, "SCHEMA_VALIDATION_ERROR");
  });

  it("explains a referenced prediction without changing it or calling it a diagnosis", async () => {
    const api = client();
    const prediction = await api.predictImage(imageFile());

    const reply = await api.sendMessage({
      message: "What does this mean?",
      conversation_id: prediction.conversation_id!,
      prediction_id: prediction.prediction_id,
    });

    expect(reply.message).toContain(`The image model's recorded result is "${prediction.prediction}"`);
    expect(reply.message).toContain("not a confirmed diagnosis");
  });

  it("returns NOT_FOUND for an unknown conversation", async () => {
    await expectApiError(
      client().sendMessage({ message: "Hi", conversation_id: "conv_missing" }),
      404,
      "NOT_FOUND",
    );
  });
});

describe("predictImage", () => {
  it("returns an image prediction linked to a new conversation", async () => {
    const api = client();
    const result = await api.predictImage(imageFile());

    expect(result.model_type).toBe("image");
    expect(result.conversation_id).toBeTruthy();
    const conversation = await api.getConversation(result.conversation_id!);
    expect(conversation.predictions?.map((p) => p.prediction_id)).toEqual([result.prediction_id]);
  });

  it("adds the prediction to an existing conversation", async () => {
    const api = client();
    const result = await api.predictImage(imageFile(), SEEDED_ID);
    expect(result.conversation_id).toBe(SEEDED_ID);
  });

  it("rejects non-image files with UNSUPPORTED_MEDIA_TYPE", async () => {
    await expectApiError(client().predictImage(imageFile("text/plain")), 415, "UNSUPPORTED_MEDIA_TYPE");
  });

  it("rejects image types other than JPEG, PNG and WebP with UNSUPPORTED_MEDIA_TYPE", async () => {
    await expectApiError(client().predictImage(imageFile("image/gif")), 415, "UNSUPPORTED_MEDIA_TYPE");
  });

  it("rejects images over 10 MB with FILE_TOO_LARGE", async () => {
    const big = new File([new Uint8Array(10 * 1024 * 1024 + 1)], "scan.png", { type: "image/png" });
    await expectApiError(client().predictImage(big), 413, "FILE_TOO_LARGE");
  });
});

describe("predictText", () => {
  it("returns a text prediction", async () => {
    const result = await client().predictText({ text: "Fever and cough for three days" });
    expect(result.model_type).toBe("text");
    expect(result.prediction).toBe(phase0Fixtures.textPrediction.prediction);
  });

  it("rejects empty text with SCHEMA_VALIDATION_ERROR", async () => {
    await expectApiError(client().predictText({ text: "" }), 422, "SCHEMA_VALIDATION_ERROR");
  });

  it("rejects text over 4,000 characters with SCHEMA_VALIDATION_ERROR", async () => {
    await expectApiError(client().predictText({ text: "a".repeat(4001) }), 422, "SCHEMA_VALIDATION_ERROR");
  });
});

describe("history, delete and health", () => {
  it("returns the message history of a conversation", async () => {
    const history = await client().getHistory(SEEDED_ID);
    expect(history.conversation_id).toBe(SEEDED_ID);
    expect(history.messages).toEqual(phase0Fixtures.conversation.messages);
  });

  it("deletes a conversation so it can no longer be loaded", async () => {
    const api = client();
    expect(await api.deleteConversation(SEEDED_ID)).toEqual({ conversation_id: SEEDED_ID, deleted: true });
    await expectApiError(api.getConversation(SEEDED_ID), 404, "NOT_FOUND");
    await expectApiError(api.deleteConversation(SEEDED_ID), 404, "NOT_FOUND");
  });

  it("reports health from the fixture", async () => {
    expect(await client().getHealth()).toEqual(phase0Fixtures.health);
  });
});
