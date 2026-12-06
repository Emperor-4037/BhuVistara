import type { Metadata, Viewport } from "next";
import "./globals.css";
import { Providers } from "@/components/Providers";
import { SiteNav } from "@/components/SiteNav";
import { ServiceWorkerRegister } from "@/components/ServiceWorkerRegister";

export const metadata: Metadata = {
  title: "BhuVistara: Andhra Pradesh land records demo",
  description: "Research demo for Andhra Pradesh land-use and land-records evidence.",
  manifest: "/manifest.json",
  applicationName: "BhuVistara",
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#14532d",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">
        <Providers>
          <a
            href="#main"
            className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:rounded focus:bg-white focus:p-2"
          >
            Skip to content
          </a>
          <SiteNav />
          <main id="main" className="mx-auto w-full max-w-6xl px-4 py-6 sm:px-6">
            {children}
          </main>
          <footer className="mx-auto mt-10 w-full max-w-6xl border-t border-slate-300 px-4 py-4 text-sm text-slate-700 sm:px-6">
            <p>
              <strong>Research demo, not legal advice.</strong> Figures are derived from public and prototype datasets; check
              the source document before relying on any value.
            </p>
          </footer>
          <ServiceWorkerRegister />
        </Providers>
      </body>
    </html>
  );
}
