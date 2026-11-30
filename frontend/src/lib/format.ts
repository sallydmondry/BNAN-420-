/** Display formatting only. All money math happens on the server. */
export const usd = (x: number | null | undefined, opts: { sign?: boolean } = {}): string => {
  if (x === null || x === undefined || Number.isNaN(x)) return "—";
  const s = Math.abs(x).toLocaleString("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 });
  if (x < 0) return `−${s}`;
  return opts.sign ? `+${s}` : s;
};

export const pct = (x: number | null | undefined, digits = 0): string =>
  x === null || x === undefined ? "—" : `${x.toFixed(digits)}%`;

export const ordinal = (n: number): string => {
  const r = Math.round(n);
  const s = ["th", "st", "nd", "rd"];
  const v = r % 100;
  return r + (s[(v - 20) % 10] || s[v] || s[0]);
};

export const NOT_STATED = "not stated in offer";
