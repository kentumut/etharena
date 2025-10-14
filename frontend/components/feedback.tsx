// ? Likely will struggle with field sizes/overflows

import { LatexRenderer } from "@/components/LatexRenderer";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { type Feedback, getFeedback, type Question, type QuestionAnswer } from "@/lib/services/questionsService";
import { Loader2 } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { toast } from "sonner";


export function FeedbackDialog({ question, userAnswer }: { question: Question, userAnswer: QuestionAnswer }) {
    const [feedbackData, setFeedbackData] = useState<Feedback | null>(null);
    const [isOpen, setIsOpen] = useState(false);
    const [isLoading, setIsLoading] = useState(false);

    // Cache key to prevent unnecessary refetches
    const cacheKeyRef = useRef<string>("");
    const currentCacheKey = `${question.id}-${userAnswer.value}`;

    useEffect(() => {
        // Fetch if dialog is open, cache key changed and no feedback data yet, not loading already, and the answer is non-empty
        if (!isOpen || isLoading) return;
        if (userAnswer.value.trim() === "" || (cacheKeyRef.current === currentCacheKey && feedbackData)) return;
        if (userAnswer.value.trim() === "") return;

        const fetchFeedback = async () => {
            setIsLoading(true);
            try {
                const data = await getFeedback({
                    questionId: question.id,
                    userAnswer: userAnswer.value
                });
                setFeedbackData(data);
                cacheKeyRef.current = currentCacheKey;
            } catch (err) {
                console.error("Failed to fetch feedback:", err);
                toast.error("Failed to load feedback. Please try again.");
            } finally {
                setIsLoading(false);
            }
        };

        fetchFeedback();
    }, [isOpen, question.id, userAnswer.value, currentCacheKey, feedbackData]);

    return (
        <Dialog open={isOpen} onOpenChange={setIsOpen} >
            <DialogTrigger asChild>
                <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    className="border border-neutral-700 bg-neutral-900 text-neutral-100 hover:bg-neutral-800"
                >
                    View Feedback
                </Button>
            </DialogTrigger>
            <DialogContent className="bg-neutral-950 border-neutral-800 text-neutral-100 max-w-[80vw] min-w-[80vw] max-h-[80vh] min-h-[80vh] flex flex-col overflow-hidden">
                <DialogHeader className="flex-shrink-0">
                    <DialogTitle className="text-xl font-semibold text-red-300">
                        Feedback
                    </DialogTitle>
                    <DialogDescription className="text-neutral-400">
                        Review your answer and receive AI-powered feedback
                    </DialogDescription>
                </DialogHeader>
                <div className="flex-1 overflow-y-auto min-h-0 p-4">
                    <div className="flex flex-row w-full gap-4 h-full min-h-0" >
                        <div className="w-[60%] flex flex-col gap-4 min-h-0 overflow-y-auto">
                            {/* Question Section */}
                            <div className="rounded-lg border border-neutral-800 bg-neutral-900/50 p-4 flex-shrink-0">
                                <h3 className="text-xs uppercase tracking-[0.2em] text-neutral-400 mb-2">
                                    Question
                                </h3>
                                <div className="text-sm text-neutral-100 overflow-y-auto max-h-64">
                                    <LatexRenderer text={question.question} />
                                </div>
                            </div>

                            {/* Your Answer Section */}
                            <div className="rounded-lg border border-neutral-800 bg-neutral-900/50 p-4 flex-shrink-0">
                                <h3 className="text-xs uppercase tracking-[0.2em] text-neutral-400 mb-2">
                                    Your Answer
                                </h3>
                                <div className="text-sm text-neutral-100 whitespace-pre-wrap mb-4 overflow-y-auto max-h-32">
                                    {userAnswer.value || "No answer provided"}
                                </div>

                                {/* Correct Answer Section (if available) */}
                                {question.answer?.value && (
                                    <>
                                        <h3 className="text-xs uppercase tracking-[0.2em] text-neutral-400 mb-2">
                                            Correct Answer
                                        </h3>
                                        <div className="text-sm text-neutral-100 whitespace-pre-wrap overflow-y-auto max-h-32">
                                            {question.answer.value}
                                        </div>
                                    </>
                                )}
                            </div>
                        </div>

                        {/* Feedback Section */}
                        <div className="w-[40%] rounded-lg border border-neutral-800 bg-neutral-900/50 p-4 flex flex-col min-h-0 overflow-hidden">
                            <h3 className="text-xs uppercase tracking-[0.2em] text-red-300 mb-3 flex-shrink-0">
                                AI Feedback
                            </h3>
                            {isLoading && (
                                <div className="flex items-center justify-center py-8">
                                    <Loader2 className="w-8 h-8 animate-spin text-red-400" />
                                    <span className="ml-3 text-neutral-400">Loading feedback...</span>
                                </div>
                            )}

                            {!isLoading && feedbackData && (
                                <div className="flex flex-col gap-4 overflow-y-auto flex-1 min-h-0 pr-2">
                                    {/* Comparison Result */}
                                    <div >
                                        <h4 className="text-xs font-semibold text-neutral-400 mb-1">
                                            Assessment:
                                        </h4>
                                        <p className="text-sm text-neutral-100">
                                            {feedbackData.comparisonResult}
                                        </p>
                                    </div>

                                    {/* Justification */}
                                    <div>
                                        <h4 className="text-xs font-semibold text-neutral-400 mb-1">
                                            Justification:
                                        </h4>
                                        <p className="text-sm text-neutral-100">
                                            {feedbackData.justification}
                                        </p>
                                    </div>

                                    {/* Consistent Statements */}
                                    {feedbackData.consistentStatements && (
                                        <div>
                                            <h4 className="text-xs font-semibold text-green-400 mb-1">
                                                ✓ Consistent Statements:
                                            </h4>
                                            <p className="text-sm text-neutral-100">
                                                {feedbackData.consistentStatements}
                                            </p>
                                        </div>
                                    )}

                                    {/* Inconsistent Statements */}
                                    {feedbackData.inconsistentStatements && (
                                        <div>
                                            <h4 className="text-xs font-semibold text-red-400 mb-1">
                                                ✗ Inconsistent Statements:
                                            </h4>
                                            <p className="text-sm text-neutral-100">
                                                {feedbackData.inconsistentStatements}
                                            </p>
                                        </div>
                                    )}
                                </div>
                            )}
                        </div>
                    </div>
                </div>
            </DialogContent>
        </Dialog >
    );
}
