# BidProof

*An AI assistant that helps companies find the right tenders and avoid disqualification over paperwork errors*

| Field | Content |
| --- | --- |
| Competition | VNPT AI Hackathon, Track 1, Topic 06 |
| Author | Nguyễn Văn Linh |
| Date | 24/12/2026 |
| Contact | nguyenvanlinh1710.it@gmail.com |

## 1. Overview

In Quảng Trị, a bidder offered VND 11.8 billion less than the winner of a VND 115 billion tender and was still disqualified, because the amount in its bid bond did not match in figures and in words [1]. In Vĩnh Long, a joint venture was removed from a VND 90.22 billion tender because two words, “hoặc không” (“or fails to”), were missing from its bid bond [2]. Both were stopped by a line of text, not by price.

BidProof is an AI assistant for companies with only one or two people preparing bids. Users drop in the bidding documents and their own bid; the assistant reads, compares, drafts the papers that need to go out, and stops only where a person must decide. Every finding opens at the exact line in the source document.

![Six key features](figures/highlights-en.svg)

*Figure 1. Six key features. Bars in the first tile are illustrative; other figures come from the product*

Results measured on 24/12/2026, before connecting any VNPT service (method in Section 6):

<!-- kpi -->
| No. | Meaning | No. | Meaning |
| --- | --- | --- | --- |
| 66/100 | trials where the tender a bidder actually entered ranked in the top 10 of 60; random choice gives 17 | 70/71 | requirements read correctly in 7 real bidding documents, 845 pages, with no false warnings |
| 64/74 | real errors detected, taken from cases reported by the Bidding Newspaper (Báo Đấu thầu) | 112/116 | test bid bonds missing one word such as “or” or “not” flagged as errors; the other 4 passed to a person |

## 2. Problem and context

*Who is affected.* Small and medium-sized companies bidding for construction, goods and services, where the person preparing bids usually has other duties. Topic 06 asks how to help them reach more opportunities without a matching increase in resources. There are three bottlenecks, each backed by public data.

*Table 1. Three bottlenecks and the evidence*

| Bottleneck | Evidence |
| --- | --- |
| Missing suitable tenders | 548,789 tenders were published in 2025; 51.56% had only one bidder [3]. A VCCI and UNDP survey lists invitations that are not widely published among the common difficulties [4] |
| Long documents, short deadlines | Too little time to prepare is also among the difficulties companies report most often [4]. One real document runs to 171 pages, of which only 34 are specific to the tender [5] |
| Disqualification over paperwork | The Bidding Newspaper calls faulty bid security the most common group of errors [6]; an incorrect bid bond cannot be corrected after bid closing |

*Table 2. Four bidders rejected over a bid bond*

| Tender | Error | What was lost |
| --- | --- | --- |
| VND 115 billion, Quảng Trị [1] | Amount in figures and in words did not match | Its price was VND 11.8 billion below the winning bid |
| VND 90.22 billion, Vĩnh Long [2] | Undertaking 4 was missing the words “or fails to” | Rejected at the validity check |
| VND 12.68 billion, Phú Thọ [7] | The final sentence, an unconditional promise to pay, was missing | It offered VND 11.863 billion against a winning price of 11.995 billion |
| VND 108.256 billion, Quảng Ninh [8] | Wording on the obligation to pay was missing | The bidder admitted it had not rechecked the bank's letter; the tender was cancelled |

*What practitioners say.* In the Phú Thọ case, Lê Văn Trọng, Director of Cao ốc Việt JSC, said the bank had left out the last line of the form while typing [7]. Many bidders acknowledge that the wording depends on the bank, which sometimes still uses a generic or outdated form [2]. Dr Nguyễn Việt Hùng, former head of the Public Procurement Agency, said of errors made at submission: “These are all errors that can be ruled out entirely if companies set up strict document control before submitting” (translated) [9]. Small companies lack exactly that: a second reader.

*Why now.* In little more than two months the bid bond form was amended twice, by Circular 134/2026 from 09/09 and Circular 168/2026 from 14/11 [10] [11]. The new Law on Bidding takes effect on 01/03/2027. A form that was right last month may already be outdated for a tender issued this month.

*Not yet validated.* The evidence above consists of published statements and data. The author has not interviewed bidders directly; this is the first task in the plan in Section 7.

## 3. Current solutions and the gap

