"use client";

import { EditorContent, useEditor } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import { isBoolean, throttle } from "lodash";
import { Flag, MinusIcon, PlusIcon, Sparkles, X } from "lucide-react";
import Link from "next/link";
import { getDocument, GlobalWorkerOptions } from "pdfjs-dist";
import type { ChangeEvent, MouseEvent, WheelEvent } from "react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { toast } from "sonner";

import { LatexRenderer } from "@/components/LatexRenderer";
import MathLoader from "@/components/MathLoader";
import { FeedbackDialog } from "@/components/feedback";
import { PdfUpload } from "@/components/pdf-upload";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { apiClient } from "@/lib/fetching";
import { geist } from "@/lib/fonts";
import {
  AnswerType,
  checkAnswer,
  generateQuestion,
  getHint,
  type Question,
} from "@/lib/services/questionsService";
import { cn } from "@/lib/utils";

import { useGreeting } from "@/hooks/use-greeting";

// Configure PDF.js worker - using local copy from public directory
GlobalWorkerOptions.workerSrc = "/pdf.worker.min.mjs";

type SelectionRect = {
  top: number;
  left: number;
  width: number;
  height: number;
};

type RenderedPage = {
  page: number;
  width: number;
  height: number;
  dataUrl: string;
};

type PageSelection = SelectionRect & { page: number };

const pageSpacing = 32;
const renderScale = 1.5;

const clampScale = (value: number) => Math.min(Math.max(Number(value.toFixed(2)), 0.5), 3);

