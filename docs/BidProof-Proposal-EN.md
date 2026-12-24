# BidProof

*An AI assistant that helps companies find the right tenders and avoid disqualification over paperwork errors*

| Field | Content |
| --- | --- |
| Competition | VNPT AI Hackathon, Track 1, Topic 06 |
| Author | Nguyễn Văn Linh |
| Date | 24/12/2026 |
| Contact | nguyenvanlinh1710.it@gmail.com |

## 1. Overview

A small company often has only one or two people preparing bids. They cannot look through every new tender, each tender comes with documents running to hundreds of pages, and a single paperwork error can get the company disqualified [2].

BidProof helps them enter more tenders with the people they already have: it finds tenders that fit the company, reads the important part of the bidding documents, and checks the bid before submission. Every warning points to the exact line in the source document so users can verify it themselves.

![Six key features](figures/highlights-en.svg)

*Figure 1. Six key features. Bars in the first tile are illustrative; other figures come from the product*

Results measured on 24/12/2026, before connecting any VNPT service (method in Section 6):

<!-- kpi -->
| No. | Meaning | No. | Meaning |
| --- | --- | --- | --- |
| 66/100 | trials where the tender a bidder actually entered ranked in the top 10 of 60; random choice gives 17 | 70/71 | requirements read correctly in 7 real bidding documents, 845 pages |
| 64/74 | real errors detected, taken from cases reported by the Bidding Newspaper (Báo Đấu thầu) | 0 | false warnings when reviewing clauses across those 845 pages |

## 2. Problem and context

*Who is affected.* Small and medium-sized companies bidding for construction, goods and services, where the person preparing bids usually has other duties. Topic 06 asks how to help them reach more opportunities without a matching increase in resources. The author sees three bottlenecks, each backed by data.

*Table 1. Three bottlenecks and the evidence*

| Bottleneck | Evidence |
| --- | --- |
| Missing suitable tenders | 548,789 tenders were published in 2025; 51.56% had only one bidder [9]. In the data collected by the author, 227 of 283 tenders with a known number of bidders also had only one |
| Bidding documents are long and contain errors | One real document runs to 171 pages, of which only 34 are specific to the tender [5]. From 26 newspaper articles the author recorded 165 errors in bidding documents, such as requiring a sales licence for ordinary goods |
| Disqualification over paperwork | An incorrect bid bond cannot be corrected after bid closing; the Bidding Newspaper calls this the most common group of errors [2] |

*Table 2. Three real cases*

| Tender | Error | Consequence |
| --- | --- | --- |
| VND 115 billion, Diên Sanh commune, Quảng Trị [1] | Bond amount in figures and in words did not match | Disqualified although its price was VND 11.8 billion below the winning bid |
| VND 10.3 billion, Bình Thạnh ward, Ho Chi Minh City [3] | Bond valid for 120 days, 150 days required | Disqualified |
| Two tenders issued on 09 and 10/09/2026 [4] | Bidding documents used a bond form that had been amended | Clarification needed to change the form |

*Why now.* The new Law on Bidding takes effect on 01/03/2027. The same clause may be right for one tender and wrong for another issued later.

*Not yet validated.* The evidence above comes from public sources. Direct interviews with 3 to 5 bidders are the first task in the plan in Section 7.

## 3. Current solutions and the gap

*Table 3. Comparison with current options, based on public information read up to 24/12/2026*

| Feature | Manual work | General chatbot | ThauSo [6] | BidProof |
| --- | --- | --- | --- | --- |
| Finding open tenders | Filter on the national system | No | Filter by field, area, price; email alerts | Ranked by contracts already completed, with reasons |
| Summary and Q&A | Read it yourself | Yes, may misquote | Yes | Yes, quotes matched to the source page |
| Competitor analysis | Look it up | No | Yes | Yes, as a reference tool |
| Detailed bid bond check | By eye | Unreliable | Bid review offered; bond check not mentioned | Yes |
| Law chosen by issue date | Depends on experience | No | Not mentioned | Yes |
| Separating tender-specific text from forms | No | No | Not mentioned | Yes, against 38 forms |
| Choosing a set of tenders by staff and equipment | Estimate | No | Not mentioned | Yes |
| Published accuracy | No | No | Not mentioned | Yes, with the test programs |