*Table 3. Comparison with current options, based on public information read up to 24/12/2026*

| Feature | Manual work | General chatbot | ThauSo [12] | BidProof |
| --- | --- | --- | --- | --- |
| Finding open tenders | Filter on the national system | No | Filter by field, area, price; updated every 30 minutes | Ranked by contracts already completed, with reasons |
| Summary and Q&A | Read it yourself | Yes, may misquote | Yes, with a confidence level | Yes, quotes matched to the source page |
| Bid review | By eye | Unreliable | Yes, against the tender's requirements | Yes, including a word-by-word check of the bid bond |
| Running the whole chain of tasks | Do it yourself | One at a time | User chooses each task | The assistant links the steps, rechecks, hands over |
| Forms and law by issue date | Depends on experience | No | Finds expired legal bases; choice by date not mentioned | Yes |
| Separating tender-specific text from forms | No | No | Not mentioned | Yes, against 38 forms |
| Published accuracy | No | No | Not mentioned | Yes, with test code |

ThauSo is stronger in tender data; DauThau.info is strong in search and legal Q&A [13]; Trí Nghĩa supports bid writing [14]. BidProof does not compete on the number of tender notices but on the reliability of the last step, where a small error loses the whole tender.

*Where the world is heading.* China's national guidance on AI in bidding includes suggesting suitable tenders to bidders and letting them check their own bids before submission [15]. South Korea is spending KRW 1.78 billion on an AI platform that helps public agencies prepare requests for proposals [16]. A 2026 study of an AI assistant for bidders notes that most research still serves the buying side [17]. In Croatia and Romania, the effort of preparing a bid is the leading administrative obstacle before a public contract is signed, cited by 44% and 55% of companies surveyed [18].

*The gap:* buyers are getting more and more help from AI while small bidders still check everything by eye. BidProof stands on the bidder's side.

## 4. Goals and success criteria

*Table 4. Targets for the MVP submission on 02/01/2027*

| Measure | Today | Target | How it is measured |
| --- | --- | --- | --- |
| Correct tender in the top 10 | 66/100 | 70/100 or more | Backtest on real awards |
| Violations in bidding documents detected | 17/32 sentences | 70% or more | 60 new clauses, with and without the model |
| Warnings that are correct | 17/17 sentences | 85% or more | Same 60 clauses |
| Requirements read correctly | 70/71, on documents used in development | 90% or more | 3 documents never used before |
| Time to review one document | Not measured | At least 30% less | 3 to 5 bid staff, with and without BidProof |

*Expected impact.* For a 171-page document, at 2 minutes of careful reading per page, reading 34 pages instead of 171 cuts the time from about 5.7 hours to 1.1 hours. A company entering 20 tenders a year saves about 90 hours of reading. Two minutes and 20 tenders are assumptions, to be replaced by measured figures during the trial.

## 5. Solution

### 5.1 The assistant does the legwork, people keep the decisions

