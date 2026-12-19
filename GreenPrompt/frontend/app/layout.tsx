import type { Metadata, Viewport } from "next";
import "@fontsource-variable/inter";
import "@fontsource-variable/source-serif-4";
import "@fontsource-variable/jetbrains-mono";
import "katex/dist/katex.min.css";
import "./globals.css";
import AppShell from "@/components/layout/AppShell";
import { themeScript } from "@/components/ui/ThemeToggle";
import { SITE_URL } from "@/lib/site";
import { APP_NAME, APP_TAGLINE } from "@/utils/constants";

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: { default: `${APP_NAME} · Measured energy for language models`, template: `%s · ${APP_NAME}` },
  description:
    "Estimate the energy of a language-model request, find the change that actually saves energy, and choose a model by measured energy per correct answer.",
  applicationName: APP_NAME,
  icons: { icon: "/logo.svg" },
  openGraph: { title: APP_NAME, description: APP_TAGLINE, type: "website", siteName: APP_NAME },
  twitter: { card: "summary_large_image", title: APP_NAME, description: APP_TAGLINE },
};

export const viewport: Viewport = {
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#faf9f6" },
    { media: "(prefers-color-scheme: dark)", color: "#0e1013" },
  ],
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeScript }} />
      </head>
      <body className="flex min-h-screen flex-col">
        <a
          href="#main-content"
          className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-3 focus:z-[100] focus:rounded-md focus:bg-accent focus:px-4 focus:py-2 focus:text-sm focus:font-semibold focus:text-on-accent"
        >
          Skip to main content
        </a>
        <AppShell>{children}</AppShell>
      </body>
    </html>
  );
}
