import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "AutoDeploy.AI | Autonomous MLOps & Self-Healing CI/CD Control Plane",
  description: "Dual-Gate ML CI/CD, Nginx Canary Rollouts, and LangGraph Self-Healing Control Plane",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="antialiased min-h-screen">{children}</body>
    </html>
  );
}
