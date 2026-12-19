# FieldSync — Forward Deployed Engineer assessment

## Run
Python 3.10+ (no dependencies): `python app.py` from this directory. Open http://localhost:8000. Alternatively `docker compose up --build` with Docker installed.

Select a BDM from the header, open a priority outlet, add a beat date, check in, and complete five conversation notes plus reported collection/order and follow-up. Switch to management to inspect new visit records and territory coverage. SQLite persists new records locally. The original CSVs are unchanged.

## Assumptions
- Town-to-territory mapping uses case normalization and explicit aliases. Unmatched towns are not assigned by guessing.
- Missing billing rows are treated as zero for the six-month snapshot; inactivity means zero billing in the latest two months, independently of master status.
- Historical recency uses the latest parsed historical visit date, not today's date. New completed visits use actual UTC timestamps. Historical records are not trusted verification evidence.
- Priority is a transparent heuristic: 30% decline, 25% inactivity, 25% recency (60-day cap), 20% historical peak billing (₹50 lakh cap). These weights are not company policy.
- Five checklist prompts are proposed, with one type-specific prompt. Collection and order values are self-reported, not ledger entries.
- GPS proximity within 100m is weak evidence only. Missing GPS is explicitly flagged. The selected outlet code does not prove identity. No fabricated outlet QR credentials.

## Left out / next steps
Demo role switch is not authentication. No offline synchronization, ERP integration, real outstanding balance, optimized road routing, outlet-issued QR or owner confirmation. Next: confirm business rules with the company, pilot owner confirmation or rotating outlet-specific QR, add real authentication and audit trail, improve territory exceptions and offline support. Use HTTPS for mobile geolocation. No claim that conversation actually happened.

## Demo video outline (about five minutes)
0:00 problem and assumptions; 0:45 BDM priority list and billing; 1:45 beat planning; 2:15 check-in and GPS limitation; 3:00 checklist and outcomes; 4:00 manager review; 4:40 tradeoffs and next steps. Record your own walkthrough after testing.

## Final upgrade
The Today tab shows today's India-local beat, pending/completed planned outlets and open visits. Outlet details show previous/latest billing and percentage change (undefined baseline is labeled). Territory aliases now cover all 820 outlets. Manager demo workspace can issue an outlet-specific random code; provide it separately to the outlet owner for the BDM to enter. This is a prototype alternative to QR scanning, not real owner authentication. Matching codes and GPS accuracy are evaluated separately; wrong codes are flagged. Static codes can be copied, and demo roles are not secured. Do not deploy publicly with real data. The original QR proposal is not implemented as camera scanning. For a real pilot use authenticated issuance, rotating codes and owner consent.

## Tests
Run `python -m unittest test_app`. Automated HTTP workflow covers all 12 territories, planning, matching code and GPS, completion, manager visibility and mismatched code. Browser JavaScript syntax checked with Node. Physical mobile GPS, browser layout, Docker and clean-machine setup still require candidate testing. The test uses a temporary database; no test visits are included in the ZIP.
