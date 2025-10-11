import type { Metadata } from "next"
import { Geist_Mono as GeistMono } from "next/font/google"
import type { ReactNode } from "react"

const geistMono = GeistMono({
  subsets: ["latin"],
  display: "swap",
})

export const metadata: Metadata = {
  title: "ETH Arena || Dashboard",
  description: "AI-powered exam prep tool for ETH students",
}

export default function DashboardLayout({ children }: { children: ReactNode }) {
  return <div className={`${geistMono.className} min-h-screen bg-black text-white antialiased`}>{children}</div>
}
