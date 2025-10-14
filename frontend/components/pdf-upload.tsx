"use client";

import { Upload } from "lucide-react";
import type { ChangeEvent, DragEvent } from "react";
import { useCallback, useEffect, useRef, useState } from "react";
import { toast } from "sonner";

import { geist } from "@/lib/fonts";
import { cn } from "@/lib/utils";

interface PdfUploadProps {
    onFileSelect: (file: File) => void;
}

export function PdfUpload({ onFileSelect }: PdfUploadProps) {
    const [isDragging, setIsDragging] = useState(false);
    const fileInputRef = useRef<HTMLInputElement | null>(null);

    const handleFileSelection = useCallback(
        (files: FileList | null | undefined) => {
            if (!files || files.length === 0) {
                return;
            }

            const file = files[0];
            const isPdf =
                file.type === "application/pdf" ||
                file.name.toLowerCase().endsWith(".pdf");

            if (!isPdf) {
                toast.warning("Please upload a PDF file");
                return;
            }

            if (fileInputRef.current) {
                fileInputRef.current.value = "";
            }

            onFileSelect(file);
        },
        [onFileSelect],
    );

    const handleDrop = useCallback(
        (event: DragEvent<HTMLDivElement>) => {
            event.preventDefault();
            event.stopPropagation();
            setIsDragging(false);
            handleFileSelection(event.dataTransfer?.files);
        },
        [handleFileSelection],
    );

    const handleDragOver = useCallback(
        (event: DragEvent<HTMLDivElement>) => {
            event.preventDefault();
            event.stopPropagation();
            if (!isDragging) {
                setIsDragging(true);
            }
        },
        [isDragging],
    );

    const handleDragEnter = useCallback((event: DragEvent<HTMLDivElement>) => {
        event.preventDefault();
        event.stopPropagation();
        setIsDragging(true);
    }, []);

    const handleDragLeave = useCallback((event: DragEvent<HTMLDivElement>) => {
        event.preventDefault();
        event.stopPropagation();
        const nextTarget = event.relatedTarget as Node | null;
        if (!event.currentTarget.contains(nextTarget)) {
            setIsDragging(false);
        }
    }, []);

    const handleInputChange = useCallback(
        (event: ChangeEvent<HTMLInputElement>) => {
            handleFileSelection(event.target.files);
        },
        [handleFileSelection],
    );

    const handleClick = useCallback(() => {
        fileInputRef.current?.click();
    }, []);


    useEffect(() => {
        const handleEnterEvent = (e: KeyboardEvent) => {
            if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                fileInputRef.current?.click();
            }
        }
        window.addEventListener("keydown", handleEnterEvent);
        return () => window.removeEventListener("keydown", handleEnterEvent);
    }, []);

    return (
        <div
            role="button"
            tabIndex={0}
            onClick={handleClick}
            onDragEnter={handleDragEnter}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
            className={cn(
                "group relative w-full max-w-2xl h-[30vh] md:h-[38vh] rounded-2xl border-2 border-dashed bg-neutral-900/60 transition",
                "hover:bg-neutral-900/80 focus:outline-none focus:ring-2 focus:ring-neutral-500/30",
                "cursor-pointer",
                isDragging
                    ? "border-neutral-500 animate-pulse bg-neutral-900/80"
                    : "border-neutral-700",
            )}
        >
            <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center gap-3">
                <Upload
                    className={cn(
                        "h-8 w-8 transition text-neutral-400 group-hover:text-red-600",
                        isDragging && "text-red-600",
                    )}
                />
                <span
                    className={`${geist.className} text-xl font-semibold text-neutral-200`}
                >
                    Upload PDF
                </span>
                <span
                    className={`${geist.className} text-sm text-neutral-500 select-none`}
                >
                    Drag & drop your file here or click to browse
                </span>
            </div>
            <input
                ref={fileInputRef}
                type="file"
                accept="application/pdf,.pdf"
                onChange={handleInputChange}
                className="hidden"
                aria-label="Upload PDF file"
            />
        </div>
    );
}
