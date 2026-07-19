export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div className="rounded-lg bg-red-50 p-4 text-sm text-red-700 mb-6">
      <p>{message}</p>
      {onRetry && (
        <button onClick={onRetry} className="mt-2 text-red-600 underline hover:text-red-800">Try again</button>
      )}
    </div>
  );
}
