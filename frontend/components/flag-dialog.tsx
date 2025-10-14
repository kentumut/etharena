import { Dialog, DialogTrigger, DialogHeader, DialogTitle, DialogDescription, DialogFooter, DialogContent } from "@/components/ui/dialog"
import { Button } from "@/components/ui/button";
import { Flag } from "lucide-react";
import { useCallback, useState } from "react";
import { toast } from "sonner";
import { apiClient } from "@/lib/fetching";

export function FlagDialog({ questionId, onFlagged }: { questionId: string; onFlagged: () => void }) {
    const [showFlagModal, setShowFlagModal] = useState(false);
    const handleConfirmFlag = useCallback(async () => {
        try {
            // Call API to flag/delete the question
            await apiClient.fetchJson(`/question/flag/${questionId}`, {
                method: "DELETE",
            });

            toast.success("Question flagged and removed successfully");

            // Clear the question and close modal
            onFlagged();
            setShowFlagModal(false);
        } catch (error) {
            console.error("Failed to flag question:", error);
            toast.error("Failed to flag question. Please try again.");
        }
    }, []);

    const handleCancelFlag = useCallback(() => {
        setShowFlagModal(false);
    }, []);

    return (
        <Dialog open={showFlagModal} onOpenChange={setShowFlagModal} >
            <DialogTrigger asChild>
                <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    className="border border-orange-500/60 bg-orange-600/20 text-xs uppercase tracking-[0.3em] text-orange-200 hover:bg-orange-600/40"
                >
                    <Flag className="w-3 h-3 mr-1" />
                    Flag
                </Button>
            </DialogTrigger>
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
        </Dialog >
    )
}