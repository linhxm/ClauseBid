# ClauseBid

*An AI assistant that helps companies find the right tenders and avoid disqualification over paperwork errors*

| Field | Content |
| --- | --- |
| Competition | VNPT AI Hackathon, Track 1, Topic 06 |
| Author | Nguyễn Văn Linh |
| Date | 25/12/2026 |
| Contact | nguyenvanlinh1710.it@gmail.com |

## 1. Overview

In Quảng Trị, a bidder offered VND 11.8 billion less than the winner of a VND 115 billion tender and was still disqualified, because the amount in its bid bond did not match in figures and in words [1]. In Vĩnh Long, a joint venture was removed from a VND 90.22 billion tender because two words, “hoặc không” (“or fails to”), were missing from its bid bond [2]. Both were stopped by a line of text, not by price.

ClauseBid is an AI assistant for companies with only one or two people preparing bids. Users drop in the bidding documents and their own bid; the assistant reads, compares, drafts the papers that need to go out, and stops only where a person must decide. Every finding opens at the exact line in the source document.

![Six key features](figures/highlights-en.svg)

*Figure 1. Six key features. Bars in the first tile are illustrative; other figures come from the product*

Results measured on 25/12/2026, before connecting any VNPT service; an open model running locally stands in for the language model (method in Sections 5.3 and 6):

<!-- kpi -->
| No. | Meaning | No. | Meaning |
| --- | --- | --- | --- |
| 15/16 | violations in unfamiliar wording recognised by AI, where written rules recognised none; the AI also flagged 4/16 valid sentences | 70/71 | requirements read correctly in 7 real bidding documents, 845 pages, with no false warnings |
| 64/74 | real errors detected, taken from cases reported by the Bidding Newspaper (Báo Đấu thầu) | 264/272 | test bid bonds missing one word such as “or” or “not” flagged as errors; the other 8 passed to a person |

## 2. Problem and context

*Who is affected.* Small and medium-sized companies bidding for construction, goods and services, where the person preparing bids usually has other duties. Topic 06 asks how to help them reach more opportunities without a matching increase in resources. There are three bottlenecks, each backed by public data.

*Table 1. Three bottlenecks and the evidence*

| Bottleneck | Evidence |
| --- | --- |
| Missing suitable tenders | 548,789 tenders were published in 2025 [3], more than a small company can read. A VCCI and UNDP survey lists invitations that are not widely published among the common difficulties [4]. Among tenders with results, 51.56% had only one bidder [3]: competition is low, although this does not prove that bidders missed tenders |
| Long documents, short deadlines | Too little time to prepare is also among the difficulties companies report most often [4]. One real document runs to 171 pages, of which only 34 are specific to the tender [5] |
| Disqualification over paperwork | The Bidding Newspaper calls faulty bid security the most common group of errors [6]; an incorrect bid bond cannot be corrected after bid closing |

*Table 2. Four bidders rejected over a bid bond*

| Tender | Error | What was lost |
| --- | --- | --- |
| VND 115 billion, Quảng Trị [1] | Amount in figures and in words did not match | Its price was VND 11.8 billion below the winning bid |
| VND 90.22 billion, Vĩnh Long [2] | Undertaking 4 did not match the form; comparing the two passages quoted by the press shows “or fails to” is missing | Rejected at the validity check |
| VND 12.68 billion, Phú Thọ [7] | The final sentence, an unconditional promise to pay, was missing | It offered VND 11.863 billion against a winning price of 11.995 billion |
| VND 108.256 billion, Quảng Ninh [8] | Wording on the obligation to pay was missing | The bidder admitted it had not rechecked the bank's letter; the tender was cancelled |

*What practitioners say.* In the Phú Thọ case, L.V.T., director of the lead company in the disqualified joint venture, said the bank had left out the last line of the form while typing [7]. Many bidders acknowledge that the wording depends on the bank, which sometimes still uses a generic or outdated form [2]. Dr N.V.H., former head of the Public Procurement Agency, said of errors made at submission: “These are all errors that can be ruled out entirely if companies set up strict document control before submitting” (translated) [9]. Small companies lack exactly that: a second reader.

