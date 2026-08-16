import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "ResQ-RAG",
  description: "AI-powered emergency response assistant",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}