![The Assistant's working loop](figures/agent-loop-en.svg)

*Figure 2. The Assistant's working loop*

The assistant takes files or a one-line request, plans the work, calls the right tools and then checks its own output: quotes are read again in the source file, and a bid bond it drafts must pass the same check used for the bank's letter. If the documents change along the way, it reads them again and redoes the affected steps. The result is not a long report but a short list of decisions for a person, ordered by urgency.

![Decisions to make](figures/screen-agent-tasks.png) ![Steps completed](figures/screen-agent-steps.png)

*Figure 3. After dropping in three files. Left: decisions for a person. Right: completed steps (sample data)*

*Four built-in limits.* The assistant never submits a bid, sends a letter, approves or deletes anything for the user. Each run is capped at 14 steps and 90 seconds. The language model may only propose the order of work and cannot create new tools. Text hidden in a document to steer the AI is blocked before it reaches the model.

### 5.2 What users do with BidProof

![Feature map](figures/feature-map-en.svg)

*Figure 4. Features across the three steps of a tender*

*Step 1. Find and choose.* The company enters its profile once. BidProof ranks open tenders on three grounds: work similar to completed contracts, locations already served, and a manageable size. Tenders far beyond its capacity are pushed down; missing information is marked unknown.

![Tender finder](figures/screen-find.png)

*Figure 5. Two of 64 real tenders for a sample company: one to open first, one beyond its capacity*

*Step 2. Read and clarify.* Users see the text specific to the tender, which requirements are met or missing, what the buyer has just changed, and what to ask before the clarification deadline.

![Clause review](figures/screen-review.png)

> (1) Issue found. (2) Verbatim quote with page number. (3) Legal basis in force on the issue date. (4) Drafted question. (5) The user decides whether to ask. (6) The same line highlighted on the source page.

*Figure 6. Clause review: the document cites a bond form that has been amended (sample data)*

*Step 3. Prepare and submit.* BidProof fills in the bid bond and power of attorney forms, then checks the whole bid. The bond is compared word by word with the form in force. Each error comes with the correct wording and a ready letter asking the bank to reissue, while there is still time.

![Bid check](figures/screen-bid-check.png)

> (1) Overall verdict. (2) The two missing words, shown inside the official sentence. (3) What to ask the bank. (4) The exact place in the letter.

*Figure 7. Bid bond check, recreating the error in the VND 90.22 billion tender in Vĩnh Long (sample data)*

### 5.3 Why AI is needed

Written rules only recognise wording they already know. For example, a rule recognises “a contract terminated early means failure” but misses “if just one contract was liquidated ahead of time, the bid is rejected at once”, although both mean the same. Before choosing a large language model, the author measured four options that run locally on 32 violating and 32 valid sentences.

*Table 5. Options for clause review*

| Option | Result | Comment |
| --- | --- | --- |
| Written rules | Detected 17/32, wrong on 0/32 | Fast, explainable, miss other ways of saying the same thing |
| Small embedding model (multilingual-e5-small) | Ranked 58% of pairs correctly; guessing gives 50% | Finds related passages, cannot tell a ban from a permission |
| Inference model (mDeBERTa, 339 MB) | Detected 2/32, wrong on 1/32 | Recognises almost no violations |
| Small language model (Qwen3 0.6B) | Detected 19/32, wrong on 21/32 | Too many false warnings to be usable |
| VNPT large language model | Not measured, awaiting access keys | Expected to understand new wording; its output must pass the verification gate |

Small models are not enough, and AI alone is not reliable enough. Rules therefore keep the certain part, the large language model proposes what the rules miss, and the verification gate removes findings without evidence.

### 5.4 Architecture and technology

![Architecture](figures/architecture-en.svg)

*Figure 8. Five technology layers. The bold frame marks the verification layer built by BidProof*

*Data flow.* A document is converted to text with page numbers, split into clauses, and compared with the law in force on the issue date. Personal data is masked before anything is sent to AI. AI output returns to the verification layer before it reaches the user.

*Table 6. Techniques used for each task*

| Task | Technique | When a VNPT service is unavailable |
| --- | --- | --- |
| Coordinating the work | A loop of planning, tool use and self-checking; the language model proposes the order | Uses the default order |
| Finding tenders | VNPT Embedding for meaning, BM25 for words, plus location and size | multilingual-e5-small running locally (MIT licence) |
| Reading files | PyMuPDF, python-docx, openpyxl; SmartReader for scans and photos | Marked as unchecked; the user types the text next to the image |
| Quick read | Matching 6-syllable sequences against 38 forms from Circulars 79/2025 and 134/2026 | Not affected |
| Asking the document | RAG (find relevant passages, then answer): BM25 and Embedding retrieve, the language model or SmartBot answers; SmartVoice listens and speaks | Quotes the retrieved passages verbatim |
| Clause review | 8 checks written as rules; the language model proposes more | Rules only |
| Checking papers and prices | Word-by-word comparison with Forms 04A and 04B; amounts, dates and ratios; arithmetic correction rules in Decree 214/2025 | Not affected |

![Verification gate](figures/gate-en.svg)

*Figure 9. The verification gate: a suspected issue must pass these stages before it becomes a warning*

Stage 1 uses no AI, and a “Confirmed” finding made by a rule only needs this stage. Stages 2 and 3 need language models; stage 3 needs three models and only two are configured, so it is not yet active.

*Table 7. The eight checks and their basis in Decree 214/2025*

| Sign in the bidding documents | Legal basis |
| --- | --- |
| Similar contracts limited to one locality | Article 26(2): no conditions that restrict participation by bidders |
| Equipment must be owned by the bidder | Article 26(2) |
| Certificates tied to a location or a contract in progress | Article 26(2) |
| Rejecting bidders over any terminated contract | Article 26(2) |
| Demanding special letters from a manufacturer or a buyer | Article 26(2) |
| Naming a brand without “or equivalent” | Article 26(9) |
| Requiring a manufacturer's sales licence or authorisation | Article 26(12) |
| Scoring bidding reputation in the technical part | Article 20(2) |

Five checks rely on the general provision in Article 26(2), so they are shown only as points worth asking about, not as a ruling that the buyer broke the law. Decree 349/2026 did not amend either article. No bidding expert has reviewed the eight checks yet.

*What is new* is the combination, not a new algorithm: the assistant acts on its own but has to prove its work, and every tender is judged by the form and the law of its issue date. The server is written in Python (FastAPI) with a web interface, and a Docker file is included for deployment on VNPT Cloud.

## 6. Evidence of feasibility

*Table 8. Results on 24/12/2026, before connecting VNPT services*

| Test | Result |
| --- | --- |
| Tender finder, 100 cases of a bidder returning | Correct tender in the top 10: 66 times. Words only: 41. Meaning only: 39. Random: 17 |
| 7 real bidding documents, 845 pages | 70/71 requirements read correctly, 1 clause worth asking about, no false warnings |
| Real errors reported by the press, held-out set | 64/74 detected |
| Questions on real documents | 22/22 answered correctly; 28/28 questions with no answer in the document correctly declined |
| 116 bid bonds missing one of five key Vietnamese words for “or”, “not”, “refuse” and “must” | 112 flagged as errors, 4 passed to a person, none missed |
| 1,042 bid bonds missing any one word | 786 flagged as errors, 162 passed to a person, 94 not flagged because the word was minor or part of a name |
| 48 bid bonds worded differently but complete | No false warnings |
| Assistant on the 7 real documents | 6 to 7 steps, 3 to 5 files drafted, 2 to 7 decisions left for a person; about 1 second after reading |
| Reading speed | 845 pages in 12 seconds on a laptop |

![Before and after](figures/results-en.svg)

*Figure 10. First and current versions on real data*

*How the finder was tested.* In each trial the system only knows the tenders a bidder had entered before, then ranks 60 tenders published around that time. Location and size contribute most; comparing meaning moves the correct tender higher within the top group.

*Held-out set.* The rules were written from 91 errors in 14 articles. They were then measured on 74 errors in 12 other articles not seen while writing the rules; the errors were identified by the newspaper, not by the author. The first version scored 0/74 because these checks did not exist yet.

*Available now:* the full flow from finding tenders to checking bids in a web interface, with 349 automated tests passing. *Not yet available:* results with live VNPT services (the connection is written and has only been tested against a simulated server), figures for scans and handwriting, and trials with bid staff.

*Limits.* The seven real documents were also used to improve the reader, so new documents may give lower results. The test bid bonds contain errors generated systematically from the official form, not letters from real banks. Clause review currently finds about half of the violations in the test sentences because it uses rules only.

## 7. MVP scope and plan

*One main flow for Round 2:* find tenders that fit the company, read the requirements in the bidding documents, and check the bid bond before submission, linked by the assistant into a single action. This flow already runs; Round 2 focuses on connecting live VNPT services, measuring again, and letting bid staff try it.

*Table 9. MVP scope*

| Must have | Nice to have | Out of scope |
| --- | --- | --- |
| Coordinating assistant; finding and ranking tenders; reading requirements and comparing capacity; clause review with AI; bid bond check; quotes that open at the source | Voice questions; multi-tender plan; competitor lookup | Submitting bids for the user; ruling that a signature or seal is genuine; replacing legal advice |

![Plan](figures/plan-en.svg)

*Figure 11. Plan from proposal submission to the MVP deadline*

*Decision point on the evening of 30/12.* If the model detects more than 17/32 and at least 85% of its warnings are correct, it is enabled in the main flow. Otherwise it only suggests passages to read, and warnings come from the rules. The days from 03/01 to 07/01/2027 are for the final round: fixes from feedback, rehearsal, and an offline backup.

## 8. Market and business model

*Table 10. Market size, annualised revenue*

| Layer | Calculation | Value |
| --- | --- | --- |
| Total market (TAM) | About 225,000 bidders [19] × VND 299,000 × 12 months | VND 807 billion |
| Serviceable market (SAM) | Assumes 10% bid regularly and would pay: 22,500 bidders | VND 81 billion |
| Target at the end of year one (SOM) | 300 paying customers, about 1.3% of the SAM; annualised as if all 300 paid for 12 months | VND 1.1 billion |

*Cross-check by number of bids.* About 163,300 tenders in 2025 were not direct appointments [3]. Assuming the shares of tenders with one, two and three or more bidders (51.56%, 20.91%, 27.53%) apply to this group, the number of bids is at least 163,300 × (0.5156 × 1 + 0.2091 × 2 + 0.2753 × 3) ≈ 287,000. At VND 200,000 to 500,000 per bid this gives VND 57 to 144 billion, the same order as the SAM.

*Table 11. Planned pricing*

| Plan | Monthly price | Includes |
| --- | --- | --- |
| Free | VND 0 | Tender finder, 3 bid bond checks |
| Basic | VND 299,000 | Assistant; 100 bid checks; review of 10 bidding documents |
| Business | VND 999,000 | Several users, multi-tender plan, installation on a private server |

Prices sit within the range ThauSo currently charges, VND 199,000 to 1,499,000 [12]. BidProof does not charge by win rate or number of warnings, so it gains nothing from raising more of them. The AI cost per document will be measured in Round 2, with a target below 20% of the price.

*First ten customers.* The data contains 76 bidders that entered two or more tenders, mostly in construction. BidProof will contact this group and the 3 to 5 bidders to be interviewed, offering a free check of one real bid bond. The 60-day target is 10 trial users and 3 paying customers.

*Growth channels.* Bundling with digital signatures and e-invoices through VNPT's provincial offices, which serve the same business customers; contractor associations; and a weekly analysis of common bid errors to attract free users.

## 9. Data, risks and legal matters

*Table 12. Data and rights of use*

| Data | Source | Rights and handling |
| --- | --- | --- |
| Open tenders | 64 tenders from the Bidding Newspaper; users import an Excel table or paste a notice | Only facts and links are kept. No automated collection from the national e-procurement system because its search is protected by a captcha; a direct connection needs support from the authority or VNPT |
| Bidding documents, award results | 7 public documents; 292 awards from the press | A source link is kept for every item |
| Legal texts | 16 texts, 5 of them in full | Public documents of the State |
| Company files | Uploaded by users | Stay on their computer or server and can be deleted. The MVP serves one company per installation; a shared version must separate each customer's data before it goes on sale |

*Table 13. Main risks and responses*

| Risk | Level | Mitigation | Plan B |
| --- | --- | --- | --- |
| AI invents or misquotes | High | Quotes must match verbatim; numbers in an answer must appear in the quote | Drop the finding and show only the source passage |
| Documents carry instructions to steer the AI | Medium | Sentences aimed at the AI are found and blocked before sending; the model cannot submit, send or delete | Use rules only for that file |
| The model does not find more | Medium | Measure with and without the model on the same sentences | Focus on finding tenders and checking papers |
| Personal data leaks (Law 91/2025, Decree 356/2025) | Medium | Names, ID numbers, phones and accounts are masked before text is sent to AI | Run fully on the local machine with external services off |
| Regulations change or a rule misreads the law | High | Rules carry effective dates and lock when a text changes; experts are invited to review them | Pass to a person until updated |
| Users trust the result blindly | Medium | The wording is “no error found within the checks”, never “valid”; signatures and seals go to a person | Require confirmation before export |
| Too little data on new tenders | High | Import tables, paste notices; state clearly that this is part of the market | Partner for official data |

Scanned pages sent to SmartReader are images, so personal data in them cannot yet be masked; the interface states this. Open-source libraries are listed with their licences; PyMuPDF is under AGPL, so a commercial release must buy a licence or replace it. BidProof only recommends; the user decides and is responsible for submission.

## References

1. [VND 115 billion tender in Diên Sanh commune, Quảng Trị](https://baodauthau.vn/goi-thau-115-ty-tai-ban-qlda-dtxd-xa-dien-sanh-quang-tri-bao-lanh-sai-mot-ly-truot-ca-goi-thau-post211385.html). Bidding Newspaper, in Vietnamese.
2. [Tripped up by the bid bond: small error, large consequence](https://baodauthau.vn/say-chan-vi-bao-lanh-du-thau-loi-nho-hau-qua-lon-post190853.html). Bidding Newspaper, in Vietnamese.
3. [State management of e-procurement: challenges and opportunities](https://www.quanlynhanuoc.vn/2026/12/01/quan-ly-nha-nuoc-ve-dau-thau-qua-mang-thach-thuc-va-co-hoi-trong-boi-canh-chinh-quyen-dia-phuong-hai-cap-tai-viet-nam/). State Management Review, 01/12/2026.
4. [Improving the legal framework for companies in local public procurement](https://baochinhphu.vn/hoan-thien-khung-phap-ly-de-dn-tham-gia-dau-thau-cong-tai-dia-phuong-102220616114721406.htm). VCCI and UNDP survey, Government News, 16/06/2022, in Vietnamese.
5. [E-bidding documents for a software licence tender](https://www.vista.gov.vn/vn-uploads/dau-thau/2025_07/e-hsmt-ban-quyen-pm.pdf). vista.gov.vn, 07/2025.
6. [Disqualified over basic errors: how professional are bidders?](https://baodauthau.vn/bi-loai-vi-mac-loi-so-dang-tinh-chuyen-nghiep-cua-nha-thau-o-dau-post202856.html) Bidding Newspaper, in Vietnamese.
7. [Bidder rejected over the guarantor bank's omission, National Road 2D, Phú Thọ](https://baodauthau.vn/goi-thau-sua-chua-tuyen-quoc-lo-2d-tai-phu-tho-nha-thau-bi-loai-vi-thieu-sot-cua-ngan-hang-bao-lanh-post177638.html). Bidding Newspaper, in Vietnamese.
8. [All the ways to lose a tender through carelessness](https://baodauthau.vn/muon-kieu-truot-thau-vi-so-suat-post183097.html). Bidding Newspaper, in Vietnamese.
9. [Improving the chance of winning: the right diagnosis, the right strategy](https://baodauthau.vn/toi-uu-hoa-co-hoi-trung-thau-bat-dung-benh-chon-dung-chien-luoc-post203303.html). Interview with Dr Nguyễn Việt Hùng, Bidding Newspaper, in Vietnamese.
10. [Circular 134/2026/TT-BTC: some tenders have not adopted the new rules](https://baodauthau.vn/thong-tu-1342026tt-btc-mot-so-goi-thau-chua-cap-nhat-quy-dinh-moi-post209324.html). Bidding Newspaper, in Vietnamese.
11. [Circular 168/2026/TT-BTC, Article 7(5)](https://mcdn.thuvienphapluat.vn/uploads/tintuc/2026/11/18/Th%C3%B4ng-t%C6%B0-168-2026-TT-BTC.pdf). Ministry of Finance, in Vietnamese.
12. [ThauSo, home page and pricing](https://thauso.vn/). Read on 24/12/2026.
13. [DauThau.info launches a new version of its bidding AI](https://dauthau.asia/news/savefile/tin-tuc/dauthau-info-hop-tac-luatvietnam-vn-ra-mat-ai-tu-van-dau-thau-phien-ban-moi-1696.html). DauThau.info, read through a summary only.
14. [Using AI to analyse and write bids](https://tringhiatech.vn/vi/cau-chuyen-chuyen-doi-so/ung-dung-ai-trong-phan-tich-va-viet-ho-so-du-thau-sr85). Trí Nghĩa.
15. [Implementation opinions on accelerating AI in bidding, Document 195 of 2026](https://www.gov.cn/zhengce/zhengceku/202602/content_7058164.htm). National Development and Reform Commission of China, in Chinese.
16. [South Korea builds an AI platform for public software procurement](https://www.ddaily.co.kr/page/view/2026052614231514644). Digital Daily, 26/05/2026, in Korean.
17. [AI-assisted supplier-side screening of tenders in Colombia](https://ceur-ws.org/Vol-4290/icaiw_waai_3.pdf). CEUR Workshop Proceedings 4290, 2026.
18. [Firm-level surveys on public procurement in Croatia, Poland and Romania](https://blogs.worldbank.org/en/governance/firm-level-surveys-can-inform-reform-efforts-promote-more-sme-participation-public). World Bank, survey of May to June 2021.
19. [Bidders that are listed companies](https://dauthau.asia/news/tin-tuc/nha-thau-la-cong-ty-niem-yet-tren-san-chung-khoan-1842.html). DauThau.info, read through a summary only.