*Why now.* In little more than two months the bid bond form was amended twice, by Circular 134/2026 from 09/09 and Circular 168/2026 from 14/11 [10] [11]. The new Law on Bidding takes effect on 01/03/2027. A form that was right last month may already be outdated for a tender issued this month.

*Not yet validated.* The evidence above comes from the press, surveys and published data, not from a survey by the author.

## 3. Current solutions and the gap

*Table 3. Comparison with current options, based on public information read up to 24/12/2026*

| Feature | Manual work | General chatbot | ThauSo [12] | ClauseBid |
| --- | --- | --- | --- | --- |
| Finding open tenders | Filter on the national system | No | Filter by field, area, price; updated every 30 minutes | New notices collected daily, ranked by contracts already completed, with reasons |
| Summary and Q&A | Read it yourself | Yes, may misquote | Yes, with a confidence level | Yes, quotes matched to the source page |
| Bid review | By eye | Unreliable | Yes, against the tender's requirements | Yes, including a word-by-word check of the bid bond |
| Running the whole chain of tasks | Do it yourself | One at a time | User chooses each task | The assistant links the steps, rechecks, hands over |
| Forms and law by issue date | Depends on experience | No | Finds expired legal bases; choice by date not mentioned | Yes, and finds new texts on government sites |
| Separating tender-specific text from forms | No | No | Not mentioned | Yes, against 38 forms |
| Published accuracy | No | No | Not mentioned | Yes, with test code |

ThauSo is stronger in tender data; DauThau.info is strong in search and legal Q&A [13]; Trí Nghĩa supports bid writing [14]. For a company with two people preparing bids, more opportunities does not mean more notices; it means knowing which few tenders are worth the work and submitting bids that are not rejected. ClauseBid concentrates on those two tasks.

*Where the world is heading.* China's national guidance on AI in bidding includes suggesting suitable tenders to bidders and letting them check their own bids before submission [15]. South Korea is spending KRW 1.78 billion on an AI platform that helps public agencies prepare requests for proposals [16]. A 2026 study of an AI assistant for bidders notes that most research still serves the buying side [17]. In Croatia and Romania, the effort of preparing a bid is the leading administrative obstacle before a public contract is signed, cited by 44% and 55% of companies surveyed [18].

*The gap:* buyers are getting more and more help from AI while small bidders still check everything by eye. ClauseBid stands on the bidder's side.

## 4. Goals and success criteria

*Table 4. Targets for the MVP submission on 02/01/2027*

| Measure | Today | Target | How it is measured |
| --- | --- | --- | --- |
| Correct tender in the top 10 | 66/100, 95% confidence interval 56 to 75; equal to using location and size only | Better than location and size only, with the confidence interval of the difference above 0 | At least 300 trials, same set for both methods |
| Violations in bidding documents detected | Unfamiliar wording: 0/16 with rules only, 15/16 with the stand-in model | 80% or more with the VNPT model, under 10% flagged unnecessarily | 60 new clauses, with and without the model |
| Warnings that are correct | 17/17 sentences | 85% or more | Same 60 clauses |
| Requirements read correctly | 70/71, on documents used in development | 90% or more | 3 documents never used before |
| Time to review one document | Not measured | At least 30% less | 3 to 5 bid staff, with and without ClauseBid |

*Expected impact.* For a 171-page document, at 2 minutes of careful reading per page, reading 34 pages instead of 171 cuts the time from about 5.7 hours to 1.1 hours. A company entering 20 tenders a year saves about 90 hours of reading. Two minutes and 20 tenders are assumptions, to be replaced by measured figures during the trial.

## 5. Solution

### 5.1 The assistant does the legwork, people keep the decisions

