import { afterEach, describe, expect, it, vi } from "vitest";
import { apiClient } from "@/services/api-client";

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("apiClient", () => {
  it("passes the service's error details on to the caller", async () => {
    const body = {
      error: {
        code: "SCHEMA_VALIDATION_ERROR",
        message: "The request could not be processed.",
        details: [{ field: "message", issue: "String should have at least 1 character" }],
        request_id: "req_1",
      },
    };
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(JSON.stringify(body), { status: 422 })));

    const error = await apiClient.sendMessage({ message: "" }).catch((cause: unknown) => cause);

    expect(error).toMatchObject({ status: 422, code: "SCHEMA_VALIDATION_ERROR", details: body.error.details });
  });
});
