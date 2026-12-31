import type { Metadata, Viewport } from "next";
import "leaflet/dist/leaflet.css";
import "@geoman-io/leaflet-geoman-free/dist/leaflet-geoman.css";
import "../src/styles.css";

export const metadata: Metadata = {
  title: "FarmTwin – Farm Digital Twin",
  description: "Real-data agricultural robot digital twin connected to the FarmTwin FastAPI backend.",
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
