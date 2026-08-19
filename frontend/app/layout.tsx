import type { Metadata } from "next";
import { JetBrains_Mono } from "next/font/google";
import "./globals.css";

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-mono",
  weight: ["300", "400", "500", "600", "700"],
});

export const metadata: Metadata = {
  title: "Semantic Code Search",
  description: "Natural language search over codebases using AI embeddings",
  keywords: ["code search", "semantic search", "AI", "embeddings", "developer tools"],
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={jetbrainsMono.variable}>
      <body className="bg-background text-text antialiased min-h-screen">
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top,_rgba(147,51,234,0.08)_0%,_transparent_60%)] pointer-events-none" />
        {children}
      </body>
    </html>
  );
}
