import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Vision XC — Smart Surveillance",
  description: "Real-time AI-powered surveillance dashboard",
  icons: { icon: "/favicon.ico" },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