![The Assistant's working loop](figures/agent-loop-en.svg)

*Figure 2. The Assistant's working loop*

The assistant takes files or a one-line request, plans the work, calls the right tools and then checks its own output: quotes are read again in the source file, and a bid bond it drafts must pass the same check used for the bank's letter. If the documents change along the way, it reads them again and redoes the affected steps. The result is not a long report but a short list of decisions for a person, ordered by urgency.

![Decisions to make](figures/screen-agent-tasks.png) ![Steps completed](figures/screen-agent-steps.png)

*Figure 3. After dropping in three files. Left: decisions for a person. Right: completed steps (sample data)*

*Four built-in limits.* The assistant never submits a bid, sends a letter, approves or deletes anything for the user. Each run is capped at 14 steps and 90 seconds. The language model may only propose the order of work and cannot create new tools. Until a model is connected, as in the current version, the assistant follows a preset order: an automated workflow that checks its own results. Text hidden in a document to steer the AI is blocked before it reaches the model.

### 5.2 What users do with ClauseBid

![Feature map](figures/feature-map-en.svg)

*Figure 4. Features across the three steps of a tender. The five shaded cells form the main flow to be completed in Round 2; the others are supporting features that already run*

*Step 1. Find and choose.* The company enters its profile once. New tender notices are collected every day from public pages, each with its source link. ClauseBid ranks them on three grounds: work similar to completed contracts, locations already served, and a manageable size. Tenders far beyond its capacity are pushed down; missing information is marked unknown.

![Tender finder](figures/screen-find.png)

*Figure 5. Two real tenders collected automatically, ranked for a hypothetical company that completed a VND 180 billion contract in Đắk Lắk: one to open first, one beyond its capacity (the interface is in Vietnamese)*

*Step 2. Read and clarify.* Users see the text specific to the tender, which requirements are met or missing, what the buyer has just changed, and what to ask before the clarification deadline.

![Clause review](figures/screen-review.png)

> (1) Issue found. (2) Verbatim quote with page number. (3) Legal basis in force on the issue date. (4) Drafted question. (5) The user decides whether to ask. (6) The same line highlighted on the source page.

*Figure 6. Clause review: the document cites a bond form that has been amended (sample data)*

*Step 3. Prepare and submit.* ClauseBid fills in the bid bond and power of attorney forms, then checks the whole bid. The bond is compared word by word with the form in force, including the names of the buyer, the tender and the bidder. Each error comes with the correct wording and a ready letter asking the bank to reissue, while there is still time.

![Bid check](figures/screen-bid-check.png)

> (1) Overall verdict. (2) The two missing words, shown inside the official sentence. (3) What to ask the bank. (4) The exact place in the letter.

*Figure 7. Bid bond check, recreating the error in the VND 90.22 billion tender in Vĩnh Long (sample data)*

*Two versions in force at once.* Circular 168/2026 turned Forms 04A and 04B into two versions. Bidding documents based on forms 3A, 4A, 5A, 11A and 12A use the version with four undertakings; the others use five, adding refusal to negotiate the contract [11]. ClauseBid picks the version from the form number of the tender, and asks the user when the number cannot be read.

### 5.3 Why AI is needed

Written rules only recognise wording they already know. The bidding documents for a road in Bình Định required that “for each type of equipment to be mobilised, at least 50% must be owned by the bidder” (translated) [21]. The rules miss this sentence; the language model catches it. To choose an approach, the author measured options that run locally on 32 violating and 32 valid sentences written for the test.

*Table 5. Options for clause review*

| Option | Result | Comment |
| --- | --- | --- |
| Written rules | Detected 17/32, wrong on 0/32 | Fast, explainable, miss other ways of saying the same thing |
| Small embedding model (multilingual-e5-small) | Ranked 58% of pairs correctly; guessing gives 50% | Finds related passages, cannot tell a ban from a permission |
| Inference model (mDeBERTa, 339 MB) | Detected 2/32, wrong on 1/32 | Recognises almost no violations |
| Small language models (Qwen3 0.6B and 1.7B) | Detected 19/32 and 18/32, wrong on 21/32 and 13/32 | Too many false warnings to be usable |
| Rules plus a medium model (Qwen3.5 4B), asked rule by rule with examples | Detected 30/32, wrong on 3/32 | The approach ClauseBid chose; stands in for the VNPT model |
| Rules plus the VNPT large language model | Not measured, awaiting access keys | Must beat the stand-in, above all on unnecessary flags |

*What is lost if the AI is switched off?* The ability to recognise unfamiliar wording. To measure this, the author wrote 32 more sentences after the way of questioning the model had been fixed. Checking of papers does not change, because that part is deliberately not given to AI.

*Table 6. With and without AI*

| Task | Without AI | With AI |
| --- | --- | --- |
| 16 violations in unfamiliar wording | 0 detected | 15 detected |
| 7 clauses from real documents, reported by the press | 4 detected | 7 detected |
| 16 new valid sentences | None flagged | 4 flagged unnecessarily |
| 62 clauses from 7 real documents with no known violation | None flagged | 10 flagged unnecessarily |
| Tender finder, 100 trials | 66 | 66, no gain yet |
| Checking bid bonds, price tables, dates | Complete | AI not used |

The AI recognises more but also flags too much, so its findings are shown at two levels. Only a clause that also passes the verification gate becomes a warning: with this small model that leaves 3 of the 16 violations and none of the 16 valid sentences. The rest are shown as “Uncertain”, a suggestion to read the clause again. The AI cannot delete a finding made by a rule: when the two disagree, the user decides.

### 5.4 Architecture and technology

![Architecture](figures/architecture-en.svg)

*Figure 8. Five technology layers. The bold frame marks the verification layer built by ClauseBid*

*Automatic updates.* Every day ClauseBid reads tender notices in the Bidding Newspaper and the lists of new legal texts on the Government document portal and the Official Gazette. Texts related to bidding go to a waiting list; one click downloads the full text and fills in the amended articles, and only after the user confirms does it become a basis for checking.

*Data flow.* A document is converted to text with page numbers, split into clauses, and compared with the law in force on the issue date. Personal data is masked before anything is sent to AI. AI output returns to the verification layer before it reaches the user.

*Table 7. Techniques used for each task*

| Task | Technique | When a VNPT service is unavailable |
| --- | --- | --- |
| Coordinating the work | A loop of planning, tool use and self-checking; the language model proposes the order | Uses the default order |
| Finding tenders | VNPT Embedding for meaning, BM25 for words, plus location and size | multilingual-e5-small running locally (MIT licence) |
| Reading files | PyMuPDF, python-docx, openpyxl; SmartReader for scans and photos | Marked as unchecked; the user types the text next to the image |
| Quick read | Matching 6-syllable sequences against 38 forms from Circulars 79/2025 and 134/2026 | Not affected |
| Asking the document | RAG (find relevant passages, then answer): BM25 and Embedding retrieve, the language model or SmartBot answers; SmartVoice listens and speaks | Quotes the retrieved passages verbatim |
| Clause review | 8 checks written as rules; the language model proposes more | Rules only |
| Checking papers and prices | Word-by-word comparison with Forms 04A and 04B, chosen by form number and issue date; amounts, dates and ratios; arithmetic correction rules in Decree 214/2025 | Not affected |

![Verification gate](figures/gate-en.svg)

*Figure 9. The verification gate: a suspected issue must pass these stages before it becomes a warning*

Stage 1 uses no AI, and a “Confirmed” finding made by a rule only needs this stage. Stages 2 and 3 need language models; stage 3 needs three models and only two are configured, so it is not yet active.

*Table 8. The eight checks and their basis in Decree 214/2025*

| Sign in the bidding documents | Legal basis |
| --- | --- |
| Similar contracts limited to one locality | Article 26(2): no conditions that restrict participation by bidders |
| Equipment must be owned by the bidder | Article 26(2) |
| Certificates tied to a location or a contract in progress | Article 26(2) |
| Rejecting bidders over any terminated contract | Article 26(2) |
| Demanding special letters from a manufacturer or a buyer | Article 26(2) |
| Naming a brand without “or equivalent” | Article 26(9) |
| Requiring a manufacturer's sales licence or authorisation | Article 26(12), except special, complex goods that depend on the manufacturer's responsibility |
| Scoring bidding reputation in the technical part | Article 20(2) |

Five checks rely on the general provision in Article 26(2), so they are shown only as points worth asking about, not as a ruling that the buyer broke the law. Decree 349/2026 did not amend either article. No bidding expert has reviewed the eight checks yet.

*What is new* is the combination, not a new algorithm: the assistant acts on its own but has to prove its work, and every tender is judged by the form and the law of its issue date. The server is written in Python (FastAPI) with a web interface, and a Docker file is included for deployment on VNPT Cloud.

## 6. Evidence of feasibility

*Table 9. Results on 25/12/2026, before connecting VNPT services*

| Test | Result |
| --- | --- |
| Tender finder, 100 cases of a bidder returning | Correct tender in the top 10: 66 times. Location and size only: 66. Words only: 41. Meaning only, by AI: 39. Random: 17 |
| 7 real bidding documents, 845 pages | 70/71 requirements read correctly, 1 clause worth asking about, no false warnings |
| Real errors reported by the press, held-out set | 64/74 detected |
| Questions on real documents | 22/22 answered correctly; 28/28 questions with no answer in the document correctly declined |
| 272 bid bonds missing one of five key Vietnamese words for “or”, “not”, “refuse” and “must” | 264 flagged as errors, 8 passed to a person, none missed |
| 2,284 bid bonds missing any one word in the undertakings | 1,740 flagged as errors, 376 passed to a person, 156 noted as a minor word, 12 not flagged (the words for “number” and “of” when citing a legal text) |
| 2,419 bid bonds with one word missing or one accent wrong in a name, from 16 real tenders | All 2,419 flagged as errors |
| 112 bid bonds worded differently but complete, or with correct names | No false warnings |
| Assistant on the 7 real documents | 6 to 7 steps, 3 to 5 files drafted, 2 to 7 decisions left for a person; about 1 second after reading |
| Automatic collection of tenders and legal texts | Five known bidding regulations were hidden and the system searched 266 texts for them: 4 found, no false suggestions; the fifth was older than the list on the portal. One run collected 38 open tenders |
| Reading speed | 845 pages in 12 seconds on a laptop |

![Before and after](figures/results-en.svg)

*Figure 10. First and current versions on real data*

*How the finder was tested.* In each trial the system only knows the tenders a bidder had entered before, then ranks 60 tenders published around that time. Location and size alone already reach 66, so AI matching of meaning has not yet brought any extra tender into the top 10; it only moves the correct one slightly higher (mean reciprocal rank 0.41 against 0.37). VNPT Embedding must beat this baseline to be worth using.

*Held-out set.* The rules were written from 91 errors in 14 articles. They were then measured on 74 errors in 12 other articles not seen while writing the rules; the errors were identified by the newspaper, not by the author. The first version scored 0/74 because these checks did not exist yet.

*Available now:* the full flow from finding tenders to checking bids in a web interface, with 375 automated tests passing. *Not yet available:* results with live VNPT services (the connection is written and has only been tested against a simulated server), figures for scanned bid bonds and handwriting, and trials with bid staff.

*Limits.* The seven real documents were also used to improve the reader, so new documents may give lower results. The test bid bonds contain errors generated systematically from the official form, not letters from real banks. The clause review sentences were written by the author and have not been reviewed by an expert; the sample is small, so 15/16 has a 95% confidence interval of 72 to 99%. The result shows that AI is worth adding, not the accuracy to expect in operation.

## 7. MVP scope and plan

*One main flow for Round 2:* find tenders that fit the company, read the requirements in the bidding documents, and check the bid bond before submission, linked by the assistant into a single action. This flow already runs; Round 2 focuses on connecting live VNPT services, measuring again, and letting bid staff try it.

*Table 10. MVP scope*

| Must have | Nice to have | Out of scope |
| --- | --- | --- |
| Coordinating assistant; finding and ranking tenders; reading requirements and comparing capacity; clause review with AI; bid bond check; quotes that open at the source | Voice questions; multi-tender plan; competitor lookup | Submitting bids for the user; ruling that a signature or seal is genuine; replacing legal advice |

![Plan](figures/plan-en.svg)

*Figure 11. Plan from proposal submission to the MVP deadline*

*Decision point on the evening of 30/12.* If the VNPT model detects more than the rules on the 60 new clauses and at least 85% of its warnings are correct, it is enabled in the main flow. Otherwise it only suggests passages to read, and warnings come from the rules. The days from 03/01 to 07/01/2027 are for the final round: fixes from feedback, rehearsal, and an offline backup.

## 8. Market and business model

*Table 11. Market size, annualised revenue*

| Layer | Calculation | Value |
| --- | --- | --- |
| Total market (TAM) | About 225,000 bidders [19] × VND 299,000 × 12 months | VND 807 billion |
| Serviceable market (SAM) | Assumes 10% bid regularly and would pay: 22,500 bidders | VND 81 billion |
| Target at the end of year one (SOM) | 300 paying customers, about 1.3% of the SAM; annualised as if all 300 paid for 12 months | VND 1.1 billion |

*Cross-check by number of bids.* About 163,300 tenders in 2025 were not direct appointments [3]. Assuming the shares of tenders with one, two and three or more bidders (51.56%, 20.91%, 27.53%) apply to this group, the number of bids is at least 163,300 × (0.5156 × 1 + 0.2091 × 2 + 0.2753 × 3) ≈ 287,000. At VND 200,000 to 500,000 per bid this gives VND 57 to 144 billion, the same order as the SAM.

*Table 12. Planned pricing*

| Plan | Monthly price | Includes |
| --- | --- | --- |
| Free | VND 0 | Tender finder, 3 bid bond checks |
| Per tender | VND 199,000 per tender | For companies that bid a few times a year: reading the bidding documents and checking the bid for that tender |
| Basic | VND 299,000 | Assistant; 100 bid checks; review of 10 bidding documents |
| Business | VND 999,000 | Several users, multi-tender plan, installation on a private server |

Prices sit within the range ThauSo currently charges, VND 199,000 to 1,499,000 [12]. ClauseBid does not charge by win rate or number of warnings, so it gains nothing from raising more of them. The AI cost per document will be measured in Round 2, with a target below 20% of the price.

*First ten customers.* The data contains 76 bidders that entered two or more tenders, mostly in construction. ClauseBid will contact this group, offering a free check of one real bid bond. The 60-day target is 10 trial users and 3 paying customers.

*If the features are copied.* The national system could check bond forms itself, and competitors could add word-by-word comparison. ClauseBid would still have three advantages: it checks before the bank issues the letter, while changes are possible; it cross-checks the whole bid, not one letter; and it works for the bidder. From the second year, the main asset is a library of real, anonymised errors, collected with customers' consent and used to warn about common errors by type of tender and document.

*Growth channels.* Bundling with digital signatures and e-invoices through VNPT's provincial offices, which serve the same business customers; contractor associations; and a weekly analysis of common bid errors to attract free users.

## 9. Data, risks and legal matters

*Table 13. Data and rights of use*

| Data | Source | Rights and handling |
| --- | --- | --- |
| Open tenders | Collected daily from the tender section of the Bidding Newspaper; users import an Excel table or paste a notice | Only pages that allow automated reading; only facts and links are kept. No automated collection from the national e-procurement system because its search is protected by a captcha; a direct connection needs support from the authority or VNPT |
| Bidding documents, award results | 7 public documents; 292 awards from the press | A source link is kept for every item |
| Legal texts | 16 texts, 5 of them in full; new texts collected from the Government document portal and the Official Gazette | Public documents of the State |
| Company files | Uploaded by users | Stay on their computer or server, can be deleted, and actions are logged. The MVP serves one company per installation and does not encrypt files itself; a shared version must separate each customer's data and encrypt it at rest and in transit before it goes on sale |

*Table 14. Main risks and responses*

| Risk | Level | Mitigation | Plan B |
| --- | --- | --- | --- |
| AI invents or misquotes | High | Quotes must match verbatim; numbers in an answer must appear in the quote | Drop the finding and show only the source passage |
| Documents carry instructions to steer the AI | Medium | Sentences aimed at the AI are found and blocked before sending; the model cannot submit, send or delete | Use rules only for that file |
| ClauseBid misses an error and a customer is disqualified | High | Every check records the files, form, applicable date and result of each item; unchecked parts are stated | Reproduce the case, add it to the tests, alert customers with similar bids, refund that tender |
| Personal data leaks (Law 91/2025, Decree 356/2025) | Medium | Names, ID numbers, phones and accounts are masked before text is sent to AI | Run fully on the local machine with external services off |
| Regulations change or a rule misreads the law | High | Rules carry effective dates and lock when a text changes; experts are invited to review them | Pass to a person until updated |
| Users trust the result blindly | Medium | The wording is “no error found within the checks”, never “valid”; signatures and seals go to a person | Require confirmation before export |
| Law on Artificial Intelligence 134/2025, in force from 01/03/2026 [20] | Medium | Users know they are working with AI (Article 11(1)), can see the evidence and always decide | Turn the model off and use rules only |
| Too little data on new tenders | High | Collect new notices daily, import tables, paste notices; state clearly that this is part of the market | Partner for official data |

Scanned pages sent to SmartReader are images, so personal data in them cannot yet be masked; the interface states this. Open-source libraries are listed with their licences; PyMuPDF is under AGPL, so a commercial release must buy a licence or replace it. ClauseBid only recommends; the user decides and is responsible for submission.

## References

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
12. [ThauSo, home page and pricing](https://thauso.vn/). Read on 24/12/2026.
13. [DauThau.info launches a new version of its bidding AI](https://dauthau.asia/news/savefile/tin-tuc/dauthau-info-hop-tac-luatvietnam-vn-ra-mat-ai-tu-van-dau-thau-phien-ban-moi-1696.html). DauThau.info, read through a summary only.
14. [Using AI to analyse and write bids](https://tringhiatech.vn/vi/cau-chuyen-chuyen-doi-so/ung-dung-ai-trong-phan-tich-va-viet-ho-so-du-thau-sr85). Trí Nghĩa.
15. [Implementation opinions on accelerating AI in bidding, Document 195 of 2026](https://www.gov.cn/zhengce/zhengceku/202602/content_7058164.htm). National Development and Reform Commission of China, in Chinese.
16. [South Korea builds an AI platform for public software procurement](https://www.ddaily.co.kr/page/view/2026052614231514644). Digital Daily, 26/05/2026, in Korean.
17. [AI-assisted supplier-side screening of tenders in Colombia](https://ceur-ws.org/Vol-4290/icaiw_waai_3.pdf). CEUR Workshop Proceedings 4290, 2026.
18. [Firm-level surveys on public procurement in Croatia, Poland and Romania](https://blogs.worldbank.org/en/governance/firm-level-surveys-can-inform-reform-efforts-promote-more-sme-participation-public). World Bank, survey of May to June 2021.
19. [Bidders that are listed companies](https://dauthau.asia/news/tin-tuc/nha-thau-la-cong-ty-niem-yet-tren-san-chung-khoan-1842.html). DauThau.info, read through a summary only.
20. [Law on Artificial Intelligence 134/2025/QH15](https://congbao.chinhphu.vn/van-ban/luat-so-134-2025-qh15-468694.htm). Official Gazette of the Government, in Vietnamese.
21. [Phù Mỹ inter-district road: do similar-contract rules limit bidders?](https://baodauthau.vn/goi-thau-duong-lien-huyen-phu-my-binh-dinh-hop-dong-tuong-tu-gioi-han-nha-thau-post165475.html) Bidding Newspaper, in Vietnamese.
