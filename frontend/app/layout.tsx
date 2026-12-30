import type { Metadata } from "next";
import "../src/styles.css";

export const metadata: Metadata = {
  title: "FarmTwin – Farm Digital Twin",
  description: "Real-data agricultural robot digital twin connected to the FarmTwin FastAPI backend.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
