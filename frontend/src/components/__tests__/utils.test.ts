import { describe, it, expect } from "vitest";
import { formatCents, formatDateTime } from "@/lib/utils";

describe("formatCents", () => {
  it("formats 0 cents as $0.00", () => {
    expect(formatCents(0)).toBe("$0.00");
  });

  it("formats 1500 cents as $15.00", () => {
    expect(formatCents(1500)).toBe("$15.00");
  });

  it("formats 99 cents as $0.99", () => {
    expect(formatCents(99)).toBe("$0.99");
  });

  it("handles large values", () => {
    expect(formatCents(100000)).toBe("$1,000.00");
  });
});

describe("formatDateTime", () => {
  it("formats ISO date string", () => {
    const result = formatDateTime("2026-07-18T12:00:00Z");
    expect(result).toContain("2026");
  });

  it("returns empty string for null", () => {
    expect(formatDateTime(null as unknown as string)).toBe("");
  });
});
