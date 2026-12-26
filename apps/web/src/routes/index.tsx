import { createFileRoute } from "@tanstack/react-router";
import { useState, useEffect } from "react";

interface Vocabulary {
  id: number;
  french: string;
  german: string;
  article: string;
  compartment_id: string;
  compartment_type: "door" | "drawer";
  category: string;
}

interface Compartment {
  compartment_id: string;
  compartment_type: "door" | "drawer";
  vocabulary: Vocabulary[];
}

interface CheckResult {
  correct: boolean;
  correct_answer?: string;
  compartment_opens: boolean;
  message: string;
}

interface ProgressWord {
  vocabulary_id: number;
  french: string;
  german: string;
  learned: boolean;
  attempts: number;
  correct_attempts: number;
}

interface UserProgress {
  total_words: number;
  learned_words: number;
  progress_percentage: number;
  words: ProgressWord[];
}

const Home = () => {
  const [compartments, setCompartments] = useState<Compartment[]>([]);
  const [selectedCompartment, setSelectedCompartment] = useState<string | null>(null);
  const [answer, setAnswer] = useState("");
  const [checkResult, setCheckResult] = useState<CheckResult | null>(null);
  const [openCompartments, setOpenCompartments] = useState<Set<string>>(new Set());
  const [progress, setProgress] = useState<UserProgress | null>(null);
  const [loading, setLoading] = useState(true);
  const [showProgress, setShowProgress] = useState(false);

  const userId = "default_user";

  // Load compartments on mount
  useEffect(() => {
    fetchCompartments();
    fetchProgress();
  }, []);

  const fetchCompartments = async () => {
    try {
      const response = await fetch("/api/vocabulary/compartments");
      const data = await response.json();
      setCompartments(data);
    } catch (error) {
      console.error("Failed to fetch compartments:", error);
    } finally {
      setLoading(false);
    }
  };

  const fetchProgress = async () => {
    try {
      const response = await fetch(`/api/progress/${userId}`);
      const data = await response.json();
      setProgress(data);
    } catch (error) {
      console.error("Failed to fetch progress:", error);
    }
  };

  const handleCompartmentClick = (compartmentId: string) => {
    setSelectedCompartment(compartmentId);
    setAnswer("");
    setCheckResult(null);
  };

  const handleSubmitAnswer = async () => {
    if (!selectedCompartment || !answer.trim()) return;

    try {
      const response = await fetch("/api/vocabulary/check", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          compartment_id: selectedCompartment,
          answer: answer.trim(),
          user_id: userId,
        }),
      });
      const result = await response.json();
      setCheckResult(result);

      if (result.compartment_opens) {
        setOpenCompartments((prev) => new Set([...prev, selectedCompartment]));
        // Refresh progress
        fetchProgress();
      }
    } catch (error) {
      console.error("Failed to check answer:", error);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === "Enter") {
      handleSubmitAnswer();
    }
  };

  const seedDatabase = async () => {
    try {
      await fetch("/api/vocabulary/seed", { method: "POST" });
      fetchCompartments();
      fetchProgress();
    } catch (error) {
      console.error("Failed to seed database:", error);
    }
  };

  const doors = compartments.filter((c) => c.compartment_type === "door");
  const drawers = compartments.filter((c) => c.compartment_type === "drawer");

  if (loading) {
    return (
      <main className="flex min-h-screen items-center justify-center">
        <p>Lade Schrank...</p>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-gradient-to-b from-amber-100 to-amber-200 p-8">
      <div className="mx-auto max-w-6xl">
        {/* Header */}
        <div className="mb-8 text-center">
          <h1 className="mb-2 text-4xl font-bold text-amber-900">Français Armoire</h1>
          <p className="text-lg text-amber-700">Lerne französisch durch das Erkunden deines Schranks</p>
          <div className="mt-4 flex justify-center gap-4">
            <button
              onClick={() => setShowProgress(!showProgress)}
              className="rounded-lg bg-amber-600 px-4 py-2 text-white hover:bg-amber-700"
            >
              {showProgress ? "Schrank anzeigen" : "Fortschritt anzeigen"}
            </button>
            {compartments.length === 0 && (
              <button
                onClick={seedDatabase}
                className="rounded-lg bg-green-600 px-4 py-2 text-white hover:bg-green-700"
              >
                Vokabeln laden
              </button>
            )}
          </div>
        </div>

        {/* Progress Panel */}
        {showProgress && progress && (
          <div className="mb-8 rounded-lg bg-white p-6 shadow-lg">
            <h2 className="mb-4 text-2xl font-semibold text-amber-900">Dein Fortschritt</h2>
            <div className="mb-4">
              <div className="mb-2 flex justify-between text-sm">
                <span>Gelernt: {progress.learned_words} / {progress.total_words}</span>
                <span>{progress.progress_percentage}%</span>
              </div>
              <div className="h-4 w-full rounded-full bg-gray-200">
                <div
                  className="h-4 rounded-full bg-green-500 transition-all"
                  style={{ width: `${progress.progress_percentage}%` }}
                />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-2">
              {progress.words.map((word) => (
                <div
                  key={word.vocabulary_id}
                  className={`rounded p-2 ${word.learned ? "bg-green-100" : "bg-gray-100"}`}
                >
                  <span className="font-medium">{word.french}</span>
                  <span className="ml-2 text-sm text-gray-600">({word.german})</span>
                  {word.learned && <span className="ml-2">✓</span>}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Cabinet */}
        {!showProgress && (
          <div className="rounded-lg bg-amber-800 p-8 shadow-2xl">
            {/* Doors Section */}
            <div className="mb-8">
              <h2 className="mb-4 text-xl font-semibold text-amber-100">Türen</h2>
              <div className="grid grid-cols-4 gap-4">
                {doors.map((compartment) => (
                  <CompartmentButton
                    key={compartment.compartment_id}
                    compartment={compartment}
                    isOpen={openCompartments.has(compartment.compartment_id)}
                    isSelected={selectedCompartment === compartment.compartment_id}
                    onClick={() => handleCompartmentClick(compartment.compartment_id)}
                  />
                ))}
              </div>
            </div>

            {/* Drawers Section */}
            <div>
              <h2 className="mb-4 text-xl font-semibold text-amber-100">Schubladen</h2>
              <div className="grid grid-cols-3 gap-4">
                {drawers.map((compartment) => (
                  <CompartmentButton
                    key={compartment.compartment_id}
                    compartment={compartment}
                    isOpen={openCompartments.has(compartment.compartment_id)}
                    isSelected={selectedCompartment === compartment.compartment_id}
                    onClick={() => handleCompartmentClick(compartment.compartment_id)}
                  />
                ))}
              </div>
            </div>
          </div>
        )}

        {/* Answer Dialog */}
        {selectedCompartment && !openCompartments.has(selectedCompartment) && (
          <div className="fixed inset-0 flex items-center justify-center bg-black bg-opacity-50">
            <div className="w-full max-w-md rounded-lg bg-white p-6 shadow-xl">
              <h3 className="mb-4 text-2xl font-semibold text-amber-900">Was suchst du?</h3>
              <p className="mb-4 text-gray-600">
                Gib das französische Wort für den Gegenstand ein:
              </p>
              <input
                type="text"
                value={answer}
                onChange={(e) => setAnswer(e.target.value)}
                onKeyPress={handleKeyPress}
                placeholder="z.B. le canapé"
                className="mb-4 w-full rounded-lg border-2 border-gray-300 p-3 text-lg focus:border-amber-500 focus:outline-none"
                autoFocus
              />
              {checkResult && (
                <div
                  className={`mb-4 rounded-lg p-3 ${
                    checkResult.correct ? "bg-green-100 text-green-800" : "bg-red-100 text-red-800"
                  }`}
                >
                  {checkResult.message}
                </div>
              )}
              <div className="flex gap-2">
                <button
                  onClick={handleSubmitAnswer}
                  className="flex-1 rounded-lg bg-amber-600 px-4 py-2 text-white hover:bg-amber-700"
                >
                  Prüfen
                </button>
                <button
                  onClick={() => setSelectedCompartment(null)}
                  className="flex-1 rounded-lg bg-gray-300 px-4 py-2 text-gray-700 hover:bg-gray-400"
                >
                  Abbrechen
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </main>
  );
};

interface CompartmentButtonProps {
  compartment: Compartment;
  isOpen: boolean;
  isSelected: boolean;
  onClick: () => void;
}

const CompartmentButton = ({ compartment, isOpen, isSelected, onClick }: CompartmentButtonProps) => {
  const isDoor = compartment.compartment_type === "door";
  
  return (
    <button
      onClick={onClick}
      className={`
        relative rounded-lg border-4 transition-all duration-300
        ${isDoor ? "h-32" : "h-20"}
        ${isOpen 
          ? "border-green-500 bg-green-200 shadow-lg" 
          : isSelected
            ? "border-blue-500 bg-blue-100"
            : "border-amber-900 bg-amber-700 hover:bg-amber-600"
        }
      `}
    >
      <div className="flex h-full items-center justify-center">
        {isOpen ? (
          <div className="text-center">
            <div className="text-2xl">✓</div>
            <div className="text-xs text-green-800">
              {compartment.vocabulary[0]?.french}
            </div>
          </div>
        ) : (
          <div className="text-amber-100">
            {isDoor ? "🚪" : "🗄️"}
          </div>
        )}
      </div>
      {isSelected && !isOpen && (
        <div className="absolute -top-2 -right-2 flex h-6 w-6 items-center justify-center rounded-full bg-blue-500 text-xs text-white">
          ?
        </div>
      )}
    </button>
  );
};

export const Route = createFileRoute("/")({
  component: Home,
});