export default function EthArenaPage() {
  const { greeting, isLoading: isGreetingLoading } = useGreeting()

  const [pdfName, setPdfName] = useState<string | null>(null);
  const [pdfScale, setPdfScale] = useState(1);
  const [isLoadingPdf, setIsLoadingPdf] = useState(false);

  const [renderedPages, setRenderedPages] = useState<RenderedPage[]>([]);
  const pdfUploaded = useMemo(() => renderedPages.length > 0, [renderedPages]);
  const pageRefs = useRef<Record<number, HTMLDivElement | null>>({});
  const pdfContainerRef = useRef<HTMLDivElement | null>(null);

  const [selections, setSelections] = useState<PageSelection[]>([]);
  const [currentSelection, setCurrentSelection] =
    useState<PageSelection | null>(null);
  const [selectionConfirmed, setSelectionConfirmed] = useState(false);

  const [questionData, setQuestionData] = useState<Question | null>(null);
  const [isGeneratingQuestion, setIsGeneratingQuestion] = useState(false);

  const [isCheckingAnswer, setIsCheckingAnswer] = useState(false);
  const [isAnswerCorrect, setIsAnswerCorrect] = useState<boolean | null>(null);

  const [showSolution, setShowSolution] = useState(false);

  const [hints, setHints] = useState<string[]>([]);
  const [isLoadingHint, setIsLoadingHint] = useState(false);

  const [showFlagModal, setShowFlagModal] = useState(false);

  const [numericAnswer, setNumericAnswer] = useState("");
  const [trueFalseAnswer, setTrueFalseAnswer] = useState<"True" | "False" | "">(
    "",
  );
  const [multiChoiceSelections, setMultiChoiceSelections] = useState<number[]>(
    [],
  );
  const currentAnswerType = questionData?.answerType ?? AnswerType.OPENENDED;
  const multiChoiceOptions = useMemo(() => {
    if (!questionData?.answerOptions) return [];
    return questionData.answerOptions;
  }, [questionData?.answerOptions]);

  const resetPdfState = useCallback(() => {
    setRenderedPages([]);
    setSelections([]);
    setPdfName(null);
    setCurrentSelection(null);
    setSelectionConfirmed(false);
    setQuestionData(null);
    setIsLoadingPdf(false);
    resetAnswerFeedback();
  }, []);

  const [editorContent, setEditorContent] = useState("");

  const editor = useEditor({
    extensions: [StarterKit],
    content: "",
    immediatelyRender: false,
    onUpdate: ({ editor }) => {
      setEditorContent(editor.getText());
    },
  });

  const loadImage = useCallback((src: string) => {
    return new Promise<HTMLImageElement>((resolve, reject) => {
      const image = new window.Image();
      image.decoding = "async";
      image.onload = () => resolve(image);
      image.onerror = () => reject(new Error("Failed to load page image"));
      image.src = src;
    });
  }, []);

  const createSelectionFile = useCallback(
    async (selection: PageSelection) => {
      const pageData = renderedPages.find(
        (page) => page.page === selection.page,
      );
      if (!pageData) {
        throw new Error("Unable to locate page data for selection");
      }

      const image = await loadImage(pageData.dataUrl);
      const safeWidth = Math.max(
        1,
        Math.min(selection.width, pageData.width - selection.left),
      );
      const safeHeight = Math.max(
        1,
        Math.min(selection.height, pageData.height - selection.top),
      );
      const width = Math.round(safeWidth);
      const height = Math.round(safeHeight);

      const canvas = document.createElement("canvas");
      const context = canvas.getContext("2d");
      if (!context) {
        throw new Error("Unable to prepare canvas for selection capture");
      }
      canvas.width = width;
      canvas.height = height;
      context.drawImage(
        image,
        selection.left,
        selection.top,
        safeWidth,
        safeHeight,
        0,
        0,
        width,
        height,
      );

      const blob = await new Promise<Blob>((resolve, reject) => {
        canvas.toBlob((result) => {
          if (result) {
            resolve(result);
          } else {
            reject(new Error("Failed to capture selection image"));
          }
        }, "image/png");
      });

      return new File([blob], `selection-${selection.page}-${Date.now()}.png`, {
        type: "image/png",
      });
    },
    [loadImage, renderedPages],
  );

  const renderPdfDocument = useCallback(async (buffer: ArrayBuffer) => {
    try {
      const pdf = await getDocument({ data: buffer }).promise;
      pageRefs.current = {};
      const pages: RenderedPage[] = [];

      for (let pageNumber = 1; pageNumber <= pdf.numPages; pageNumber++) {
        const page = await pdf.getPage(pageNumber);
        const viewport = page.getViewport({ scale: renderScale });
        const canvas = document.createElement("canvas");
        const context = canvas.getContext("2d");
        if (!context) continue;
        canvas.width = viewport.width;
        canvas.height = viewport.height;
        await page.render({ canvasContext: context, viewport }).promise;
        pages.push({
          page: pageNumber,
          width: viewport.width,
          height: viewport.height,
          dataUrl: canvas.toDataURL("image/png"),
        });
      }

      setRenderedPages(pages);
      setSelections([]);
      setCurrentSelection(null);
      setSelectionConfirmed(false);
      setPdfScale(0.8);
    } catch (err) {
      console.error("Failed to process PDF", err);
      toast.error("Could not render this PDF. Please try another file.");
      setRenderedPages([]);
    }
  }, []);

  const zoomBy = useCallback(
    (delta: number, origin?: { x: number; y: number }) => {
      setPdfScale((prev) => {
        const next = clampScale(prev + delta);
        if (!pdfContainerRef.current || next === prev) return prev;
        const container = pdfContainerRef.current;
        const rect = container.getBoundingClientRect();
        const originX = origin?.x ?? rect.width / 2;
        const originY = origin?.y ?? rect.height / 2;
        const focusX = (originX + container.scrollLeft) / prev;
        const focusY = (originY + container.scrollTop) / prev;
        container.scrollLeft = focusX * next - originX;
        container.scrollTop = focusY * next - originY;
        return next;
      });
    },
    [clampScale],
  );

  const zoomTo = useCallback(
    (target: number, origin?: { x: number; y: number }) => {
      setPdfScale((prev) => {
        const next = clampScale(target);
        if (!pdfContainerRef.current || next === prev) return prev;
        const container = pdfContainerRef.current;
        const rect = container.getBoundingClientRect();
        const originX = origin?.x ?? rect.width / 2;
        const originY = origin?.y ?? rect.height / 2;
        const focusX = (originX + container.scrollLeft) / prev;
        const focusY = (originY + container.scrollTop) / prev;
        container.scrollLeft = focusX * next - originX;
        container.scrollTop = focusY * next - originY;
        return next;
      });
    },
    [clampScale],
  );

  const handleWheelZoom = useCallback(
    (event: WheelEvent<HTMLDivElement>) => {
      if (event.ctrlKey || event.metaKey) {
        event.preventDefault();
        event.stopPropagation();
        const delta = -event.deltaY / 500;
        if (Math.abs(delta) > 0) {
          zoomBy(delta, {
            x:
              event.clientX -
              (pdfContainerRef.current?.getBoundingClientRect().left ?? 0),
            y:
              event.clientY -
              (pdfContainerRef.current?.getBoundingClientRect().top ?? 0),
          });
        }
      }
    },
    [zoomBy],
  );

  const handleFileSelection = useCallback(
    (file: File) => {
      setIsLoadingPdf(true);
      setPdfName(file.name);
      setQuestionData(null);
      void file
        .arrayBuffer()
        .then((buffer) => {
          renderPdfDocument(buffer);
        })
        .catch((err) => {
          console.error("Failed to read PDF file", err);
          toast.error("Could not read this PDF file.");
          setRenderedPages([]);
          setIsLoadingPdf(false);
        })
    },
    [renderPdfDocument],
  );

  useEffect(() => {
    if (pdfUploaded) setIsLoadingPdf(false);
  }, [pdfUploaded])

  const getRelativePosition = useCallback(
    (event: MouseEvent<HTMLDivElement>, pageNumber: number) => {
      const pageElement = pageRefs.current[pageNumber];
      if (!pageElement) return { x: 0, y: 0 };
      const bounds = pageElement.getBoundingClientRect();
      return {
        x: (event.clientX - bounds.left) / pdfScale,
        y: (event.clientY - bounds.top) / pdfScale,
      };
    },
    [pdfScale],
  );

  const normalizeRect = useCallback(
    ({ page, top, left, width, height }: PageSelection): PageSelection => {
      const normalizedWidth = Math.abs(width);
      const normalizedHeight = Math.abs(height);
      const normalizedLeft = width < 0 ? left + width : left;
      const normalizedTop = height < 0 ? top + height : top;
      return {
        page,
        top: normalizedTop,
        left: normalizedLeft,
        width: normalizedWidth,
        height: normalizedHeight,
      };
    },
    [],
  );

  const handleSelectStart = useCallback(
    (event: MouseEvent<HTMLDivElement>) => {
      if (event.button !== 0) return;
      const target = event.target as HTMLElement;
      if (target?.dataset?.selectionType === "saved") {
        return;
      }
      const pageNumber = Number(
        (event.currentTarget as HTMLElement).dataset.page,
      );
      if (!pageNumber) return;
      event.preventDefault();
      const { x, y } = getRelativePosition(event, pageNumber);
      setCurrentSelection({
        page: pageNumber,
        top: y,
        left: x,
        width: 0,
        height: 0,
      });
    },
    [getRelativePosition],
  );

  const handleSelectMove = useCallback(
    (event: MouseEvent<HTMLDivElement>) => {
      if (!currentSelection || event.buttons !== 1) return;
      const pageNumber = Number(
        (event.currentTarget as HTMLElement).dataset.page,
      );
      if (pageNumber !== currentSelection.page) return;
      event.preventDefault();
      const { x, y } = getRelativePosition(event, pageNumber);
      setCurrentSelection((prev) =>
        prev ? { ...prev, width: x - prev.left, height: y - prev.top } : null,
      );
    },
    [currentSelection, getRelativePosition],
  );

  const handleSelectEnd = useCallback(() => {
    if (!currentSelection) return;
    const normalized = normalizeRect(currentSelection);
    if (normalized.width < 12 || normalized.height < 12) {
      setCurrentSelection(null);
      return;
    }
    setSelections((prev) => [...prev, normalized]);
    setCurrentSelection(null);
  }, [currentSelection, normalizeRect]);

  const generateQuestionForSelections = useCallback(async () => {
    if (renderedPages.length === 0 || selections.length === 0) {
      toast.error("Highlight a region before generating a question.");
      return;
    }
    try {
      setIsGeneratingQuestion(true);
      toast.dismiss();
      const targetSelection = selections[0];
      const file = await createSelectionFile(targetSelection);
      const question = await generateQuestion({ source: file });
      setQuestionData(question);
    } catch (err) {
      console.error("Failed to generate question", err);
      toast.error(
        err instanceof Error ? err.message : "Failed to generate question",
      );
    } finally {
      setIsGeneratingQuestion(false);
    }
  }, [createSelectionFile, renderedPages.length, selections]);

  const handleConfirmSelections = useCallback(() => {
    if (selections.length === 0 || renderedPages.length === 0) return;
    setSelectionConfirmed(true);
    void generateQuestionForSelections();
  }, [generateQuestionForSelections, renderedPages.length, selections.length]);

  const resetAnswerFeedback = useCallback(() => {
    setIsAnswerCorrect(null);
    setShowSolution(false);
  }, []);

  const handleClearSelections = useCallback(() => {
    setSelections([]);
    setCurrentSelection(null);
    setSelectionConfirmed(false);
    setQuestionData(null);
    resetAnswerFeedback();
    setHints([]);
    setIsGeneratingQuestion(false);
    setIsCheckingAnswer(false);
    setNumericAnswer("");
    setTrueFalseAnswer("");
    setMultiChoiceSelections([]);
    if (editor) {
      editor.commands.setContent("");
    }
  }, [editor, resetAnswerFeedback]);

  const handleRemoveSelection = useCallback((index: number) => {
    setSelections((prev) => prev.filter((_, i) => i !== index));
  }, []);

  const handleGenerateQuestion = useCallback(async () => {
    void generateQuestionForSelections();
  }, [generateQuestionForSelections]);

  const getUserAnswer = useCallback((): string => {
    switch (currentAnswerType) {
      case AnswerType.NUMERIC:
        return numericAnswer.trim();
      case AnswerType.TRUEFALSE:
        return trueFalseAnswer;
      case AnswerType.MULTIPLECHOICE: {
        if (multiChoiceSelections.length === 0) return "";
        const sorted = [...multiChoiceSelections].sort((a, b) => a - b);
        return sorted.map((index) => multiChoiceOptions[index]).join(", ");
      }
      case AnswerType.OPENENDED:
      default:
        return editorContent.trim();
    }
  }, [
    currentAnswerType,
    editorContent,
    multiChoiceSelections,
    numericAnswer,
    trueFalseAnswer,
    multiChoiceOptions,
  ]);

  const isAnswerAvailable = useMemo(() => {
    if (!questionData) return false;
    const userAnswer = getUserAnswer();
    return userAnswer.trim().length > 0;
  }, [questionData, getUserAnswer]);

  const handleCheckAnswer = useCallback(async () => {
    if (!questionData) return;
    const userAnswer = getUserAnswer();
    try {
      setIsCheckingAnswer(true);
      const result = await checkAnswer({
        questionId: questionData.id,
        userAnswer,
        expectedAnswer: questionData.answer?.value,
        answerType: questionData.answerType,
      });
      setIsAnswerCorrect(result);
      setShowSolution(false);
    } finally {
      setIsCheckingAnswer(false);
    }
  }, [getUserAnswer, questionData]);

  const handleNumericChange = useCallback(
    (event: ChangeEvent<HTMLInputElement>) => {
      setNumericAnswer(event.target.value);
      resetAnswerFeedback();
    },
    [resetAnswerFeedback],
  );

  const handleTrueFalseSelect = useCallback(
    (value: "True" | "False") => {
      setTrueFalseAnswer((prev) => (prev === value ? "" : value));
      resetAnswerFeedback();
    },
    [resetAnswerFeedback],
  );

  const handleToggleMultiChoice = useCallback(
    (index: number, checked: boolean) => {
      setMultiChoiceSelections((prev) => {
        if (checked) {
          if (prev.includes(index)) return prev;
          return [...prev, index];
        }
        return prev.filter((item) => item !== index);
      });
      resetAnswerFeedback();
    },
    [resetAnswerFeedback],
  );

  const handleToggleSolution = useCallback(() => {
    setShowSolution((prev) => !prev);
  }, []);

  const handleFlagQuestion = useCallback(() => {
    setShowFlagModal(true);
  }, []);

  const handleConfirmFlag = useCallback(async () => {
    if (!questionData) return;

    try {
      // Call API to flag/delete the question
      await apiClient.fetchJson(`/question/flag/${questionData.id}`, {
        method: "DELETE",
      });

      toast.success("Question flagged and removed successfully");

      // Clear the question and close modal
      setQuestionData(null);
      resetAnswerFeedback();
      setHints([]);
      setShowFlagModal(false);
    } catch (error) {
      console.error("Failed to flag question:", error);
      toast.error("Failed to flag question. Please try again.");
    }
  }, [questionData, resetAnswerFeedback]);

  const handleCancelFlag = useCallback(() => {
    setShowFlagModal(false);
  }, []);

  const getHintThrottled = useMemo(
    () =>
      throttle(async (data: { questionId: string; hints?: string[] }) => {
        try {
          setIsLoadingHint(true);
          return await getHint(data);
        } finally {
          setIsLoadingHint(false);
        }
      }, 30000),
    [],
  );

  const handleGetHint = useCallback(async () => {
    if (!questionData) return;
    try {
      setIsLoadingHint(true);
      const hint = await getHintThrottled({
        questionId: questionData.id,
        hints,
      });
      setHints((prev) => [...prev, hint]);
    } finally {
      setIsLoadingHint(false);
    }
  }, [questionData, hints]);

  useEffect(() => {
    const handleKey = (event: KeyboardEvent) => {
      if (
        event.key === "Enter" &&
        selections.length > 0 &&
        renderedPages.length > 0 &&
        questionData === null
      ) {
        event.preventDefault();
        void handleConfirmSelections();
      }
    };

    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, [handleConfirmSelections, renderedPages.length, selections.length]);

  // Prevent browser zoom on PDF container
  useEffect(() => {
    const container = pdfContainerRef.current;
    if (!container) return;

    const preventBrowserZoom = (event: globalThis.WheelEvent) => {
      if (event.ctrlKey || event.metaKey) {
        event.preventDefault();
      }
    };

    container.addEventListener("wheel", preventBrowserZoom, { passive: false });
    return () => {
      container.removeEventListener("wheel", preventBrowserZoom);
    };
  }, [pdfUploaded]);

  useEffect(() => {
    if (selectionConfirmed && selections.length === 0) {
      setSelectionConfirmed(false);
      setQuestionData(null);
    }
  }, [selectionConfirmed, selections.length]);

  const resetAnswerState = useCallback(() => {
    setNumericAnswer("");
    setTrueFalseAnswer("");
    setMultiChoiceSelections([]);
    setIsCheckingAnswer(false);
    resetAnswerFeedback();
    setHints([]);
  }, []);

  useEffect(() => {
    resetAnswerState();
  }, [editor, questionData?.id, resetAnswerState]);

  useEffect(() => {
    setMultiChoiceSelections((prev) => {
      const maxIndex = multiChoiceOptions.length;
      const filtered = prev.filter((index) => index < maxIndex);
      if (filtered.length !== prev.length) {
        resetAnswerFeedback();
      }
      return filtered;
    });
  }, [multiChoiceOptions.length, resetAnswerFeedback]);

  const contentWidth = useMemo(() => {
    if (renderedPages.length === 0) return 0;
    return renderedPages.reduce((max, page) => Math.max(max, page.width), 0);
  }, [renderedPages]);

  const contentHeight = useMemo(() => {
    if (renderedPages.length === 0) return 0;
    return renderedPages.reduce(
      (sum, page, index) =>
        sum +
        page.height +
        (index < renderedPages.length - 1 ? pageSpacing : 0),
      0,
    );
  }, [renderedPages]);

  const renderAnswerInput = () => {
    if (!questionData) return null;

    switch (currentAnswerType) {
      case AnswerType.NUMERIC:
        return (
          <div className="flex flex-col gap-3">
            <Label
              htmlFor="numeric-answer-input"
              className="text-[10px] uppercase tracking-[0.3em] text-neutral-400"
            >
              Numeric Answer
            </Label>
            <Input
              id="numeric-answer-input"
              type="number"
              inputMode="decimal"
              placeholder="Enter a numeric value…"
              value={numericAnswer}
              onChange={handleNumericChange}
              className="max-w-xs bg-neutral-900/60 text-sm text-neutral-100"
            />
            <p className="text-xs text-neutral-500">
              Provide a numeric response. Decimals are supported.
            </p>
          </div>
        );
      case AnswerType.TRUEFALSE: {
        const boolOptions = questionData?.answerOptions || ["True", "False"];
        return (
          <div className="flex flex-col gap-3">
            <p className="text-[10px] uppercase tracking-[0.3em] text-neutral-400">
              True or False
            </p>
            <div className="flex flex-wrap gap-3">
              {boolOptions.map((option) => (
                <Button
                  key={option}
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() =>
                    handleTrueFalseSelect(option as "True" | "False")
                  }
                  className={cn(
                    "flex-1 min-w-[120px] border-neutral-700 bg-neutral-900 text-neutral-100 hover:border-green-500/60 hover:bg-neutral-800",
                    trueFalseAnswer === option ? "border-blue-700" : "",
                    trueFalseAnswer === option
                      ? option.toLowerCase() === "true"
                        ? "bg-green-500/10 text-green-200"
                        : "bg-red-500/10 text-red-200"
                      : "",
                  )}
                  style={
                    trueFalseAnswer === option
                      ? { borderWidth: "2px", borderColor: "#fff" }
                      : undefined
                  }
                >
                  {option}
                </Button>
              ))}
            </div>
            <p className="text-xs text-neutral-500">
              Tap an option again to clear your choice.
            </p>
          </div>
        );
      }
      case AnswerType.MULTIPLECHOICE: {
        if (!multiChoiceOptions || multiChoiceOptions.length === 0) {
          return (
            <p className="text-sm text-neutral-500 select-none">
              No options available for this question.
            </p>
          );
        }

        return (
          <div className="flex flex-col gap-4 h-full overflow-hidden">
            <p className="text-[10px] uppercase tracking-[0.3em] text-neutral-400 ms-auto flex-shrink-0 select-none">
              {multiChoiceOptions.length} options
            </p>
            <div className="flex flex-col gap-2 overflow-y-auto flex-1 min-h-0">
              {multiChoiceOptions.map((option, optionIndex) => {
                const checkboxId = `multi-choice-${optionIndex}`;
                const isChecked = multiChoiceSelections.includes(optionIndex);
                return (
                  <div
                    key={checkboxId}
                    className="flex items-center justify-between rounded-lg border border-neutral-800 bg-neutral-900/50 px-3 py-3 text-sm transition hover:border-red-500/60"
                  >
                    <div className="flex items-center gap-3">
                      <Checkbox
                        id={checkboxId}
                        checked={isChecked}
                        onCheckedChange={(checked) =>
                          handleToggleMultiChoice(optionIndex, checked === true)
                        }
                        className="h-5 w-5"
                      />
                      <Label
                        htmlFor={checkboxId}
                        className="cursor-pointer text-sm text-neutral-200"
                      >
                        {option}
                      </Label>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        );
      }
      case AnswerType.OPENENDED:
      default:
        if (!editor) {
          return <p className="text-sm text-neutral-500">Loading editor…</p>;
        }
        return (
          <div
            className="h-full text-left text-sm leading-relaxed text-neutral-100 focus:outline-none"
            onClick={() => editor.commands.focus()}
          >
            <EditorContent editor={editor} />
          </div>
        );
    }
  };

  return (
    <div className="relative h-screen w-full overflow-hidden bg-neutral-950 text-neutral-100">
      <video
        autoPlay
        loop
        muted
        playsInline
        className="pointer-events-none absolute inset-0 h-full w-full object-cover"
        aria-hidden="true"
      >
        <source src="/arena.mp4" type="video/mp4" />
      </video>
      <div className="absolute inset-0 bg-black/70" aria-hidden="true" />
      <div className="relative z-10 mx-auto flex flex-col w-full h-full gap-12 px-6 pb-16 pt-12 md:px-10 lg:pt-16">
        <Link
          href="/"
          className="fixed top-6 left-6 z-20 flex items-center gap-2"
        >
          <img
            src="/eth-arena-logo.png"
            alt="ETH Arena"
            className="h-8 w-8 rounded-md object-cover"
          />
          <span
            className={`${geist.className} text-red-600 font-black tracking-wider`}
            style={{
              fontSize: "1.25rem",
              lineHeight: "1.75rem",
              fontWeight: 900,
              WebkitTextStroke: "0.6px currentColor",
            }}
          >
            ETH Arena
          </span>
        </Link>
        <div className="fixed top-6 right-6 z-20 text-red-600 font-bold select-none">
          {isGreetingLoading ? "Loading..." : greeting}
        </div>

        {!pdfUploaded && !isLoadingPdf && (
          <div className="flex flex-col flex-1 items-center gap-3 text-center">
            <h1
              id="main-title"
              className="mb-0 mt-4 text-3xl font-bold tracking-tight text-foreground sm:text-4xl lg:text-5xl transform translate-y-6 sm:translate-y-8 lg:translate-y-10 select-none"
              style={{ textShadow: "0 2px 12px rgba(0,0,0,0.35)" }}
            >
              What are we studying together?
            </h1>
            <div className="mt-6 md:mt-8 flex w-full justify-center items-center min-h-[35vh] md:min-h-[45vh]">
              <PdfUpload onFileSelect={handleFileSelection} />
            </div>
          </div>
        )}

        {isLoadingPdf && (
          <div className="flex flex-col flex-1 items-center justify-center gap-4 text-center">
            <MathLoader />
            <p className="text-lg text-neutral-300 select-none">
              Processing your PDF...
            </p>
          </div>
        )}

        {pdfUploaded && (
          <div className="flex w-full flex-col flex-grow gap-6 lg:flex-row overflow-hidden h-full mt-4">
            <div className="flex w-full flex-col gap-2 rounded-2xl border border-neutral-800/80 bg-black/40 p-5 shadow-[0_0_25px_rgba(239,68,68,0.2)] lg:w-1/2">
              {/* Left Header */}
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-neutral-800/70 text-sm text-neutral-300 text-center grow">
                <div className="flex items-center gap-3 w-2/3 justify-start text-start">
                  <div
                    onClick={resetPdfState}
                  >
                    <X className="w-8 h-8 text-gray-500 font-large cursor-pointer hover:text-gray-600 transition-colors duration-300" />
                  </div>
                  <p className="flex-1 truncate text-neutral-200 text-xl select-none" title={pdfName || undefined}>{pdfName || 'PDF Workspace'}</p>
                </div>
                <div className="flex flex-col items-end gap-1">
                  <div className="flex gap-2 items-center select-none">
                    <span className="text-xs uppercase tracking-[0.3em] text-red-300">
                      Captured Regions
                    </span>
                    <span className="text-[14px] font-bold uppercase tracking-[0.2em] text-neutral-500">
                      {selections.length}
                    </span>
                  </div>
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    onClick={handleClearSelections}
                    disabled={selections.length === 0}
                    className="border-neutral-800 text-xs uppercase tracking-[0.2em] text-neutral-300 hover:border-red-400/60 hover:text-red-200"
                  >
                    Reset
                  </Button>
                </div>
              </div>
              {/* Left Side PDF Viewer */}
              <div className="relative w-full overflow-hidden">
                {/* Fixed zoom controls - outside scrollable area */}

                <div className="absolute bottom-2 right-2 z-50 flex items-center gap-1 px-3 py-1 text-[10px] uppercase tracking-[0.35em] text-neutral-300 bg-black/70 rounded-xl">
                  <Button
                    type="button"
                    size="sm"
                    variant="ghost"
                    onClick={() => zoomBy(-0.1)}
                    className="h-6 w-6 text-neutral-200  hover:text-red-500 transition-colors duration-300"
                  >
                    <MinusIcon className="w-6 h-6" />
                  </Button>
                  {/* Add tooltip */}
                  <Button
                    aria-label="Reset zoom"
                    title="Reset zoom"
                    type="button"
                    size="sm"
                    variant="ghost"
                    className="h-6 px-2 hover:text-red-500 !bg-transparent !hover:bg-transparent transition-colors duration-300 text-[14px] tracking-[0.1em]" onClick={() => zoomTo(1)}
                  >
                    {Math.round(pdfScale * 100)}%
                  </Button>
                  <Button
                    type="button"
                    size="sm"
                    variant="ghost"
                    color="red"
                    onClick={() => zoomBy(0.1)}
                    className="h-6 w-6 text-neutral-200 hover:text-red-500 transition-colors duration-300"
                  >
                    <PlusIcon className="w-6 h-6" />
                  </Button>
                </div>
                <div
                  ref={pdfContainerRef}
                  className="relative flex flex-col bg-black/40 overflow-hidden overflow-y-auto h-full"
                  onWheel={handleWheelZoom}
                >

                  <div
                    className="relative mx-auto flex flex-col"
                    style={{
                      width: contentWidth * pdfScale,
                      height: contentHeight * pdfScale,
                    }}
                  >
                    {" "}
                    <div
                      className="absolute top-0 left-0 origin-top-left"
                      style={{
                        transform: `scale(${pdfScale})`,
                        width: contentWidth,
                        height: contentHeight,
                      }}
                    >
                      {renderedPages.map((page, index) => {
                        const pageSelections = selections.filter(
                          (selection) => selection.page === page.page,
                        );
                        const activeSelection =
                          currentSelection?.page === page.page
                            ? normalizeRect(currentSelection)
                            : null;
                        return (
                          <div
                            key={page.page}
                            className="relative mx-auto"
                            style={{
                              width: page.width,
                              height: page.height,
                              marginBottom:
                                index < renderedPages.length - 1
                                  ? pageSpacing
                                  : 0,
                            }}
                          >
                            <img
                              src={page.dataUrl}
                              alt={`Page ${page.page}`}
                              width={page.width}
                              height={page.height}
                              className="pointer-events-none select-none"
                              style={{
                                width: page.width,
                                height: page.height,
                                display: "block",
                              }}
                            />
                            <div
                              ref={(el) => {
                                pageRefs.current[page.page] = el;
                              }}
                              data-page={page.page}
                              className="absolute inset-0"
                              onMouseDown={handleSelectStart}
                              onMouseMove={handleSelectMove}
                              onMouseUp={handleSelectEnd}
                              onMouseLeave={handleSelectEnd}
                            >
                              {pageSelections.map((selection, idx) => (
                                <div
                                  key={`saved-${page.page}-${idx}`}
                                  className="absolute border border-red-400/80 bg-red-500/20"
                                  style={{
                                    top: selection.top,
                                    left: selection.left,
                                    width: selection.width,
                                    height: selection.height,
                                  }}
                                  data-selection-type="saved"
                                  onClick={(event) => {
                                    event.stopPropagation();
                                    const indexInAll = selections.findIndex(
                                      (item) => item === selection,
                                    );
                                    if (indexInAll !== -1) {
                                      handleRemoveSelection(indexInAll);
                                    }
                                  }}
                                />
                              ))}
                              {activeSelection && (
                                <div
                                  className="absolute border border-red-500/90 bg-red-500/25"
                                  style={{
                                    top: activeSelection.top,
                                    left: activeSelection.left,
                                    width: activeSelection.width,
                                    height: activeSelection.height,
                                  }}
                                />
                              )}
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                </div>
              </div>
            </div>

            <div className="w-1/2 h-full rounded-2xl border border-neutral-800 bg-black/40 p-5 shadow-[0_0_25px_rgba(239,68,68,0.2)] flex flex-col grow min-h-0">
              {/* Right Side Header */}
              <div className="flex flex-row justify-between flex-0 mb-4">
                <h3 className="text-sm font-semibold uppercase tracking-[0.3em] text-red-300 select-none">
                  Questions
                </h3>
                <div className="flex flex-row gap-2">
                  {questionData?.aiGen && (
                    <Button
                      type="button"
                      size="sm"
                      onClick={handleFlagQuestion}
                      variant="outline"
                      className="border border-orange-500/60 bg-orange-600/20 text-xs uppercase tracking-[0.3em] text-orange-200 hover:bg-orange-600/40"
                    >
                      <Flag className="w-3 h-3 mr-1" />
                      Flag
                    </Button>
                  )}
                  <Button
                    type="button"
                    size="sm"
                    onClick={handleGenerateQuestion}
                    disabled={
                      isGeneratingQuestion ||
                      selections.length === 0 ||
                      renderedPages.length === 0
                    }
                    className="border border-red-500/60 bg-red-600/80 text-xs uppercase tracking-[0.3em] text-neutral-50 hover:bg-red-500 disabled:cursor-not-allowed disabled:border-neutral-800 disabled:bg-neutral-900/40 disabled:text-neutral-500"
                  >
                    {isGeneratingQuestion
                      ? "Generating…"
                      : <div className="flex items-center gap-4 px-2 py-1"><Sparkles /> Generate</div>}
                  </Button>
                </div>
              </div>

              {questionData === null && !isGeneratingQuestion &&
                <div className="text-sm text-neutral-400 items-center w-full flex-1 justify-center mt-8">
                  <div className="text-center select-none">
                    {selections.length === 0 ? <p>
                      Highlight some areas on the PDF to start generation.
                    </p> : <p>
                      Hit <span className="text-red-300">Enter</span> or generate button to start.
                    </p>}
                  </div>
                </div>}

              {isGeneratingQuestion && (
                <div className="flex-1 flex grow justify-center items-center">
                  <MathLoader />
                </div>
              )}
              {/* Question-Answer Component */}
              {!isGeneratingQuestion && (questionData !== null) && (
                <div className="flex flex-col gap-3 overflow-hidden flex-1">
                  <div className="rounded-xl border border-neutral-800 bg-neutral-700/80 p-3 text-left relative flex-shrink-0">
                    <div className="overflow-y-auto max-h-48 p-2">
                      <LatexRenderer text={questionData.question} />
                    </div>
                    <div
                      className={cn(
                        "absolute bottom-2 right-4 px-2 py-1 rounded text-[10px] uppercase tracking-wider font-semibold",
                        questionData.aiGen
                          ? "bg-purple-500/20 text-purple-300 border border-purple-500/40"
                          : "bg-blue-500/20 text-blue-300 border border-blue-500/40",
                      )}
                    >
                      {questionData.aiGen ? "AI" : "Real Exam"}
                    </div>
                  </div>
                  <div
                    className={cn(
                      "rounded-xl border p-4 flex flex-col min-h-0 flex-shrink-0 bg-neutral-950/80 flex-1 overflow-hidden",
                      isAnswerCorrect === true
                        ? "border-green-500/80"
                        : isAnswerCorrect === false
                          ? "border-red-500/80 "
                          : questionData.answerType === AnswerType.OPENENDED ? "border" : "border-transparent",
                    )
                    }
                  >
                    {renderAnswerInput()}
                  </div>
                  {showSolution ? (
                    <div className="rounded-xl border border-neutral-800 bg-neutral-900/70 p-3 text-left overflow-y-auto flex-shrink-0 max-h-48">
                      <p
                        className={`${geist.className} text-xs uppercase tracking-[0.3em] text-neutral-400`}
                      >
                        Solution
                      </p>
                      <p
                        className={`${geist.className} mt-2 text-sm text-neutral-100 whitespace-pre-wrap`}
                      >
                        {questionData.answer?.value}
                      </p>
                    </div>
                  ) : hints.length > 0 && (
                    <div className="flex flex-col gap-2 overflow-y-auto flex-shrink-0 max-h-1/4">
                      {hints.reverse().map((hint, index) => (
                        <div
                          key={index}
                          className="rounded-lg border border-neutral-800 bg-neutral-900/70 p-2 text-left"
                        >
                          <p
                            className={`${geist.className} text-[10px] uppercase tracking-[0.3em] text-neutral-400 m-1`}
                          >
                            Hint {index + 1}
                          </p>
                          <LatexRenderer text={hint} />
                        </div>
                      ))}
                    </div>
                  )}

                  <div className="flex items-end justify-between gap-3 flex-wrap">
                    <div className="flex items-center gap-2">
                      <Button
                        type="button"
                        size="sm"
                        onClick={handleGetHint}
                        disabled={isLoadingHint}
                        className="border border-neutral-700 bg-neutral-900 text-neutral-100 hover:bg-neutral-800 disabled:opacity-70"
                      >
                        {isLoadingHint ? "Generating…" : "Give me a hint"}
                      </Button>
                      <Button
                        type="button"
                        size="sm"
                        onClick={handleToggleSolution}
                        className="border border-red-500/60 bg-red-600/80 text-neutral-50 hover:bg-red-500"
                      >
                        {showSolution
                          ? "Hide the solution"
                          : "Show me the solution"}
                      </Button>
                    </div>
                    <div className="flex flex-row gap-2">
                      {isBoolean(isAnswerCorrect) && (
                        // Show feedback button if answer was checked
                        <FeedbackDialog
                          question={questionData}
                          userAnswer={{
                            id: questionData.answer?.id || "",
                            value: getUserAnswer(),
                          }}
                        />
                      )}
                      <Button
                        type="button"
                        size="sm"
                        disabled={isCheckingAnswer || !isAnswerAvailable}
                        onClick={handleCheckAnswer}
                        className="border border-neutral-700 bg-neutral-900 text-neutral-100 hover:bg-neutral-800 disabled:opacity-70"
                      >
                        {isCheckingAnswer ? "Checking…" : "Check my answer"}
                      </Button>
                    </div>
                  </div>
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Flag Question Confirmation Modal */}
      <Dialog open={showFlagModal} onOpenChange={setShowFlagModal}>
        <DialogContent className="bg-neutral-900 border-neutral-800 text-neutral-100">
          <DialogHeader>
            <DialogTitle className="text-xl font-semibold text-red-300">
              Flag Question
            </DialogTitle>
            <DialogDescription className="text-neutral-400">
              This will remove the question and flag it for review. This action
              cannot be undone.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter className="flex gap-2">
            <Button
              type="button"
              variant="outline"
              onClick={handleCancelFlag}
              className="border-neutral-700 bg-neutral-800 text-neutral-100 hover:bg-neutral-700"
            >
              Cancel
            </Button>
            <Button
              type="button"
              onClick={handleConfirmFlag}
              className="border border-red-500/60 bg-red-600/80 text-neutral-50 hover:bg-red-500"
            >
              Confirm Flag
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
