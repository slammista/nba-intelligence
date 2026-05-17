import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";
import { ThemeProvider } from "@/components/ThemeProvider";
import { QueryProvider } from "@/components/QueryProvider";
import { Navbar } from "@/components/Navbar";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "NBA Intelligence",
  description: "Piattaforma analitica NBA dal 1946 a oggi — era-adjusted stats, GOAT score, shot charts, lineup optimizer",
  openGraph: {
    title: "NBA Intelligence",
    description: "Analisi NBA completa dal 1946: GOAT debate, contract value, shot charts, match predictor",
    type: "website",
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html
      lang="en"
      className={`${geistSans.variable} ${geistMono.variable} h-full antialiased dark`}
    >
      <body className="min-h-full flex flex-col bg-[#0a0a0a] text-white">
        <QueryProvider>
          <ThemeProvider>
            <Navbar />
            <main className="flex-1">{children}</main>
            <footer className="border-t border-white/10 py-6 text-center text-sm text-white/40">
              NBA Intelligence — dati da Basketball-Reference, NBA Stats API, HoopsHype
            </footer>
          </ThemeProvider>
        </QueryProvider>
      </body>
    </html>
  );
}
