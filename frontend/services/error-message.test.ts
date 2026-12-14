import { describe, expect, it } from "vitest";
import { ApiClientError } from "@/services/api-client";
import { describeError } from "@/services/error-message";

const FALLBACK = "Your message could not be sent.";

describe("describeError", () => {
  it("uses the fallback for errors that did not come from the service", () => {
    expect(describeError(new TypeError("x is undefined"), FALLBACK)).toBe(FALLBACK);
  });

  it("shows the service's own message for a request it rejected", () => {
    const error = new ApiClientError("This file type is not supported. Choose an image.", 415, "UNSUPPORTED_MEDIA_TYPE");
    expect(describeError(error, FALLBACK)).toBe("This file type is not supported. Choose an image.");
  });

  it("hides server-side failure details behind a try-again message", () => {
    const error = new ApiClientError("Traceback: model.pt failed to load", 503, "AI_SERVICE_UNAVAILABLE");
    expect(describeError(error, FALLBACK))
      .toBe("The assistant is temporarily unavailable. Please try again in a moment.");
  });
});
