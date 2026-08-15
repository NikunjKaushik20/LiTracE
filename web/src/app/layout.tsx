import type { Metadata } from "next";
import { Archivo, Geist_Mono, Source_Serif_4 } from "next/font/google";
import "./globals.css";

const archivo = Archivo({
  variable: "--font-archivo",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

const sourceSerif = Source_Serif_4({
  variable: "--font-source-serif",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "LitTracE",
  description: "Literature review, done properly — findings with confidence scores, contradictions traced to evidence, and a real bibliography.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      className={`${archivo.variable} ${geistMono.variable} ${sourceSerif.variable} h-full antialiased`}
    >
      <body className="min-h-full flex flex-col bg-bg text-text font-sans">
        <a
          href="#main"
          className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-md focus:bg-accent focus:px-4 focus:py-2 focus:text-sm focus:font-medium focus:text-text-inverse"
        >
          Skip to content
        </a>
        <a
          href="/"
          className="fixed left-6 top-5 z-40 text-[15px] font-semibold tracking-tight text-text transition-opacity hover:opacity-80"
        >
          LitTrac<span className="text-accent">E</span>
        </a>
        <main id="main" className="flex-1">{children}</main>
      </body>
    </html>
  );
}
