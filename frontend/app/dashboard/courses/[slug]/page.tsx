import Link from "next/link"
import { notFound } from "next/navigation"
import { ChevronRight } from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Input } from "@/components/ui/input"

type ExamEntry = {
  id: string
  label: string
  professors: string
  term: "HS" | "FS"
  documents: number
  totalDocuments: number
  hasSolution: boolean
}

type CourseDetail = {
  title: string
  code: string
  offeredIn: string
  semesterOptions: string[]
  formOptions: string[]
  defaultSemester: string
  defaultForm: string
  additionalLabel?: string
  examGroups: Array<{
    groupTitle: string
    exams: ExamEntry[]
  }>
}

const courseDetails: Record<string, CourseDetail> = {
  "algorithmen-und-datenstrukturen": {
    title: "Algorithmen und Datenstrukturen",
    code: "A&D",
    offeredIn: "1. Semester in Bachelor",
    semesterOptions: ["HS", "FS"],
    formOptions: ["Written", "Oral"],
    defaultSemester: "FS",
    defaultForm: "Written",
    additionalLabel: "Additional Exams",
    examGroups: [
      {
        groupTitle: "A&D Exams",
        exams: [
          {
            id: "mock-exam-hs24",
            label: "Mock Exam HS24",
            professors: "Prof. Lengler, Prof. Steurer",
            term: "HS",
            documents: 43,
            totalDocuments: 43,
            hasSolution: true,
          },
          {
            id: "hs24",
            label: "HS24",
            professors: "Prof. Lengler, Prof. Steurer",
            term: "HS",
            documents: 47,
            totalDocuments: 47,
            hasSolution: true,
          },
          {
            id: "fs24",
            label: "FS24",
            professors: "Prof. Lengler, Prof. Steurer",
            term: "FS",
            documents: 47,
            totalDocuments: 47,
            hasSolution: true,
          },
          {
            id: "hs23",
            label: "HS23",
            professors: "Prof. Lengler, Prof. Steurer",
            term: "HS",
            documents: 40,
            totalDocuments: 40,
            hasSolution: true,
          },
          {
            id: "fs23",
            label: "FS23",
            professors: "Prof. Püschel, Prof. Steurer, Faulty Master Solution",
            term: "FS",
            documents: 35,
            totalDocuments: 35,
            hasSolution: true,
          },
          {
            id: "hs22",
            label: "HS22",
            professors: "Prof. Püschel, Prof. Steurer, Faulty Master Solution",
            term: "HS",
            documents: 38,
            totalDocuments: 38,
            hasSolution: true,
          },
          {
            id: "fs22",
            label: "FS22",
            professors: "Prof. Püschel, Prof. Steurer",
            term: "FS",
            documents: 35,
            totalDocuments: 35,
            hasSolution: true,
          },
          {
            id: "hs21",
            label: "HS21",
            professors: "Prof. Püschel, Prof. Steurer",
            term: "HS",
            documents: 38,
            totalDocuments: 38,
            hasSolution: true,
          },
          {
            id: "fs21",
            label: "FS21",
            professors: "Prof. Püschel, Prof. Steurer",
            term: "FS",
            documents: 33,
            totalDocuments: 33,
            hasSolution: true,
          },
        ],
      },
    ],
  },
}

function formatTerm(term: ExamEntry["term"]) {
  return term.toUpperCase()
}