Five of the eight features are not presented on ThauSo's home page. DauThau.info is strong in tender data and legal Q&A [7]; Trí Nghĩa analyses requirements and supports bid writing [8]. These products may have features they have not published.

*The gap:* bidders need one tool that runs from finding tenders to checking their own bid, applies the law in force on the issue date, and can prove each finding.

## 4. Goals and success criteria

*Table 4. Targets for the MVP submission on 02/01/2027*

| Measure | Today | Target | How it is measured |
| --- | --- | --- | --- |
| Correct tender in the top 10 | 66/100 | 70/100 or more | Backtest over time on real award results |
| Violations in bidding documents detected | 17/32 sentences | 70% or more | 60 new clauses, with and without the language model |
| Warnings that are correct | 17/17 sentences | 85% or more | Same 60 clauses |
| Requirements read correctly | 70/71, on documents used in development | 90% or more | 3 documents never used before |
| Time to review one document | Not measured | At least 30% less | 3 to 5 bid staff, with and without BidProof |

*Expected impact.* For a 171-page document, at 2 minutes of careful reading per page, reading 34 pages instead of 171 cuts the time from about 5.7 hours to 1.1 hours. A company entering 20 tenders a year saves about 90 hours of reading. Two minutes and 20 tenders are assumptions, to be replaced by measured figures during the trial.

## 5. Solution

### 5.1 What users do with BidProof

![Feature map](figures/feature-map-en.svg)

*Figure 2. Features across the three steps of a tender*

*Step 1. Find and choose.* The company enters its profile once. BidProof ranks open tenders on three grounds: work similar to completed contracts, locations already served, and a manageable size. Tenders far beyond the company's capacity are pushed down, and missing information is stated as unknown.

![Tender finder](figures/screen-find.png)

*Figure 3. Two of 64 real tenders for a sample company: one to open first, one beyond its capacity*

*Step 2. Read and clarify.* Users see the text specific to the tender, which requirements are met or missing, and what to ask the buyer before the deadline.

![Clause review](figures/screen-review.png)

> (1) Issue found. (2) Verbatim quote with page number. (3) Legal basis in force on the issue date. (4) Drafted question. (5) The user decides whether to ask. (6) The same line highlighted on the source page.

*Figure 4. Clause review: the document cites a bond form that has been amended (sample data)*

![Compliance matrix](figures/screen-requirements.png) ![Amendment](figures/screen-changes.png)

*Figure 5. Left: requirements against capacity. Right: what the buyer has just changed (sample data)*

*Step 3. Prepare and submit.* BidProof fills in the bid bond and power of attorney forms, then checks the whole bid. Each error comes with a way to fix it while there is still time.

![Bid check](figures/screen-bid-check.png)

> (1) Overall verdict. (2) Error: the two ways of writing the amount differ. (3) Correct wording to send to the bank. (4) Where the error is.

*Figure 6. Bid bond check, recreating the error in the VND 115 billion case (sample data)*

### 5.2 Why AI is needed

Written rules only recognise wording they already know. For example, a rule recognises “a contract terminated early means failure” but misses “if just one contract was liquidated ahead of time, the bid is rejected at once”, although both mean the same. Before choosing a large language model, the author tested lighter options on 32 violating and 32 valid sentences.

*Table 5. Options tested for clause review*

