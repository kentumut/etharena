import type { Metadata } from "next"
import { Geist_Mono as GeistMono } from "next/font/google"
import type { ReactNode } from "react"

const geistMono = GeistMono({
  subsets: ["latin"],
  display: "swap",
})

export const metadata: Metadata = {
  title: {
    default: "Tactical Operations Dashboard",
    template: "%s | Tactical Operations Dashboard",
  },
  description: "Tactical command and control system",
}

export default function DashboardLayout({ children }: { children: ReactNode }) {
  return <div className={`${geistMono.className} min-h-screen bg-black text-white antialiased`}>{children}</div>
}

