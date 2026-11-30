# Demo video script (about 2:55)

The assignment asks for a 2–3 minute screen recording that shows **the input, the agent pipeline processing, and the
output**, and explains **why each agent exists**.

**Before recording:** start TrueOffer (double-click `Start TrueOffer.command`), open it in a full-screen browser
window, and turn on Do Not Disturb. On a Mac, press **Shift-Command-5 → Record Entire Screen** and check
**Options → Microphone**. Practice once; aim for 2:45–2:55. Shortcut: `http://localhost:8000/?sample=finance-nyc-clt`
starts the demo sample directly.

---

### 0:00–0:15 · The problem (home page)
> "New grads compare job offers by salary. But a bigger salary in an expensive city can leave you with *less*
> money. TrueOffer is a multi-agent product that shows how much money each offer really leaves you every month."

*Scroll slowly past the hero and the sample cards.*

### 0:15–0:35 · The input
> "I can upload offer letters as PDFs, phone photos or Word files, or paste the email. I'll use a sample: $95,000
> in New York versus $87,000 in Charlotte. The Charlotte letter is a phone photo."

*Point at **About you** (student loans, live alone vs. roommates, priority sliders), then click **Compare** on
"Finance: New York vs. Charlotte."*

### 0:35–1:10 · The agent pipeline (stays on screen until you click "See your results")
> "Seven agents run in four stages. Each has one job and only the data its contract allows.
> **Stage 1:** one **Offer Parser** per offer reads the letter, with offline OCR for the photo, and extracts every
> term with a quote. If something isn't there, it says 'not stated' instead of guessing.
> **Stage 2:** four agents run in parallel because none needs the others. The **Paycheck Agent** owns the tax
> tables. The **Cost of Living Agent** owns rent and price data. The **Market Agent** owns BLS wages. The
> **Lifestyle Agent** owns weather, commute and distance, and never sees a dollar.
> **Stage 3:** the **Decision Strategist** has no data of its own; it only combines their outputs with my weights.
> **Stage 4:** the **Negotiation Coach** takes that decision and writes the email."

*Click **See your results**.*

### 1:10–1:55 · The output
> "Even though New York pays $8,000 more, **Charlotte leaves me about $1,650 every month, and New York leaves me $182
> short** after city tax and Manhattan rent."

*Scroll to the **Scorecard**.*
> "The scorecard puts the offers side by side: money left over first, then total compensation, market position,
> lifestyle fit and culture, weighted by my priorities."

*In **Breakdown**, open **Money** for New York for two seconds.*
> "Each tab is one agent's work. Every number shows its formula and public source."

*In **What if…**, switch to **With roommates** or drag **Rents everywhere**.*
> "What-ifs recalculate instantly with no AI involved, and it tells me which assumptions would flip the decision."

### 1:55–2:15 · Acting on it
*Scroll to **Negotiate**.*
> "The Negotiation Coach drafts an email backed by the Market Agent's BLS data, which I can copy or download as
> Word or PDF, plus questions for each recruiter about what the letter left out. I send it myself."

### 2:15–2:30 · Why these are separate agents (Under the hood)
*Click **Show details** in **Under the hood**, then **Show contract and log** on the Paycheck Agent. Scroll to the
**Distinctness matrix**.*
> "Under the hood, each agent shows its contract: what it reads, what it owns, its data, and what it must not do.
> The Paycheck Agent never even sees the company name. This matrix shows every data source and every output has
> exactly one owner, and automated architecture tests fail the build if that ever changes."

### 2:30–2:50 · Why it's trustworthy
> "All money math is deterministic code over public data. Take-home pay matches an independent worksheet to the
> cent, and the parser got 195 of 195 fields right on our test letters. Offers are processed in memory and never
> stored. That's TrueOffer: the bigger salary isn't always the better offer."

---

**Backup:** if anything goes wrong live, show the screenshots in `docs/ui_audit/after_*.png`, or run
`.venv/bin/python -m backend.tests.run_pipeline_eval` in Terminal to show all six comparisons.