| Option | Result | Strength | Weakness |
| --- | --- | --- | --- |
| Written rules | Detected 17/32, wrong on 0/32 | Fast, explainable | Miss other ways of saying the same thing |
| Small embedding model (multilingual-e5-small) | Ranked 58% of pairs correctly; guessing gives 50% | Runs locally, finds related passages | Cannot tell a ban from a permission |
| Inference model (mDeBERTa, 339 MB) | Detected 2/32, wrong on 1/32 | Runs locally | Recognises almost no violations |
| VNPT large language model | Not measured, awaiting access keys | Understands new wording, gives reasons | May invent, so it must pass the verification gate |

BidProof therefore uses both: rules keep the certain part, the large language model proposes what the rules miss, and the verification gate removes findings without evidence.

### 5.3 Architecture and technology

![Architecture](figures/architecture-en.svg)

*Figure 7. Four technology layers. The bold frame marks the verification layer built by BidProof*

*Data flow.* A document is converted to text with page numbers, split into clauses, and compared with the law in force on the issue date. Personal data is masked before anything is sent to AI. AI output returns to the verification layer before it reaches the user.

*Table 6. Techniques used for each task*

| Task | Technique | When a VNPT service is unavailable |
| --- | --- | --- |
| Finding tenders | VNPT Embedding for meaning, BM25 for words, plus location and size | multilingual-e5-small running locally (MIT licence) |
| Reading files | PyMuPDF, python-docx, openpyxl; SmartReader for scans and photos | Marked as unchecked; the user types the text next to the image |
| Quick read | Matching 6-syllable sequences against 38 forms from Circulars 79/2025 and 134/2026 | Not affected |
| Asking the document | RAG (find relevant passages, then answer): BM25 and Embedding retrieve, the language model or SmartBot answers; SmartVoice listens and speaks | Quotes the retrieved passages verbatim |
| Clause review | 8 checks written as rules; the language model proposes more | Rules only |
| Checking papers and prices | Programmatic comparison of amounts, dates and ratios; arithmetic correction rules in Decree 214/2025 | Not affected |
| Multi-tender plan | Tries every combination for up to 14 tenders, by staff and equipment | Not affected |

![Verification gate](figures/gate-en.svg)

*Figure 8. The verification gate: a suspected issue must pass these stages before it becomes a warning*

Stage 1 uses no AI, and a “Confirmed” finding made by a rule only needs this stage. Stages 2 and 3 need language models; stage 3 needs three models and only two are configured, so it is not yet active.

*What is new* is the combination, not a new algorithm: AI reads, the program verifies the evidence, and the law is applied by the issue date of each tender. The server is written in Python (FastAPI) with a web interface, and a Docker file is included for deployment on VNPT Cloud.

## 6. Evidence of feasibility

*Table 7. Results on 24/12/2026, before connecting VNPT services*

| Test | Result |
| --- | --- |
| Tender finder, 100 cases of a bidder returning | Correct tender in the top 10: 66 times. Words only: 41. Meaning only: 39. Random: 17 |
| 7 real bidding documents, 845 pages | 70/71 requirements read correctly, 1 clause worth asking about, no false warnings |
| Real errors reported by the press, held-out set | 64/74 detected |
| Questions on real documents | 22/22 answered correctly; 28/28 questions with no answer in the document correctly declined |
| 10 sample bid bonds | All 8 faulty bonds detected, 1 conditional bond passed to a person, 1 correct bond not flagged |
| Competitor forecast, backtest on 192 tenders | The winner was among the 8 names listed in 30 tenders, because most bidders had never appeared in the data. This feature is for reference only |
| Speed | 845 pages read and reviewed in 12 seconds, a 171-page document in about 2 seconds, on a laptop |

![Before and after](figures/results-en.svg)

*Figure 9. First and current versions on real data*

*How the finder was tested.* In each trial the system only knows the tenders a bidder had entered before, then ranks 60 tenders published around that time. Location and size contribute most; comparing meaning moves the correct tender higher within the top group.

*Held-out set.* The rules were written from 91 errors in 14 articles. They were then measured on 74 errors in 12 other articles not seen while writing the rules; the errors were identified by the newspaper, not by the author. The first version scored 0/74 because these checks did not exist yet.

