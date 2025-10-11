"use client"
import Link from "next/link"

export function StickyFooter() {
  return (
    <footer className="w-full border-t border-border bg-black text-white">
      <div className="mx-auto max-w-7xl w-full px-6 py-6 flex flex-col gap-6 md:flex-row md:items-center md:justify-between">
        <div className="flex flex-col items-start gap-3">
          <div className="flex items-center gap-2">
            <img src="/eth-arena-logo.png" alt="ETH Arena" className="h-8 w-8 rounded-md object-cover" />
          </div>
          <p className="text-xs md:text-sm text-gray-400">
            Built by The Overflows | Team 24
          </p>
          <p className="text-xs md:text-sm text-gray-400">
            © VISCON Hackathon 2025
          </p>
        </div>

        <nav className="flex items-center gap-6 text-sm">
          <Link href="/dashboard" className="text-gray-300 hover:text-white">
            Dashboard
          </Link>
          <a href="#features" className="text-gray-300 hover:text-white">
            Features
          </a>
          <a href="#testimonials" className="text-gray-300 hover:text-white">
            Generated Questions
          </a>
          <a href="#faq" className="text-gray-300 hover:text-white">
            FAQ
          </a>
        </nav>
      </div>
    </footer>
  )
}
