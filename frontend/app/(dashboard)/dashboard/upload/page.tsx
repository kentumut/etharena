import Link from "next/link"

export default function UploadPage({
  searchParams,
}: {
  searchParams: { name?: string }
}) {
  const fileName = searchParams.name

  return (
    <div className="min-h-screen bg-neutral-950 text-neutral-100">
      <div className="mx-auto flex max-w-3xl flex-col gap-8 px-6 pb-16 pt-20 text-center">
        <p className="text-xs uppercase tracking-[0.5em] text-red-400">Upload Successful</p>
        <h1 className="text-4xl font-semibold">PDF Staged for Analysis</h1>
        <p className="text-neutral-400">
          {fileName ? (
            <>
              <span className="text-neutral-200">{fileName}</span> is ready. Continue to curate metadata or return to the
              command center.
            </>
          ) : (
            "Your document is ready."
          )}
        </p>
        <div className="flex flex-wrap justify-center gap-4">
          <Link
            href="/dashboard"
            className="rounded-full border border-neutral-700 px-6 py-3 text-sm font-medium text-neutral-200 transition hover:border-red-500 hover:text-red-300"
          >
            Back to ETH Arena
          </Link>
          <button className="rounded-full border border-red-500 bg-red-600 px-6 py-3 text-sm font-medium text-neutral-50 shadow-[0_0_20px_rgba(239,68,68,0.3)] transition hover:bg-red-500">
            Continue Workflow
          </button>
        </div>
      </div>
    </div>
  )
}