export default async function CourseDetailPage({
  params,
}: {
  params: Promise<{ slug: string }>
}) {
  const { slug } = await params
  const course = courseDetails[slug]

  if (!course) {
    notFound()
  }

  return (
    <div className="min-h-screen bg-neutral-950 text-neutral-100">
      <div className="mx-auto flex max-w-6xl flex-col gap-10 px-6 pb-16 pt-10 md:px-10 lg:pt-14">
        <nav className="flex items-center gap-2 text-xs uppercase tracking-[0.35em] text-neutral-500">
          <Link href="/dashboard" className="transition hover:text-red-300">
            Home
          </Link>
          <ChevronRight className="h-3.5 w-3.5 text-neutral-700" />
          <span className="text-neutral-400">{course.title}</span>
        </nav>

        <header className="flex flex-col gap-6">
          <h1 className="text-4xl font-semibold tracking-tight text-neutral-50">{course.title}</h1>
          <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
            <div className="flex flex-wrap items-center gap-4">
              <div className="flex items-center gap-2">
                <span className="text-xs uppercase tracking-widest text-neutral-500">Semester:</span>
                <div className="flex items-center gap-2 rounded-full border border-neutral-800 bg-neutral-900/70 px-3 py-2">
                  {course.semesterOptions.map((option) => {
                    const isActive = option === course.defaultSemester
                    return (
                      <span
                        key={option}
                        className={`rounded-full px-3 py-1 text-xs font-medium transition ${
                          isActive ? "bg-red-600 text-white shadow-[0_0_15px_rgba(239,68,68,0.3)]" : "text-neutral-400"
                        }`}
                      >
                        {option}
                      </span>
                    )
                  })}
                </div>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-xs uppercase tracking-widest text-neutral-500">Form:</span>
                <div className="flex items-center gap-2 rounded-full border border-neutral-800 bg-neutral-900/70 px-3 py-2">
                  {course.formOptions.map((option) => {
                    const isActive = option === course.defaultForm
                    return (
                      <span
                        key={option}
                        className={`rounded-full px-3 py-1 text-xs font-medium transition ${
                          isActive ? "bg-neutral-800 text-white" : "text-neutral-400"
                        }`}
                      >
                        {option.toUpperCase()}
                      </span>
                    )
                  })}
                </div>
              </div>
              {course.additionalLabel && (
                <button className="text-xs font-medium uppercase tracking-[0.35em] text-red-300 transition hover:text-red-200">
                  {course.additionalLabel}
                </button>
              )}
            </div>
            <div className="relative w-full max-w-xs">
              <Input
                type="search"
                placeholder="Filter..."
                className="h-11 rounded-full border-neutral-800 bg-neutral-900 pl-4 text-sm text-neutral-200 placeholder:text-neutral-500 focus-visible:border-red-500/60 focus-visible:ring-2 focus-visible:ring-red-500/40"
              />
            </div>
          </div>
          <div className="text-sm text-neutral-400">
            <span className="text-neutral-500">Offered in:</span> {course.offeredIn}
          </div>
        </header>

        <section className="space-y-8">
          {course.examGroups.map((group) => (
            <div key={group.groupTitle} className="space-y-4">
              <div className="flex items-center gap-3">
                <input
                  type="checkbox"
                  className="h-4 w-4 rounded border border-neutral-700 bg-neutral-900 accent-red-600 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-red-500/50"
                />
                <h2 className="text-xl font-semibold text-neutral-100">{group.groupTitle}</h2>
              </div>
              <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
                {group.exams.map((exam) => (
                  <label
                    key={exam.id}
                    className="flex cursor-pointer items-start gap-4 rounded-xl border border-neutral-900 bg-neutral-900/50 p-5 transition hover:border-red-500/50 hover:shadow-[0_0_20px_rgba(239,68,68,0.25)]"
                  >
                    <input
                      type="checkbox"
                      className="mt-1 h-4 w-4 rounded border border-neutral-700 bg-neutral-950 accent-red-600 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-red-500/50"
                    />
                    <div className="flex flex-1 flex-col gap-4">
                      <div>
                        <p className="text-lg font-semibold text-neutral-50">{exam.label}</p>
                        <p className="mt-1 text-sm text-neutral-400">{exam.professors}</p>
                      </div>
                      <div className="flex flex-wrap items-center gap-2">
                        <Badge className="border border-neutral-800 bg-neutral-900 px-3 py-1 text-xs font-semibold text-neutral-300">
                          {formatTerm(exam.term)}
                        </Badge>
                        <Badge className="border border-neutral-800 bg-neutral-900 px-3 py-1 text-xs font-semibold text-neutral-300">
                          {`${exam.documents} / ${exam.totalDocuments}`}
                        </Badge>
                        {exam.hasSolution && (
                          <Badge className="bg-emerald-600/80 px-3 py-1 text-xs font-semibold text-neutral-100">
                            Solution
                          </Badge>
                        )}
                      </div>
                    </div>
                  </label>
                ))}
              </div>
            </div>
          ))}
        </section>
      </div>
    </div>
  )
}
