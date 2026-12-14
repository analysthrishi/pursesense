import type { Metadata } from "next";
import { Inter, Playfair_Display } from "next/font/google";
import Header from "@/components/layout/Header";
import "./globals.css";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter" });
const playfair = Playfair_Display({ subsets: ["latin"], variable: "--font-playfair" });

export const metadata: Metadata = {
  title: "PurseSense - IPL 2027 auction fan consensus",
  description: "What YouTube commenters think of IPL 2027 auction targets.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${inter.variable} ${playfair.variable}`}>
      <body className="font-sans antialiased">
        <Header />
        <main className="mx-auto max-w-7xl space-y-4 px-6 py-6">{children}</main>
        <footer className="mx-auto max-w-7xl px-6 pb-8 text-xs text-muted">
          Independent project, not affiliated with the IPL, BCCI or YouTube. Comments come from
          public YouTube videos. Tone and value are judged by keyword rules, which miss sarcasm and
          much Hinglish.
        </footer>
      </body>
    </html>
  );
}
