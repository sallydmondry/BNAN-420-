/** Plain-language definitions shown in tooltips wherever a term of art appears. */
export const GLOSSARY = {
  "money left over":
    "Take-home pay minus rent, everyday living costs, student loans and other fixed costs, per month. The headline number TrueOffer ranks on.",
  "take-home pay":
    "What lands in your bank account each month after federal, Social Security, Medicare, state and local taxes, and pre-tax 401(k) and health premiums.",
  FICA: "Social Security (6.2%) and Medicare (1.45%) payroll taxes.",
  "effective rate": "Total tax divided by gross salary.",
  "total compensation":
    "Base salary plus signing bonus, expected bonus, employer 401(k) money, employer HSA, relocation and vested equity.",
  RPP: "BEA Regional Price Parities: how expensive a metro is compared with the U.S. average (U.S. = 100).",
  ZORI: "Zillow Observed Rent Index: the typical asking rent in a metro this month.",
  ACS: "Census American Community Survey 2024: rents by bedroom count, commute times and age mix.",
  OEWS: "BLS Occupational Employment and Wage Statistics (May 2025): local pay percentiles for an occupation, across all experience levels.",
  SOC: "Standard Occupational Classification: the BLS code for the occupation that best matches the job title.",
  percentile: "Share of local workers in this occupation who earn less. The 25th percentile means 1 in 4 earn less.",
  "weighted score":
    "Each component is scored 0–100, then averaged using your weights. Offers within 2 points are a tie.",
  simulated:
    "Fictional data made for this demo (sample companies and their reviews). Clearly labeled everywhere it appears.",
  handoff:
    "The exact fields one agent's output passes to the next agent. Each agent sees only the fields its contract lists.",
} as const;

export type GlossaryTerm = keyof typeof GLOSSARY;
