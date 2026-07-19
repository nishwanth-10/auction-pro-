"use client";

import { useState, useEffect, Suspense } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { api } from "@/lib/api";

function VerifyEmailContent() {
  const searchParams = useSearchParams();
  const token = searchParams.get("token") || "";

  const [status, setStatus] = useState<"verifying" | "success" | "error">("verifying");
  const [message, setMessage] = useState("");

  useEffect(() => {
    if (!token) {
      setStatus("error");
      setMessage("Missing verification token");
      return;
    }

    const verify = async () => {
      try {
        await api.post("/api/v1/auth/verify-email", { token }, { withAuth: false });
        setStatus("success");
        setMessage("Email verified successfully");
      } catch (err: unknown) {
        setStatus("error");
        const msg = err instanceof Error ? err.message : "Verification failed";
        setMessage(msg);
      }
    };

    verify();
  }, [token]);

  return (
    <main className="flex min-h-screen items-center justify-center px-4">
      <div className="w-full max-w-sm text-center">
        <div className="mb-8">
          {status === "verifying" && (
            <>
              <h1 className="text-2xl font-bold text-gray-900">Verifying...</h1>
              <p className="mt-2 text-sm text-gray-600">Please wait while we verify your email.</p>
            </>
          )}
          {status === "success" && (
            <>
              <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-green-100">
                <svg className="h-6 w-6 text-green-600" fill="none" viewBox="0 0 24 24" strokeWidth="2" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" d="M4.5 12.75l6 6 9-13.5" />
                </svg>
              </div>
              <h1 className="text-2xl font-bold text-gray-900">Email verified</h1>
              <p className="mt-2 text-sm text-gray-600">{message}</p>
            </>
          )}
          {status === "error" && (
            <>
              <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-red-100">
                <svg className="h-6 w-6 text-red-600" fill="none" viewBox="0 0 24 24" strokeWidth="2" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
                </svg>
              </div>
              <h1 className="text-2xl font-bold text-gray-900">Verification failed</h1>
              <p className="mt-2 text-sm text-gray-600">{message}</p>
            </>
          )}
        </div>

        {status !== "verifying" && (
          <Link href="/auth/login" className="text-sm text-primary-600 hover:text-primary-700 font-medium">
            Back to sign in
          </Link>
        )}
      </div>
    </main>
  );
}

export default function VerifyEmailPage() {
  return (
    <Suspense fallback={
      <main className="flex min-h-screen items-center justify-center px-4">
        <div className="w-full max-w-sm text-center">
          <p className="text-sm text-gray-600">Loading...</p>
        </div>
      </main>
    }>
      <VerifyEmailContent />
    </Suspense>
  );
}
