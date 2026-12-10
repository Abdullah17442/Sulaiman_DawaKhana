import type { Metadata } from "next";
import type { ReactNode } from "react";
import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: "Sulaiman DawaKhana | Health assistant",
    template: "%s | Sulaiman DawaKhana",
  },
  description:
    "A health information assistant with model results presented as decision support.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