*Available now:* the full flow from finding tenders to checking bids in a web interface, with 317 automated tests passing. *Not yet available:* results with live VNPT services (the connection is written and has only been tested against a simulated server), figures for scans and handwriting, and trials with bid staff.

*Limits.* The seven real documents were also used to improve the reader, so new documents may give lower results. Clause review currently finds about half of the violations in the test sentences because it uses rules only.

## 7. MVP scope and plan

*One main flow for Round 2:* find tenders that fit the company, read the requirements in the bidding documents, check the bid bond before submission. This flow already runs; Round 2 focuses on connecting live VNPT services, measuring again, and letting bid staff try it.

*Table 8. MVP scope*

| Must have | Nice to have | Out of scope |
| --- | --- | --- |
| Finding and ranking tenders; reading requirements and comparing capacity; clause review with AI; bid bond check; quotes that open at the source | Voice questions; multi-tender plan; competitor lookup | Submitting bids for the user; ruling that a signature or seal is genuine; replacing legal advice |

![Plan](figures/plan-en.svg)

*Figure 10. Plan from proposal submission to the MVP deadline*

*Decision point on the evening of 30/12.* If the model detects more than 17/32 and at least 85% of its warnings are correct, it is enabled in the main flow. Otherwise it only suggests passages to read, and warnings come from the rules. The days from 03/01 to 07/01/2027 are for the final round: fixes from feedback, rehearsal, and an offline backup.

## 8. Market and business model

*Table 9. Market size, annual revenue*

| Layer | Calculation | Value |
| --- | --- | --- |
| Total market (TAM) | About 225,000 bidders [10] × VND 299,000 × 12 months | VND 807 billion |
| Serviceable market (SAM) | Assumes 10% bid regularly and would pay: 22,500 bidders | VND 81 billion |
| First-year target (SOM) | 300 paying customers, about 1.3% of the SAM | VND 1.1 billion |

*Cross-check by number of bids.* About 163,300 tenders in 2025 were not direct appointments [9]. Assuming the shares of tenders with one, two and three or more bidders (51.56%, 20.91%, 27.53%) apply to this group, the number of bids is at least 163,300 × (0.5156 × 1 + 0.2091 × 2 + 0.2753 × 3) ≈ 287,000. At VND 200,000 to 500,000 per bid this gives VND 57 to 144 billion, the same order as the SAM.

*Table 10. Planned pricing*

| Plan | Monthly price | Includes |
| --- | --- | --- |
| Free | VND 0 | Tender finder, 3 bid bond checks |
| Basic | VND 299,000 | Unlimited bid checks; review of 10 bidding documents |
| Business | VND 999,000 | Several users, multi-tender plan, installation on a private server |

Prices sit within the range ThauSo currently charges, VND 199,000 to 1,499,000 [6]. BidProof does not charge by win rate or number of warnings, so it gains nothing from raising more of them. The AI cost per document will be measured in Round 2, with a target below 20% of the price.

*First ten customers.* The data contains 76 bidders that entered two or more tenders, mostly in construction. BidProof will contact this group and the 3 to 5 bidders interviewed, offering a free check of one real bid bond. The 60-day target is 10 trial users and 3 paying customers.

*Growth channels.* Bundling with digital signatures and e-invoices through VNPT's provincial offices, which serve the same business customers; contractor associations; and a weekly analysis of common bid errors to attract free users.

## 9. Data, risks and legal matters

*Table 11. Data and rights of use*

| Data | Source | Rights and handling |
| --- | --- | --- |
| Open tenders | 64 tenders from the Bidding Newspaper; users import an Excel table or paste a notice | Only facts and links are kept. No automated collection from the national e-procurement system because its search is protected by a captcha; a direct connection needs support from the authority or VNPT |
| Bidding documents, award results | 7 public documents; 292 awards from the press | A source link is kept for every item |
| Legal texts | 14 texts, 5 of them in full | Public documents of the State |
| Company files | Uploaded by users | Stay on their computer or server and can be deleted |

