"use client";

import { useRef, useState } from "react";

/** Mirrors the image types the prediction service accepts. */
const ACCEPTED_TYPES = ["image/jpeg", "image/png", "image/webp"];
/** Mirrors the prediction service's default MAX_IMAGE_SIZE_BYTES. */
const MAX_IMAGE_BYTES = 10 * 1024 * 1024;

export function ImageUpload({
  disabled,
  onUpload,
}: {
  disabled?: boolean;
  onUpload: (file: File) => Promise<void>;
}) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [fileName, setFileName] = useState("");
  const [issue, setIssue] = useState("");

  async function selectFile(file?: File) {
    setIssue("");
    if (!file) return;
    if (!ACCEPTED_TYPES.includes(file.type)) {
      setIssue("Choose a JPEG, PNG or WebP image.");
      return;
    }
    if (file.size > MAX_IMAGE_BYTES) {
      setIssue("Choose an image smaller than 10 MB.");
      return;
    }
    setFileName(file.name);
    await onUpload(file);
  }

  return (
    <div className="upload-row">
      <input
        ref={inputRef}
        type="file"
        accept={ACCEPTED_TYPES.join(",")}
        aria-label="Choose an image to analyze"
        disabled={disabled}
        onChange={(event) => {
          void selectFile(event.target.files?.[0]);
          event.target.value = "";
        }}
      />
      <button type="button" disabled={disabled} onClick={() => inputRef.current?.click()}>
        + Add image
      </button>
      {issue
        ? <span className="upload-issue" role="alert">{issue}</span>
        : <span>{fileName || "JPEG, PNG or WebP"}</span>}
    </div>
  );
}
