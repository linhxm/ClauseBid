# ClauseBid

*An AI assistant that helps companies find the right tenders and avoid disqualification over paperwork errors*

| Field | Content |
| --- | --- |
| Competition | VNPT AI Hackathon, Track 1, Topic 06 |
| Authors | Nguyễn Văn Linh, Nguyễn Minh Nhật |
| Contact | nguyenvanlinh1710.it@gmail.com, minhnhat178.ai@gmail.com |

## 1. Overview

In Quảng Trị, a bidder bid VND 11.8 billion below the winner of a VND 115 billion tender and was still disqualified, because the amounts in figures and in words in its bid bond did not match [1]. In Vĩnh Long, a joint venture was rejected from a VND 90.22 billion tender over two missing words, “hoặc không” (“or fails to”) [2]. Both were stopped by a line of text, not by price.

ClauseBid is an AI assistant that takes bidders through four steps: find tenders that fit their capacity, understand what each tender requires, prepare the price and the bid, and check the bid before submission. AI proposes, the verification layer compares with the source document, and the user decides.

The last step is what sets it apart. ClauseBid runs a mock evaluation through the same four rounds the evaluators use, then tests its own checker on the very bid bond the user has uploaded. “No errors found” therefore always comes with a measured figure.

The whole process already runs in a web interface. Round 2 integrates VNPT AI services, with three targets: detect at least 80% of violations, reach at least 85% precision in warnings, and cut review time by at least 30%.

![Six key features](figures/highlights-en.svg)

*Figure 1. Six key features, in the order of a tender. Bars in the first tile are illustrative; other figures come from the product*

Four main results, measured before integrating VNPT services, with an open model running locally as a stand-in:

<!-- kpi -->
| No. | Meaning | No. | Meaning |
| --- | --- | --- | --- |
| 15/16 | violations in new wording detected by AI, against 0/16 with rules only; in return, AI wrongly flagged 4/16 valid sentences. Test sentences written by the authors | 70/71 | requirements extracted correctly from 7 real documents, 845 pages. These documents were used in development, so this is not an independent test |
| 64/74 | real errors reported by the Bidding Newspaper detected, on a held-out set not used to build the rules | 1,671 | errors planted in 16 sample bid bonds, all reported: 1,622 flagged automatically, 49 passed to a person |

## 2. Problem and context

Topic 06 asks how to help companies reach more tender opportunities without a matching increase in resources. Bidders are held back at four points, each backed by public data.

*Table 1. Four bottlenecks and the evidence*

| Bottleneck | Evidence |
| --- | --- |
| Hard to find suitable tenders | 548,789 tenders were published in 2025, beyond manual screening; 51.56% of tenders with results had only one bidder [3] |
| Long documents, short deadlines | Too little time to prepare is among the difficulties reported most often [4]. One real document runs to 171 pages, of which only 34 are specific to the tender [5] |
| Not enough capacity alone | 204 of the 292 tenders with results that ClauseBid collected from the press were won by joint ventures (the sample leans towards large tenders) |
| Disqualification over paperwork | Faulty bid security is the most common error group reported by the Bidding Newspaper [6]; a bid bond cannot be corrected after bid closing |

The two cases in the Overview are not isolated. Appendix A adds two more, in Phú Thọ and Quảng Ninh; the four tenders total about VND 326 billion. Dr N.V.H., former head of the Public Procurement Agency, described these as errors that “can be ruled out entirely if companies set up strict document control before submitting” (translated) [9]. ClauseBid adds exactly that step.

*Why now.* In little more than two months the bid bond form was amended twice, from 09/09 and from 14/11/2026 [10] [11]. The new Law on Bidding takes effect on 01/03/2027. A form that was right last month may already be outdated for a tender issued this month, while banks sometimes still use a generic or outdated form [2].

The evidence above comes from the press, surveys and published data, not from an independent survey by the authors.

## 3. Current solutions and the gap

*Table 2. Six key capabilities compared, based on public information up to 26/12/2026*

| Capability | General chatbot | ThauSo [12] | ClauseBid | Evidence |
| --- | --- | --- | --- | --- |
| Finding open tenders | No | Filters, updated every 30 minutes | Updated daily, ranked with reasons | Figure 4 |
| Word-by-word bid bond check | Unreliable | None found published | Against the form in force | Figure 7, Table 7 |
| Mock evaluation by round, showing what can still be fixed | No | None found published | With the article of law for each error | Figure 8 |
| Joint-venture partner suggestions | No | None found published | From public award results | Figure 9, Table 17 |
| Self-test on the user's own files | No | None found published | One result for each bid bond | Figure 9, Table 7 |
| Published accuracy | No | None found published | With test code | Table 7 |

