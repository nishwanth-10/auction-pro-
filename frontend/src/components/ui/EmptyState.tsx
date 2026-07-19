import Link from "next/link";

export function EmptyState({ message, actionLabel, actionHref }: { message: string; actionLabel?: string; actionHref?: string }) {
  return (
    <div className="text-center py-16">
      <p className="text-gray-500 mb-4">{message}</p>
      {actionLabel && actionHref && (
        <Link href={actionHref} className="text-primary-600 hover:underline text-sm">{actionLabel}</Link>
      )}
    </div>
  );
}
