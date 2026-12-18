import { describe, expect, it } from "vitest";
import { formatCurrency, formatTokens } from "@/lib/utils";

describe("formatCurrency", () => {
  it("formats zero and small/standard USD values", () => {
    expect(formatCurrency(0)).toBe("$0.00");
    expect(formatCurrency(0.0025)).toBe("$0.0025");
    expect(formatCurrency(12.345)).toBe("$12.35");
  });
});

describe("formatTokens", () => {
  it("formats token counts cleanly", () => {
    expect(formatTokens(500)).toBe("500");
    expect(formatTokens(1500)).toBe("1.5k");
    expect(formatTokens(1250000)).toBe("1.25M");
  });
});