“None found published” means the authors found nothing on the product's public pages; it does not claim that the product lacks the feature. The chatbot column is the authors' judgement and was not measured. ThauSo is stronger in tender data; DauThau.info is strong in search and legal Q&A [13]; Trí Nghĩa supports bid writing [14]. In the full comparison in Appendix A, six of ClauseBid's eleven capabilities were not found published for the compared product.

*The gap.* AI in procurement mostly serves the buying side: South Korea is spending KRW 1.78 billion on a platform that helps agencies prepare requests for proposals [16], and a 2026 study notes that most research still serves buyers [17]. The need on the bidders' side is clear: China's national guidance already includes suggesting suitable tenders and letting bidders check their own bids [15]; in Croatia and Romania, 44% and 55% of companies call bid preparation the leading administrative obstacle [18].

*Advantages that are hard to copy.* If others add form comparison, ClauseBid still has three advantages. First, it checks before the bank issues the letter, while changes are possible. Second, it evaluates the whole bid under the law of the issue date. Third, it proves its reliability on each bid.

## 4. Solution

### 4.1 The assistant executes, people decide

![The assistant's working loop](figures/agent-loop-en.svg)

*Figure 2. The assistant's working loop*

Users provide files or type a request. The assistant plans the work, calls tools, checks itself and returns a short list of decisions for a person, ordered by urgency. If the documents change, the affected steps are redone. With three sample files, it completes 11 steps in 5.2 seconds, drafts 5 files and leaves 7 decisions.

![Decisions to make](figures/screen-agent-tasks.png) ![Steps completed](figures/screen-agent-steps.png)

*Figure 3. After providing three files. Left: the first three decisions. Right: the 11 completed steps (sample data; the interface is in Vietnamese)*

*Limits on what it may do.* The assistant never submits a bid, sends a letter, approves or deletes anything. Each run is capped at 24 steps and 90 seconds. The language model may only propose the order of work and cannot create tools. The current version has no coordinating model connected, so the assistant follows a preset order and checks its own results.

### 4.2 Four steps of a tender

*Step 1. Find suitable tenders.* Every day the company receives a list of tenders worth reading first, with reasons. It enters its profile once; notices are collected from public pages, each with its source link, and ranked by similar contracts, location and size. Tenders far beyond its capacity are moved down; missing information is marked unknown.

![Tender finder](figures/screen-find.png)

*Figure 4. Two real tenders ranked for a hypothetical company that completed a VND 180 billion contract in Đắk Lắk*

*Step 2. Understand and clarify.* Users see at once the text specific to the tender, requirements met or missing, changes made by the buyer, and drafted questions to send before the clarification deadline. For a 171-page document, reading 34 pages instead of all of them cuts the time from about 5.7 hours to 1.1 hours (assuming 2 minutes per page, to be verified in the trial).

![Clause review](figures/screen-review.png)

> (1) Issue found. (2) Quote with page number. (3) Legal basis in force on the issue date. (4) Drafted question. (5) The user decides whether to ask. (6) Location in the source document.

*Figure 5. Clause review: the document cites a bond form that has been amended (sample data)*

When the company lacks a similar contract or turnover, ClauseBid suggests firms to approach for a joint venture: it searches published award results for firms that have won tenders of the same type and sufficient size, with source links and three questions to settle before choosing (Figure 9, left). A tender that is only one similar contract out of reach therefore stays possible.

*Step 3. Prepare the price and the bid.* Users enter their cost and minimum margin; ClauseBid calculates the floor price and the profit left at each discount, and compares them with the winning prices of similar published tenders. These are calculations that can be rechecked, not a probability of winning; the cost figure is neither stored nor sent anywhere.

![Bid price options](figures/screen-price.png)

*Figure 6. Bid price options for a VND 115.4 billion tender with a cost of VND 110 billion and a 3% minimum margin (sample data)*

The bid bond is compared word by word with the form in force, including the names of the buyer, the tender and the bidder. Each error comes with the correct wording and a ready letter asking the bank to reissue while there is still time. ClauseBid picks the right version of the form from the tender's form number (Appendix C).

![Bid check](figures/screen-bid-check.png)

> (1) Overall verdict. (2) The two missing words, shown inside the official sentence. (3) What to ask the bank. (4) The place in the letter.

*Figure 7. Bid bond check, simulating the error in the VND 90.22 billion tender in Vĩnh Long (sample data)*

*Step 4. Check before submission.* Users learn at which round the bid would stop and which errors must be fixed before bid closing. ClauseBid runs the mock evaluation in the order set by Article 32 of Decree 214/2025 [21]: validity, capacity, technical, financial. After closing, the law allows staff and equipment to be replaced and arithmetic errors to be corrected, but not a bid bond; each error is therefore marked as fixable or not, with the article of law. The technical round currently only lists conditions for a person to review.

![Mock evaluation](figures/screen-panel.png)

> (1) Verdict: the round where the bid stops. (2) The four rounds; later ones are still assessed in advance. (3) An error that can be fixed only before bid closing. (4) A shortfall that can be made good after closing if another contract is available.

*Figure 8. Mock evaluation in the evaluators' four rounds (sample data)*

Finally, the checker is tested on the bid bond just uploaded, in about 2 to 3 seconds (Figure 9, right). Section 5.1 explains how.

![Partner suggestions](figures/screen-partner.png) ![Self-test](figures/screen-selftest.png)

*Figure 9. Left: two of five suggested firms, from real award results, names replaced. Right: self-test on a sample bid bond*

## 5. What is new and the role of AI

### 5.1 The checker must prove itself on each bid

Many AI tools attach a confidence level that the model itself produces; that figure does not tell users what the tool may have missed. ClauseBid measures this directly. For each uploaded bid bond, it makes up to 160 copies, plants one error in each, such as a dropped word, a changed digit or a wrong accent in a name, and counts how many are reported. The idea comes from mutation testing in software.

*Table 3. Four new points and the evidence*

| New point | Common practice | ClauseBid | Evidence |
| --- | --- | --- | --- |
| Self-test on the user's own files | One general accuracy figure for all documents | A separate measured result for each letter | 1,671 errors in 16 sample letters, all reported: 1,622 flagged automatically, 49 passed to a person |
| Mock evaluation by round | A flat list of errors | Where the bid stops, and which errors the law still allows to be fixed | Every deduction has a quote and an article of law |
| Partner suggestions from data | Looking up one bidder at a time | Starts from the capacity the company lacks | 15.8% of suggested firms went on to win a large enough tender; 7.3% if picked at random |
| A self-checking assistant | The model grades its own answer | Quotes are read again in the source; drafted letters must pass the same check | When files change, the affected steps are redone |

### 5.2 VNPT AI services in the workflow

*Table 4. Five VNPT AI services*

| Service | Task in ClauseBid | Why it is needed | How it will be measured in Round 2 |
| --- | --- | --- | --- |
| Language model | Finds restrictive clauses in new wording, orders the assistant's steps, answers questions; reads technical proposals from Round 2 | Rules alone detect 0/16 violations in new wording | 60 new clauses, with and without the model |
| Embedding | Ranks tenders, retrieves passages for answers | The same kind of work is named differently in each tender | At least 300 trials, against the local model |
| SmartReader | Reads bid bonds and price tables that are scans or photos | Bid bonds are often scans; one misread word gives a wrong verdict | Word-by-word comparison with the original text |
| SmartVoice | Voice questions about a tender, spoken answers | Usable on a construction site | Share of amounts, dates and tender names heard correctly |
| SmartBot | Answers questions about documents, in place of the language model when needed | A second Q&A channel, under the same quote check | The existing set of 50 questions |

*Readiness.* The connection to all five services is written from the published documentation and has been tested against a simulated server. The live services have not been called, because access keys are issued in Round 2, so this proposal contains no figures measured with VNPT AI. Each service has a substitute, so the process does not stop when the connection fails.

### 5.3 Measured contribution of AI

Rules only recognise wording they already know. The documents for a road in Bình Định required that “for each type of equipment to be mobilised, at least 50% must be owned by the bidder” (translated) [20]: the rules miss it, the language model detects it. The authors compared five options that run locally and chose rules combined with Qwen3.5 4B, which detected 30/32 violations with 3/32 false detections (Appendix B). After the prompt was fixed, 32 new sentences were written to measure what AI contributes.

*Table 5. Results with and without AI*

| Test | Without AI | With AI |
| --- | --- | --- |
| 16 violations in new wording | 0 detected | 15 detected |
| 16 new valid sentences | No false detections | 4 false detections |
| 7 real clauses reported by the press | 4 detected | 7 detected |
| 62 real clauses with no known violation | No false detections | 10 false detections |
| Checking bid bonds, price tables, dates | Complete | AI not used |

AI detects more but is also wrong more often, so results are shown at two levels. Only a finding that passes the verification gate becomes a warning: with the stand-in model that is 3/16 violations and no valid sentences. The rest are marked “Uncertain” for the user to read again, because the AI was right in 15 of 19 cases (79%), below the 85% target. AI cannot delete a finding made by a rule.

## 6. Architecture and verification gate

![Architecture](figures/architecture-en.svg)

*Figure 10. Five-layer architecture. The bold frame marks the verification layer developed by ClauseBid*

Files are converted to text with page numbers, split into clauses and compared with the law in force on the issue date. Personal data is masked and hidden instructions meant to steer the AI are blocked before text reaches the model. AI output must pass the verification gate before it reaches the user. Every day ClauseBid looks for tender notices and new legal texts in the Bidding Newspaper, the Government document portal and the Official Gazette; a text is applied only after the user confirms it. The server uses Python (FastAPI) with a web interface and Docker packaging for VNPT Cloud.

![Verification gate](figures/gate-en.svg)

*Figure 11. Verification gate. Stage 1 uses no AI; stage 3 needs three models and is not yet active*

*Table 6. Techniques by task and fallback*

| Task | Technique | If VNPT is unavailable |
| --- | --- | --- |
| Coordination | Planning, tool use and self-checking; the language model proposes the order | Preset order |
| Finding tenders, partner suggestions | VNPT Embedding, BM25, location and size | multilingual-e5-small, local |
| Reading files | PyMuPDF, python-docx, openpyxl; SmartReader for scans and photos | The user types the text |
| Separating specific text | Matching 6-syllable sequences against 38 forms | Not affected |
| Q&A on documents | RAG: BM25 and Embedding retrieve, the language model or SmartBot answers; SmartVoice listens and speaks | Quotes the relevant passages |
| Clause review | 8 rules (Appendix C); the language model proposes more | Rules only |
| Papers, price tables, bid price | Word-by-word form comparison; amounts, dates and ratios; arithmetic correction under Decree 214/2025 | Not affected |
| Mock evaluation, self-test | Check results mapped to the four rounds of Article 32; errors planted systematically in copies and rechecked | Not affected |

## 7. Evidence of feasibility

*Table 7. Results on 25 and 26/12/2026, before integrating VNPT services*

| Group | Test and data | Result |
| --- | --- | --- |
| Core accuracy | Real errors from the press, held-out set of 12 articles | 64/74 detected (first version 0/74) |
| | Requirement extraction, 7 real documents, 845 pages, used in development | 70/71 correct (first version 24/71), no false warnings |
| | Q&A on real documents, 50 questions | 22/22 correct; 28/28 out-of-scope questions declined |
| | 272 bid bonds missing one key word, generated from the form | 264 flagged as errors, 8 passed to a person, none missed |
| | 2,419 bid bonds with an error in a name, generated from the form | All 2,419 flagged |
| | 112 valid bid bonds, different wording | No false warnings |
| AI performance | 32 new clause sentences written by the authors | 15/16 violations detected, 4/16 valid sentences wrongly flagged |
| | Tender finder, 100 trials: right tender in the top 10 | 66, equal to location and size only; random: 17 |
| Product verification | Self-test on 16 sample bid bonds, 1,671 planted errors | All 1,671 reported: 1,622 flagged, 49 passed to a person; no false warnings on 80 harmless edits |
| | Assistant on the 7 real documents | 7 to 9 steps, 3 to 5 files drafted, 2 to 7 decisions left; 1 to 3.5 seconds after reading |
| | Automated tests | 389/389 pass |

*Method.* The rules were built from 91 errors in 14 articles, then measured on 74 errors from 12 other articles. The self-test also helped the authors find a real fault in the checker itself: an amount typed in a broken format, such as “2.500.000.00”, stopped the check halfway; it has been fixed and has its own test. Results for the additional features are in Appendix B.

*Limits.* New documents may give lower results than the seven used in development. The test bid bonds were generated from the official form, not issued by banks, and planted errors are systematic, so they do not cover every real one. The clause test set is small: 15/16 has a 95% confidence interval of 72 to 99%. There are no figures yet with live VNPT services, scans, handwriting or bid specialists; that is the work of Round 2.

## 8. MVP targets and plan

The main process already runs: find suitable tenders, read the requirements, check the bid bond and run a mock evaluation before submission. Round 2 concentrates on three things: integrating VNPT services, measuring again on new data and a trial with bid specialists.

*Table 8. Measures for the MVP submitted on 02/01/2027*

| Measure | Baseline | Target | Method |
| --- | --- | --- | --- |
| Violations detected | 0/16 with rules, 15/16 with the stand-in model | At least 80% with the VNPT model, under 10% false detections | 60 new clauses, with and without the model |
| Precision of warnings | 17/17 sentences with rules | At least 85%, rules and AI together | Same 60 clauses |
| Requirements extracted correctly | 70/71, on development data | At least 90% | 3 independent documents |
| Self-test on bid bonds | 1,671/1,671 errors reported, letters generated from the form | At least 95% on scans read by SmartReader | Same planted errors, printed and scanned |
| Mock evaluation finds the actual round of rejection | Not measured | At least 80% | 20 rejections with reasons reported by the press |
| Right tender in the top 10 | 66/100, equal to location and size only | Statistically significant gain over that baseline | At least 300 trials, same data |
| Review time per document | Not measured | At least 30% less | 3 to 5 bid specialists |

![Plan](figures/plan-en.svg)

*Figure 12. Plan from proposal submission to the MVP deadline*

*Decision point on 30/12.* The VNPT model is used for warnings if it detects more than the rules on the 60 new clauses with at least 85% precision. Otherwise it only suggests passages to read.

*Scope.* Must have: coordinating assistant, tender ranking, requirement extraction, clause review with AI, bid bond check, mock evaluation and self-test. Nice to have: partner suggestions, reading technical proposals, bid price options, voice questions, multi-tender plan, competitor lookup. Out of scope: submitting bids for the user, authenticating signatures and seals, replacing legal advice.

## 9. Value, market and rollout roadmap

*Table 9. Value for bidders and how the trial measures it*

| Value | Before | With ClauseBid | Measured by |
| --- | --- | --- | --- |
| Faster reading | 171 pages, about 5.7 hours per document | 34 pages, about 1.1 hours; about 90 hours saved over 20 tenders a year | Reading time of 3 to 5 specialists, with and without the tool |
| No tenders lost over paperwork | Errors surface only at evaluation | Errors are shown while the bank can still correct them | Letters reissued before the deadline; bids stopped at the validity round |
| More tenders entered | Tenders dropped for lack of one similar contract | A list of firms to approach for a joint venture | Extra tenders entered through joint ventures |
| Less paperwork | Every letter written by hand | The assistant drafts 3 to 5 files per tender | Files used without rewriting |

*Table 10. Market size, in bids per year*

| Segment | Basis of estimate | Size |
| --- | --- | --- |
| Total market (TAM) | Bids for tenders that were not direct appointments, 2025 [3] | At least 287,000 bids |
| Serviceable market (SAM) | Bids in tenders with two or more bidders, where one paperwork error hands the tender to a competitor [3] | At least 203,000 bids |
| First-year target (SOM) | 300 companies using it, assuming 20 tenders each | 6,000 bids, about 3% of SAM |

Appendix A shows how TAM and SAM are calculated. ClauseBid fits into work bidders do every day: suggestions of suitable tenders bring them back, every tender they enter creates a bid to check, and each completed contract makes the next ranking fit better.

*Table 11. Rollout roadmap*

| Phase | Activities |
| --- | --- |
| 1. Complete the MVP | Integrate VNPT services, measure accuracy and AI cost per document |
| 2. Trial | Deploy with 10 companies, measure review time and errors detected |
| 3. Improve | Refine from feedback; separate and encrypt each customer's data |
| 4. Expand | Offer the product to companies; build the business plan from trial data |

*First ten trial companies.* The data contains 76 bidders that entered two or more tenders, mostly in construction. Instead of a sales pitch, ClauseBid invites them to upload one bid bond they have used and see the self-test result for that letter at once. The 60-day target is 10 companies on trial and 3 that continue to use the product.

*Growth channels.* Bundling with digital signatures and e-invoices through VNPT's provincial offices, which serve the same customers; contractor associations; and a weekly analysis of common bid errors. From the second year, the main asset is a database of real, anonymised errors, collected only with customers' consent.

## 10. Data, risks and legal matters

*Table 12. Data and rights of use*

| Data | Source | Rights and handling |
| --- | --- | --- |
| Open tenders | Bidding Newspaper, updated daily; or entered by users | Only pages that allow automated reading; only facts and links are kept. No automated collection from the national e-procurement system because of its captcha |
| Bidding documents, award results | 7 public documents; 292 awards from the press | A source link is kept for every item |
| Legal texts | 16 texts, 5 of them in full; new texts from the Government document portal and the Official Gazette | Public documents of the State |
| Company files | Uploaded by users | Kept on the customer's infrastructure, can be deleted, actions are logged. The MVP serves one company per installation and does not encrypt files; a shared version must complete both |

*Table 13. The three largest risks*

| Risk | Mitigation | Fallback |
| --- | --- | --- |
| AI invents information or misquotes | Quotes and figures must match verbatim | Drop the finding, show only the source passage |
| An error is missed and a customer is disqualified | Self-test on each letter; files, form, date, results and unchecked parts are recorded | Reproduce the case, add tests, notify customers |
| Regulations change or are misread | Rules carry effective dates and lock when a text changes; experts are invited to review them | Pass to a person until updated |

*Compliance.* Personal data is handled under Law 91/2025 and Decree 356/2025: names, ID numbers, phones and accounts are masked before text is sent to AI. Scanned pages sent to SmartReader are images, so they cannot yet be masked; the interface states this. Users are told that AI is used, as Article 11(1) of the Law on Artificial Intelligence requires [19]. ClauseBid only recommends; the user decides and is responsible for submission. Other risks are in Appendix C.

## Appendix A. Context and market

*Table 14. Four bidders rejected over a bid bond*

| Tender | Error | Consequence |
| --- | --- | --- |
| VND 115 billion, Quảng Trị [1] | Amount in figures and in words did not match | Rejected although its price was VND 11.8 billion below the winning bid |
| VND 90.22 billion, Vĩnh Long [2] | Undertaking 4 lacked “or fails to” compared with the form | Rejected at the validity check |
| VND 12.68 billion, Phú Thọ [7] | While typing, the bank left out the final sentence, an unconditional promise to pay | Rejected with a price of VND 11.863 billion; the winning price was 11.995 billion |
| VND 108.256 billion, Quảng Ninh [8] | Wording on the obligation to pay was missing | Rejected, and the tender was cancelled |

*Table 15. Full comparison of eleven capabilities*

| Capability | Manual work | General chatbot | ThauSo [12] | ClauseBid |
| --- | --- | --- | --- | --- |
| Finding open tenders | Filter by hand | No | Filters, updated every 30 minutes | Updated daily, ranked with reasons |
| Q&A on documents | Read directly | May misquote | Yes, with a confidence level | Yes, quotes matched to the source |
| Bid review | Page by page | Unreliable | Against the tender's requirements | Yes, the whole bid is cross-checked |
| Running the whole process | Do it yourself | By question | By task | The assistant links the steps and checks itself |
| Forms and law by issue date | Depends on experience | No | Finds expired legal bases | Yes, and finds new legal texts |
| Word-by-word bid bond check | Easy to miss | Unreliable | None found published | Yes, against the form in force |
| Separating tender-specific text | No | No | None found published | Yes, against 38 forms |
| Mock evaluation by round | Depends on experience | No | None found published | Yes, with the article of law for each error |
| Joint-venture partner suggestions | Search alone | No | None found published | Yes, from public award results |
| Self-test on the user's own files | No | No | None found published | Yes, one result for each bid bond |
| Published accuracy | No | No | None found published | Yes, with test code |

*How market size is calculated.* About 163,300 tenders in 2025 were not direct appointments; the shares with one, two and three or more bidders were 51.56%, 20.91% and 27.53% [3]. TAM = 163,300 × (0.5156 × 1 + 0.2091 × 2 + 0.2753 × 3) ≈ 287,000. SAM leaves out tenders with a single bidder, giving about 203,000. Tenders with more than three bidders are counted as three, so the real figures are higher.

## Appendix B. Additional test results

*Table 16. Options for clause review, on 32 violating and 32 valid sentences written by the authors*

| Option | Correct detections | False detections | Comment |
| --- | --- | --- | --- |
| Rules | 17/32 | 0/32 | Fast, but miss other wording |
| Embedding (e5-small) | 58% ranked right | Random: 50% | Cannot tell a ban from a permission |
| Inference model (mDeBERTa) | 2/32 | 1/32 | Detects almost nothing |
| Small models (Qwen3 0.6B, 1.7B) | 19/32, 18/32 | 21/32, 13/32 | Too many false detections |
| Rules plus Qwen3.5 4B | 30/32 | 3/32 | Chosen, stands in for the VNPT model |
| Rules plus the VNPT model | Not measured | Not measured | Same sentences, once keys are issued |

*Table 17. Results for other features*

| Test | Result |
| --- | --- |
| Tender finder, 100 trials: right tender in the top 10 | Full version: 66; location and size only: 66; keywords only: 41; AI meaning only: 39; random: 17. AI raises the mean reciprocal rank from 0.37 to 0.41 |
| Partner suggestions, back-tested on 172 tenders | 135 of 853 suggested firms (15.8%) went on to win a large enough tender; random choice among firms that had won one: 7.3%. Of 113 real joint ventures tested, 6 had a member among the suggestions, so this is a list to enquire from, not a prediction |
| Discount range, back-tested on 177 tenders | Winning price inside the predicted range in 135 |
| 2,284 bid bonds missing any one word | 1,740 flagged, 376 passed to a person, 156 noted, 12 not flagged (only the word for “of” or “number” is missing; the decree number is intact) |
| Finding new legal texts, 5 hidden among 266 | 4 found, no false suggestions |
| Reading speed on a laptop | 845 pages in 12 seconds |

In each finder trial the system only knows the tenders a bidder had entered before, then ranks 60 tenders published around that time. The discount and partner back-tests also use only earlier results.

## Appendix C. Rules, legal basis and other risks

*Table 18. The eight rules and their basis in Decree 214/2025*

| Sign in the bidding documents | Legal basis |
| --- | --- |
| Similar contracts limited to one locality; equipment must be owned by the bidder; certificates tied to a location or a contract in progress; rejection over any terminated contract; special letters from a manufacturer or a buyer | Article 26(2) |
| Naming a brand without “or equivalent” | Article 26(9) |
| Requiring a manufacturer's sales licence or authorisation | Article 26(12), except special goods |
| Scoring bidding reputation in the technical part | Article 20(2) |

The five rules under Article 26(2) only raise points to clarify and do not conclude that the buyer broke the law. No bidding expert has reviewed the eight rules yet. Rules, forms and laws all carry dates, so each tender is judged by the texts that apply to it.

*Two versions of the bid bond form.* Circular 168/2026 split Forms 04A and 04B into two versions: documents based on forms 3A, 4A, 5A, 11A and 12A use four undertakings, the others use five [11]. ClauseBid chooses by the form number of the tender.

*Table 19. Other risks and responses*

| Risk | Level | Mitigation | Fallback |
| --- | --- | --- | --- |
| Too little data on new tenders | High | Daily updates, table import; the data scope is stated | Partner with the authority or VNPT for official data |
| Documents carry instructions to steer the AI | Medium | Blocked before sending; the model cannot submit, send or delete | Rules only for that file |
| Personal data leaks | Medium | Personal data in text is masked before it is sent to AI | Run fully on the local machine |
| Users rely on the result blindly | Medium | Never concludes “valid”; signatures and seals are confirmed by the user | Require confirmation before export |
| Open-source licences | Medium | PyMuPDF is under AGPL: a commercial release must buy a licence | Replace it with another library |

## References

Original texts from public bodies and bidding documents: [5], [11], [15], [19], [21]. Data, surveys and research: [3], [4], [17], [18]. Press: [1], [2], [6] to [10], [16], [20]. Information published by vendors: [12] to [14].

1. [VND 115 billion tender in Diên Sanh commune, Quảng Trị](https://baodauthau.vn/goi-thau-115-ty-tai-ban-qlda-dtxd-xa-dien-sanh-quang-tri-bao-lanh-sai-mot-ly-truot-ca-goi-thau-post211385.html). Bidding Newspaper, in Vietnamese.
2. [Tripped up by the bid bond: small error, large consequence](https://baodauthau.vn/say-chan-vi-bao-lanh-du-thau-loi-nho-hau-qua-lon-post190853.html). Bidding Newspaper, in Vietnamese.
3. [State management of e-procurement: challenges and opportunities](https://www.quanlynhanuoc.vn/2026/12/01/quan-ly-nha-nuoc-ve-dau-thau-qua-mang-thach-thuc-va-co-hoi-trong-boi-canh-chinh-quyen-dia-phuong-hai-cap-tai-viet-nam/). State Management Review, 01/12/2026.
4. [Improving the legal framework for companies in local public procurement](https://baochinhphu.vn/hoan-thien-khung-phap-ly-de-dn-tham-gia-dau-thau-cong-tai-dia-phuong-102220616114721406.htm). VCCI and UNDP survey, Government News, 16/06/2022, in Vietnamese.
5. [E-bidding documents for a software licence tender](https://www.vista.gov.vn/vn-uploads/dau-thau/2025_07/e-hsmt-ban-quyen-pm.pdf). vista.gov.vn, 07/2025.
6. [Disqualified over basic errors: how professional are bidders?](https://baodauthau.vn/bi-loai-vi-mac-loi-so-dang-tinh-chuyen-nghiep-cua-nha-thau-o-dau-post202856.html) Bidding Newspaper, in Vietnamese.
7. [Bidder rejected over the guarantor bank's omission, National Road 2D, Phú Thọ](https://baodauthau.vn/goi-thau-sua-chua-tuyen-quoc-lo-2d-tai-phu-tho-nha-thau-bi-loai-vi-thieu-sot-cua-ngan-hang-bao-lanh-post177638.html). Bidding Newspaper, in Vietnamese.
8. [All the ways to lose a tender through carelessness](https://baodauthau.vn/muon-kieu-truot-thau-vi-so-suat-post183097.html). Bidding Newspaper, in Vietnamese.
9. [Improving the chance of winning: the right diagnosis, the right strategy](https://baodauthau.vn/toi-uu-hoa-co-hoi-trung-thau-bat-dung-benh-chon-dung-chien-luoc-post203303.html). Interview with Dr N.V.H., Bidding Newspaper, in Vietnamese.
10. [Circular 134/2026/TT-BTC: some tenders have not adopted the new rules](https://baodauthau.vn/thong-tu-1342026tt-btc-mot-so-goi-thau-chua-cap-nhat-quy-dinh-moi-post209324.html). Bidding Newspaper, in Vietnamese.
11. [Circular 168/2026/TT-BTC, Article 7(5)](https://congbao.chinhphu.vn/van-ban/thong-tu-so-168-2026-tt-btc-472042.htm). Official Gazette of the Government, in Vietnamese.
12. [ThauSo, home page](https://thauso.vn/). Read on 26/12/2026.
13. [DauThau.info launches a new version of its bidding AI](https://dauthau.asia/news/savefile/tin-tuc/dauthau-info-hop-tac-luatvietnam-vn-ra-mat-ai-tu-van-dau-thau-phien-ban-moi-1696.html). DauThau.info, consulted through a summary.
14. [Using AI to analyse and write bids](https://tringhiatech.vn/vi/cau-chuyen-chuyen-doi-so/ung-dung-ai-trong-phan-tich-va-viet-ho-so-du-thau-sr85). Trí Nghĩa.
15. [Implementation opinions on accelerating AI in bidding, Document 195 of 2026](https://www.gov.cn/zhengce/zhengceku/202602/content_7058164.htm). National Development and Reform Commission of China, in Chinese.
16. [South Korea builds an AI platform for public software procurement](https://www.ddaily.co.kr/page/view/2026052614231514644). Digital Daily, 26/05/2026, in Korean.
17. [AI-assisted supplier-side screening of tenders in Colombia](https://ceur-ws.org/Vol-4290/icaiw_waai_3.pdf). CEUR Workshop Proceedings 4290, 2026.
18. [Firm-level surveys on public procurement in Croatia, Poland and Romania](https://blogs.worldbank.org/en/governance/firm-level-surveys-can-inform-reform-efforts-promote-more-sme-participation-public). World Bank, survey of May to June 2021.
19. [Law on Artificial Intelligence 134/2025/QH15](https://congbao.chinhphu.vn/van-ban/luat-so-134-2025-qh15-468694.htm). Official Gazette of the Government, in Vietnamese.
20. [Phù Mỹ inter-district road: do similar-contract rules limit bidders?](https://baodauthau.vn/goi-thau-duong-lien-huyen-phu-my-binh-dinh-hop-dong-tuong-tu-gioi-han-nha-thau-post165475.html) Bidding Newspaper, in Vietnamese.
21. [Decree 214/2025/NĐ-CP guiding the Law on Bidding on contractor selection](https://cdn.haiphong.gov.vn/gov-hpg/6874/tintuc/2025/8/nghi-dinh-214-4.8.2025.signed638921834575839494.pdf), Articles 29 to 32. Signed copy on the Hải Phòng portal, in Vietnamese.
