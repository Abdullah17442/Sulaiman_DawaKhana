import { describe, expect, it } from "vitest";
import { describeError } from "@/services/error-message";

describe("describeError", () => {
  it("uses the fallback for errors that did not come from the service", () => {
    expect(describeError(new TypeError("x is undefined"), "Your message could not be sent."))
      .toBe("Your message could not be sent.");
  });
});
