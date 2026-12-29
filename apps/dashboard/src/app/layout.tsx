import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "NAGAR-X — Operations & Reviewer Dashboard",
  description: "AI-assisted road-damage observation review and incident workflow for Nepal",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