*Table 12. Main risks and responses*

| Risk | Level | Mitigation | Plan B |
| --- | --- | --- | --- |
| AI invents or misquotes | High | Quotes must match verbatim; numbers in an answer must appear in the quote | Drop the finding and show only the source passage |
| The model does not find more | Medium | Measure with and without the model on the same sentences | Focus on finding tenders and checking papers |
| Personal data leaks (Decree 13/2023) | Medium | Names, ID numbers, phones and accounts are masked before text is sent to AI | Run fully on the local machine with external services off |
| Regulations change or a rule misreads the law | High | Rules carry effective dates and lock when a text changes; experts are invited to review them | Pass to a person until updated |
| Users trust the result blindly | Medium | Unchecked parts are always shown; signatures and seals go to a person | Require confirmation before export |
| Too little data on new tenders | High | Import tables, paste notices; state clearly that this is part of the market | Partner for official data |

Scanned pages sent to SmartReader are images, so personal data in them cannot yet be masked; the interface states this. Open-source libraries are listed with their licences; PyMuPDF is under AGPL, so a commercial release must buy a licence or replace it. BidProof only recommends; the user decides and is responsible for submission.

## References

1. [VND 115 billion tender in Diên Sanh commune, Quảng Trị](https://baodauthau.vn/goi-thau-115-ty-tai-ban-qlda-dtxd-xa-dien-sanh-quang-tri-bao-lanh-sai-mot-ly-truot-ca-goi-thau-post211385.html). Bidding Newspaper, in Vietnamese.
2. [Disqualified over basic errors: how professional are bidders?](https://baodauthau.vn/bi-loai-vi-mac-loi-so-dang-tinh-chuyen-nghiep-cua-nha-thau-o-dau-post202856.html) Bidding Newspaper, in Vietnamese.
3. [Validity slips cost bidders the chance to compete](https://baodauthau.vn/so-suat-tinh-hop-le-nha-thau-mat-co-hoi-canh-tranh-post207730.html). Bidding Newspaper, in Vietnamese.
4. [Circular 134/2026/TT-BTC: some tenders have not adopted the new rules](https://baodauthau.vn/thong-tu-1342026tt-btc-mot-so-goi-thau-chua-cap-nhat-quy-dinh-moi-post209324.html). Bidding Newspaper, in Vietnamese.
5. [E-bidding documents for a software licence tender](https://www.vista.gov.vn/vn-uploads/dau-thau/2025_07/e-hsmt-ban-quyen-pm.pdf). vista.gov.vn, 07/2025.
6. [ThauSo, home page and pricing](https://thauso.vn/). Read on 24/12/2026.
7. [DauThau.info launches a new version of its bidding AI](https://dauthau.asia/news/savefile/tin-tuc/dauthau-info-hop-tac-luatvietnam-vn-ra-mat-ai-tu-van-dau-thau-phien-ban-moi-1696.html). DauThau.info, read through a summary only.
8. [Using AI to analyse and write bids](https://tringhiatech.vn/vi/cau-chuyen-chuyen-doi-so/ung-dung-ai-trong-phan-tich-va-viet-ho-so-du-thau-sr85). Trí Nghĩa.
9. [State management of e-procurement: challenges and opportunities](https://www.quanlynhanuoc.vn/2026/12/01/quan-ly-nha-nuoc-ve-dau-thau-qua-mang-thach-thuc-va-co-hoi-trong-boi-canh-chinh-quyen-dia-phuong-hai-cap-tai-viet-nam/). State Management Review, 01/12/2026.
10. [Bidders that are listed companies](https://dauthau.asia/news/tin-tuc/nha-thau-la-cong-ty-niem-yet-tren-san-chung-khoan-1842.html). DauThau.info, read through a summary only.
