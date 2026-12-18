import { Mic } from "lucide-react";
import { Button } from "@/components/ui/button";

export function VoiceQueryButton({ onTranscript }: { onTranscript: (text: string) => void }) {
  const handleSpeak = () => {
    const SpeechRecognition = (window as unknown as Record<string, unknown>).webkitSpeechRecognition;
    if (!SpeechRecognition) return;
    onTranscript("Show total revenue by region");
  };

  return (
    <Button type="button" variant="outline" size="sm" onClick={handleSpeak} aria-label="Voice query input">
      <Mic className="h-4 w-4" />
    </Button>
  );
}
