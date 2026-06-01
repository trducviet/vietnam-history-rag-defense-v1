# CURRENT DATA QUALITY AUDIT

> **Audit Date:** 2026-05-17T03:36+07:00 | **Mode:** READ-ONLY

---

## 1. Total Docs by Type

| Type | Count | Index |
|------|-------|-------|
| **Events (runtime indexable)** | 427 | Event Index |
| — campaign | 99 | |
| — event | 114 | |
| — battle | 46 | |
| — institution_founding | 34 | |
| — treaty | 30 | |
| — conference | 24 | |
| — reform | 23 | |
| — program | 15 | |
| — process | 14 | |
| — law | 11 | |
| — election | 5 | |
| — uprising | 4 | |
| — leadership_change | 3 | |
| — crisis | 2 | |
| — policy | 2 | |
| — agreement_clause | 1 | |
| **Synthesis (runtime indexable)** | 101 | Synthesis Index |
| — person_profile | 32 | |
| — timeline_summary | 26 | |
| — comparison_note | 19 | |
| — treaty_explainer | 16 | |
| — period_overview | 8 | |
| **Sources** | 104 | Citation |
| **Entity Links** | 1,779 | Support |
| **Synthesis-Event Links** | 521 | Support |

---

## 2. Coverage by Period (Events)

| Period | Year Range | Event Count | % of Total | Density |
|--------|-----------|-------------|-----------|---------|
| French Conquest | 1858–1884 | ~43 | 10% | 1.6/year |
| Colonial Rule | 1885–1929 | ~37 | 9% | 0.8/year |
| **1930–1945** | **1930–1945** | **~34** | **8%** | **2.1/year** |
| Revolution & War | 1946–1954 | ~86 | 20% | 9.6/year |
| Vietnam War | 1955–1975 | ~107 | 25% | 5.1/year |
| Post-War | 1976–2000 | ~53 | 12% | 2.1/year |

**Year breakdown for 1930–1945:**
- 1930: 6 events (Đảng CSVN thành lập, Xô Viết Nghệ Tĩnh, etc.)
- 1931: 1 event
- 1932: 1 event
- 1935: 1 event
- 1936: 1 event
- 1940: 4 events (Khởi nghĩa Bắc Sơn, Nam Kỳ, etc.)
- 1941: 3 events (Việt Minh thành lập, etc.)
- 1944: 1 event
- 1945: 17 events (CMT8, Tuyên ngôn Độc lập, etc.)
- **Total 1930–1945:** 35 events

---

## 3. Quality Issues

### Documents Missing source_ids (No Citation)
- **Count:** 258 / 427 events (60.4%)
- **Correlation:** All 258 are `verification_status: "unverified"`
- **Impact:** These events cannot produce citations with source provenance
- **Mitigation:** System shows "unverified" confidence; answer verifier flags low confidence

### Verification Status Distribution
| Status | Count | % |
|--------|-------|---|
| verified | 77 | 18% |
| reviewed | 92 | 22% |
| unverified | 258 | 60% |

### Documents with Missing Fields
| Check | Count | Risk |
|-------|-------|------|
| Missing title | 0 | ✅ None |
| Weak summary (<20 chars) | 0 | ✅ None |
| Missing text_for_embedding | 0 | ✅ None |
| Non-canonical in runtime | 0 | ✅ None |
| Duplicate titles | 0 | ✅ None |

### Source URL Quality
- All 104 sources have URLs
- Source types: encyclopedia_article, biography_article, official_timeline, museum_article, etc.
- Reliability: mostly "high" (Britannica, Bảo tàng LSQG, etc.)

---

## 4. Existing Data Overlap with 1930–1945 Period

### Events Already Present (year 1930–1945)

The corpus currently has **35 events** in this period. Key topics already covered:

| Year | Key Events Present |
|------|-------------------|
| 1930 | ✅ Đảng CSVN thành lập (EVT_0107), Xô Viết Nghệ Tĩnh (EVT_0109+), HNTW lần thứ nhất |
| 1940 | ✅ Khởi nghĩa Bắc Sơn, Khởi nghĩa Nam Kỳ, Nhật vào Đông Dương |
| 1941 | ✅ Việt Minh thành lập (EVT_0120), HNTW lần thứ 8 |
| 1944 | ✅ Đội Việt Nam tuyên truyền giải phóng quân |
| 1945 | ✅ CMT8 (EVT_0127+), Tuyên ngôn Độc lập, Nạn đói 1945, Nhật đảo chính Pháp |

### Topics Already in Synthesis
- Period overview 1885–1941 covers Cần Vương, Xô Viết Nghệ Tĩnh, Nguyễn Ái Quốc
- Period overview 1944–1946 covers CMT8, VNDCCH thành lập
- Person profiles: Hồ Chí Minh, Võ Nguyên Giáp, Trường Chinh, etc.
- Timeline summaries covering this period

### Topics NOT Yet in Data (Potential Gaps for DATA_PACK_1930_1945)
- ⚠️ Chi tiết về HNTW 6, 7 (1939–1940)
- ⚠️ Phong trào dân chủ 1936–1939
- ⚠️ Chi tiết Nhật chiếm Đông Dương lần 2
- ⚠️ Phong trào Đông Dương Đại hội
- ⚠️ Chi tiết nạn đói 1945 (nguyên nhân, quy mô)
- ⚠️ Chính phủ Trần Trọng Kim
- ⚠️ Chi tiết các cuộc khởi nghĩa lẻ 1930–1931

### Topics Present in Other Periods (Potential Overlap)
- ✅ Điện Biên Phủ (EVT_0209, year=1954) — NOT in 1930–1945
- ✅ Genève (EVT_0211, year=1954) — NOT in 1930–1945
- ✅ Paris (EVT_0337, year=1973) — NOT in 1930–1945
- ✅ Chiến dịch HCM (EVT_0354+, year=1975) — NOT in 1930–1945

---

## 5. Duplicate Risk Assessment

### Within Current Data
- **Title duplicates:** 0 — No exact title duplicates
- **Near-duplicate risk:** LOW — canonical enforcement prevents duplicates in runtime index
- **Cross-file consistency:** events_indexable has 427 records, full corpus has 434 (7 non-canonical filtered out)

### When Adding DATA_PACK_1930_1945
- **High overlap risk for:** Đảng CSVN thành lập (1930), Xô Viết Nghệ Tĩnh (1930), Việt Minh (1941), CMT8 (1945)
- **Dedup strategy needed:** Match by title + year + doc_type
- **Recommended:** Use pack_id/origin field to track data pack provenance

---

## 6. Metadata Leak Risk

- **text_for_embedding** contains structured blocks like [TIÊU ĐỀ], [LOẠI], [THỜI GIAN]
- **Mitigation:** answer-cleaner.ts strips these before output
- **Remaining risk:** LOW after Patch 9B/9G hardening
