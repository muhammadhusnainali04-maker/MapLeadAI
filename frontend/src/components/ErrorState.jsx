import { AlertTriangle } from "lucide-react";
import { btn } from "./ui.js";

export default function ErrorState({ message, onRetry }) {
  return (
    <div className="flex flex-col items-center rounded-xl border border-red-500/30 bg-red-500/5 px-6 py-10 text-center" role="alert">
      <AlertTriangle size={26} className="text-red-400" />
      <p className="mt-3 text-sm">{message}</p>
      {onRetry && (
        <button onClick={onRetry} className={`${btn} mt-4`}>
          Try again
        </button>
      )}
    </div>
  );
}
