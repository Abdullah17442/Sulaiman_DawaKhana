// @vitest-environment jsdom
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { ImageUpload } from "@/components/image-upload";

function file(name: string, type: string, size = 3) {
  return new File([new Uint8Array(size)], name, { type });
}

function setup() {
  const onUpload = vi.fn().mockResolvedValue(undefined);
  render(<ImageUpload onUpload={onUpload} />);
  // applyAccept: false so a file the picker would hide (e.g. dragged in) still reaches the component.
  const user = userEvent.setup({ applyAccept: false });
  return { onUpload, user, input: screen.getByLabelText("Choose an image to analyze") as HTMLInputElement };
}

describe("ImageUpload", () => {
  it("rejects image types the service does not accept and says why", async () => {
    const { onUpload, user, input } = setup();
    await user.upload(input, file("scan.gif", "image/gif"));

    expect(onUpload).not.toHaveBeenCalled();
    expect(screen.getByRole("alert").textContent).toBe("Choose a JPEG, PNG or WebP image.");
  });

  it("rejects images larger than 10 MB and says why", async () => {
    const { onUpload, user, input } = setup();
    await user.upload(input, file("scan.png", "image/png", 10 * 1024 * 1024 + 1));

    expect(onUpload).not.toHaveBeenCalled();
    expect(screen.getByRole("alert").textContent).toBe("Choose an image smaller than 10 MB.");
  });
});
