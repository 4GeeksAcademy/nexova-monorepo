import type { Metadata } from "next";
import { Geist_Mono, Geist_Pixel } from "next/font/google";
import { ThemeToggle } from "./components/theme/ThemeToggle";
import { THEME_SCRIPT } from "./components/theme/theme";
import "./globals.css";

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

const geistPixel = Geist_Pixel({
  variable: "--font-geist-pixel",
  weight: "400",
  subsets: ["latin"],
  // Next no tiene métricas para ajustar una fuente de reserva de esta familia.
  adjustFontFallback: false,
});

export const metadata: Metadata = {
  metadataBase: new URL("https://nexova.example.com"),
  title: {
    default: "Nexova Solutions",
    template: "%s | Nexova Solutions",
  },
  description:
    "Consultoria HR, adquisicion de talento y formacion corporativa para empresas que quieren escalar.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="es"
      className={`${geistMono.variable} ${geistPixel.variable} h-full antialiased`}
      suppressHydrationWarning
    >
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_SCRIPT }} />
      </head>
      <body className="min-h-full flex flex-col">
        {children}
        <ThemeToggle />
      </body>
    </html>
  );
}
