"use client";

import { useRef, useState } from "react";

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
    if (!file.type.startsWith("image/")) {
      setIssue("Choose an image file.");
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
        accept="image/*"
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
      <span>{issue || fileName || "Image type and size are checked by the service"}</span>
    </div>
  );
}
