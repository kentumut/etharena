"use client"

import { motion } from "framer-motion"
import Link from "next/link"
import { useState, useEffect } from "react"
import { geist } from "@/lib/fonts"
import { TeamBanner } from "@/components/team-banner"
 

export default function Hero() {
  const [mounted, setMounted] = useState(false)
  const [videoError, setVideoError] = useState(false)
  useEffect(() => {
    setMounted(true)
  }, [])

  if (!mounted) {
    return null
  }

  return (
    <>
      <section className="relative overflow-hidden min-h-screen flex flex-col">
        {/* Background video */}
        {!videoError && (
          <video
            className="absolute inset-0 h-full w-full object-cover"
            src={process.env.NEXT_PUBLIC_VIDEO_SRC ?? "/arena.mp4"}
            poster="/placeholder.jpg"
            autoPlay
            loop
            muted
            playsInline
            controls={false}
            preload="auto"
            onError={() => setVideoError(true)}
          />
        )}
        <div className="pointer-events-none absolute inset-0 bg-black/40" aria-hidden="true" />

        <div className="container mx-auto px-4 py-24 sm:py-32 relative z-10 flex-1 flex flex-col">
          <div className="mx-auto max-w-4xl text-center flex-1 flex flex-col justify-center">
            

            {/* Main Heading */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, delay: 0.1 }}
              className="mb-8"
            >
              <h1 id="main-title" className="text-4xl font-bold tracking-tight text-foreground sm:text-6xl lg:text-7xl">
                Ace <strong>your exams</strong> <span>by</span> <br />
                <strong>studying</strong> <em className="italic">smartly</em>
              </h1>
            </motion.div>

            {/* Description */}
            <motion.p
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, delay: 0.2 }}
              className={`${geist.className} mx-auto mb-12 max-w-2xl text-lg leading-relaxed text-zinc-300 bg-black/50 px-4 py-3 rounded-lg border border-white/10 backdrop-blur-sm shadow-lg shadow-black/30 inline-block`}
            >
              Generate questions and get AI tutoring for solutions
            </motion.p>

            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, delay: 0.3 }}
              className="flex flex-col items-center gap-6"
            >
              {/* Decorative Element

              {/* Get started button - red */}
              <div className="flex items-center justify-center gap-3">
                <Link href="/dashboard">
                  <div className="group cursor-pointer bg-transparent gap-2 h-[72px] flex items-center p-[12px] rounded-full">
                    <div className="bg-red-700 hover:bg-red-800 h-[52px] rounded-full flex items-center justify-center text-white transition-colors">
                      <p className="font-semibold tracking-tight mr-4 ml-4 flex items-center gap-2 justify-center text-[18px]">
                        <svg
                          xmlns="http://www.w3.org/2000/svg"
                          width="20"
                          height="20"
                          viewBox="0 0 24 24"
                          fill="none"
                          stroke="currentColor"
                          strokeWidth="2"
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          className="lucide lucide-globe animate-spin"
                        >
                          <circle cx="12" cy="12" r="10"></circle>
                          <path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20"></path>
                          <path d="M2 12h20"></path>
                        </svg>
                        Get started
                      </p>
                    </div>
                    
      {/* Bottom-fixed marquee over hero */}
      <div className="pointer-events-none absolute inset-x-0 bottom-6 z-20 flex justify-center px-4">
        <TeamBanner className="pointer-events-auto w-full max-w-6xl" />
      </div>

                  </div>
                </Link>
                <a
                  href="#features"
                  aria-label="Scroll to features"
                  onClick={(e) => {
                    e.preventDefault()
                    const element = document.getElementById("features")
                    if (element) {
                      const headerOffset = 120
                      const elementPosition = element.getBoundingClientRect().top + window.pageYOffset
                      const offsetPosition = elementPosition - headerOffset
                      window.scrollTo({ top: offsetPosition, behavior: "smooth" })
                    }
                  }}
                >
                  <div className="cursor-pointer h-[52px] w-[80px] rounded-xl bg-red-700 hover:bg-red-800 flex items-center justify-center transition-all duration-200 hover:scale-105 hover:shadow-lg hover:shadow-black/30">
                    <svg
                      xmlns="http://www.w3.org/2000/svg"
                      width="24"
                      height="24"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="2"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      className="text-white rotate-90"
                    >
                      <path d="M5 12h14"></path>
                      <path d="m12 5 7 7-7 7"></path>
                    </svg>
                  </div>
                </a>
              </div>
            </motion.div>
          </div>

          

          
        </div>

        
      </section>
    </>
  )
}
