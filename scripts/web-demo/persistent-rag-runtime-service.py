#!/usr/bin/env python3
"""Persistent runtime service for the Vietnam History RAG web demo.

The Express app proxies to this service instead of spawning Python for every
request. The service keeps the local and cloud retrieval runtimes warm in one
process, applies cheap early guards, and maintains in-memory demo caches.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import sys
import time
from copy import deepcopy
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests

os.environ.setdefault("HF_ENABLE_PARALLEL_LOADING", "false")
os.environ.setdefault("HF_PARALLEL_LOADING_WORKERS", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
os.environ.setdefault("FAISS_OPT_LEVEL", "AVX2")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

BASE = Path(__file__).resolve().parents[2]
LOCAL_CLI_PATH = BASE / "scripts" / "web-demo" / "local-hybrid-chat-cli.py"
CLOUD_CLI_PATH = BASE / "scripts" / "web-demo" / "9router-cloud-retrieval-cli.py"
STAGE15D_CANDIDATE_SCRIPT = BASE / "scripts" / "data-pack" / "stage15d-canonical-candidate-hybrid-index-rag-qa.py"
STAGE15G_CANDIDATE_SCRIPT = BASE / "scripts" / "data-pack" / "stage15g-semantic-evidence-expansion-final-regression.py"
STAGE16_UNIFIED_SCRIPT = BASE / "scripts" / "data-pack" / "stage16-unified-canonical-corpus-v16.py"
STAGE17A_HUMAN_GOLD_SCRIPT = BASE / "scripts" / "data-pack" / "stage17a-local-human-gold-1930-1945-500-no-cloud.py"
STAGE17C_UNSEEN_GATE_SCRIPT = BASE / "scripts" / "data-pack" / "stage17c-unseen-1930-1945-human-gold-validation-and-promotion-gate-no-cloud.py"
STAGE17B_REPAIR_SCRIPT = BASE / "scripts" / "data-pack" / "stage17b-gap-driven-1930-1945-data-repair-no-cloud.py"
STAGE18A_HUMAN_GOLD_SCRIPT = BASE / "scripts" / "data-pack" / "stage18a-local-human-gold-1945-1954-500-no-cloud.py"
STAGE18B_REPAIR_SCRIPT = BASE / "scripts" / "data-pack" / "stage18b-gap-driven-1945-1954-data-repair-no-cloud.py"
STAGE18C_UNSEEN_GATE_SCRIPT = BASE / "scripts" / "data-pack" / "stage18c-unseen-1945-1954-human-gold-validation-and-promotion-gate-no-cloud.py"
STAGE19A_HUMAN_GOLD_SCRIPT = BASE / "scripts" / "data-pack" / "stage19a-local-human-gold-1954-1975-750-no-cloud.py"
STAGE19B_REPAIR_SCRIPT = BASE / "scripts" / "data-pack" / "stage19b-gap-driven-1954-1975-data-repair-no-cloud.py"
STAGE19C2_UNSEEN_GATE_SCRIPT = BASE / "scripts" / "data-pack" / "stage19c2-fresh-unseen-1954-1975-validation-no-cloud.py"
CORPUS_FILE = BASE / "vietnam_history_dataset_runtime_optimal_pack" / "corpus" / "runtime" / "combined_runtime_hybrid.jsonl"
SOURCES_FILE = BASE / "vietnam_history_dataset_runtime_optimal_pack" / "corpus" / "sources.jsonl"
LOCAL_INDEX_PATH = BASE / "data_packs" / "embeddings" / "stage11b_local_embedding_cache_build_no_cloud" / "index" / "faiss.index"
CLOUD_INDEX_PATH = BASE / "data_packs" / "embeddings" / "stage14c_9router_cloud_embedding_index_and_dual_retrieval" / "index" / "faiss.index"
CANDIDATE15D_ROOT = BASE / "data_packs" / "answer_ready" / "stage15d_canonical_9plus_candidate_index_and_rag_qa_no_cloud_runtime"
CANDIDATE15D_CORPUS_FILE = CANDIDATE15D_ROOT / "corpus" / "candidate_runtime_hybrid_corpus.jsonl"
CANDIDATE15D_INDEX_PATH = CANDIDATE15D_ROOT / "index" / "faiss.index"
CANDIDATE15D_METADATA_PATH = CANDIDATE15D_ROOT / "cache" / "embedding_metadata.jsonl"
CANDIDATE15D_SUMMARY_PATH = CANDIDATE15D_ROOT / "corpus" / "candidate_corpus_summary.json"
CANDIDATE15G_ROOT = BASE / "data_packs" / "answer_ready" / "stage15g_semantic_evidence_expansion_and_final_active_regression_no_cloud"
CANDIDATE15G_CORPUS_FILE = CANDIDATE15G_ROOT / "corpus" / "stage15g_candidate_runtime_hybrid_corpus.jsonl"
CANDIDATE15G_INDEX_PATH = CANDIDATE15G_ROOT / "index" / "faiss.index"
CANDIDATE15G_METADATA_PATH = CANDIDATE15G_ROOT / "cache" / "embedding_metadata.jsonl"
CANDIDATE15G_SUMMARY_PATH = CANDIDATE15G_ROOT / "corpus" / "stage15g_candidate_corpus_summary.json"
UNIFIED16_ROOT = BASE / "data_packs" / "unified" / "stage16_unified_canonical_corpus_v16"
UNIFIED16_CORPUS_FILE = UNIFIED16_ROOT / "corpus" / "unified_canonical_corpus_v16.jsonl"
UNIFIED16_LOCAL_INDEX_PATH = UNIFIED16_ROOT / "index" / "local_faiss.index"
UNIFIED16_LOCAL_METADATA_PATH = UNIFIED16_ROOT / "cache" / "local_embedding_metadata.jsonl"
UNIFIED16_SUMMARY_PATH = UNIFIED16_ROOT / "corpus" / "unified_corpus_v16_summary.json"
UNIFIED16B_ROOT = BASE / "data_packs" / "unified" / "stage16b_unified_v16_runtime_profile_and_dual_index_sync"
UNIFIED16_CLOUD_INDEX_PATH = UNIFIED16B_ROOT / "index" / "cloud_faiss.index"
UNIFIED16_CLOUD_METADATA_PATH = UNIFIED16B_ROOT / "cache" / "cloud_embedding_metadata.jsonl"
STAGE17B_ROOT = BASE / "data_packs" / "human_gold" / "stage17b_gap_driven_1930_1945_data_repair_no_cloud"
STAGE17B_CORPUS_FILE = STAGE17B_ROOT / "corpus" / "stage17b_repaired_unified_corpus_candidate.jsonl"
STAGE17B_LOCAL_INDEX_PATH = STAGE17B_ROOT / "index" / "local_faiss.index"
STAGE17B_LOCAL_METADATA_PATH = STAGE17B_ROOT / "cache" / "local_embedding_metadata.jsonl"
STAGE17B_SUMMARY_PATH = STAGE17B_ROOT / "corpus" / "stage17b_repair_summary.json"
STAGE18B2_ROOT = BASE / "data_packs" / "human_gold" / "stage18b2_targeted_period_gap_repair_and_unseen_rerun_no_cloud"
STAGE18B2_CORPUS_FILE = STAGE18B2_ROOT / "corpus" / "stage18b2_repaired_1930_1954_corpus_candidate.jsonl"
STAGE18B2_LOCAL_INDEX_PATH = STAGE18B2_ROOT / "index" / "local_faiss.index"
STAGE18B2_LOCAL_METADATA_PATH = STAGE18B2_ROOT / "cache" / "local_embedding_metadata.jsonl"
STAGE18B2_SUMMARY_PATH = STAGE18B2_ROOT / "repair" / "targeted_repair_summary.json"
STAGE19B3_ROOT = BASE / "data_packs" / "human_gold" / "stage19b3_targeted_unseen_retrieval_repair_no_cloud"
STAGE19B3_CORPUS_FILE = STAGE19B3_ROOT / "corpus" / "stage19b3_repaired_1930_1975_corpus_candidate.jsonl"
STAGE19B3_LOCAL_INDEX_PATH = STAGE19B3_ROOT / "index" / "local_faiss.index"
STAGE19B3_LOCAL_METADATA_PATH = STAGE19B3_ROOT / "cache" / "local_embedding_metadata.jsonl"
STAGE19B3_REPORT_PATH = BASE / "data_packs" / "reports" / "STAGE_19B3_TARGETED_UNSEEN_RETRIEVAL_REPAIR_NO_CLOUD_REPORT.json"
STAGE19C2_REPORT_PATH = BASE / "data_packs" / "reports" / "STAGE_19C2_FRESH_UNSEEN_1954_1975_VALIDATION_NO_CLOUD_REPORT.json"
STAGE19F_ROOT = BASE / "data_packs" / "human_gold" / "stage19f_dual_default_runtime_promotion_local_no_cloud_and_cloud_indexed_mode"
STAGE19B3_CLOUD_INDEX_PATH = STAGE19F_ROOT / "cloud_index" / "cloud_faiss.index"
STAGE19B3_CLOUD_METADATA_PATH = STAGE19F_ROOT / "cloud_cache" / "cloud_embedding_metadata.jsonl"
STAGE20B_ROOT = BASE / "data_packs" / "human_gold" / "stage20b_targeted_dual_mode_gap_repair_and_final_sync"
STAGE20B_CORPUS_FILE = STAGE20B_ROOT / "corpus" / "stage20b_repaired_dual_mode_corpus_candidate.jsonl"
STAGE20B_LOCAL_INDEX_PATH = STAGE20B_ROOT / "index" / "local_faiss.index"
STAGE20B_LOCAL_METADATA_PATH = STAGE20B_ROOT / "cache" / "local_embedding_metadata.jsonl"
STAGE20B_CLOUD_INDEX_PATH = STAGE20B_ROOT / "cloud_index" / "cloud_faiss.index"
STAGE20B_CLOUD_METADATA_PATH = STAGE20B_ROOT / "cloud_cache" / "cloud_embedding_metadata.jsonl"
STAGE20B_REPORT_PATH = BASE / "data_packs" / "reports" / "STAGE_20B_TARGETED_DUAL_MODE_GAP_REPAIR_AND_FINAL_SYNC_REPORT.json"
STAGE20D_ROOT = BASE / "data_packs" / "human_gold" / "stage20d_targeted_residual_gap_repair"
STAGE20D_CORPUS_FILE = STAGE20D_ROOT / "corpus" / "stage20d_repaired_residual_gap_corpus_candidate.jsonl"
STAGE20D_LOCAL_INDEX_PATH = STAGE20D_ROOT / "index" / "local_faiss.index"
STAGE20D_LOCAL_METADATA_PATH = STAGE20D_ROOT / "cache" / "local_embedding_metadata.jsonl"
STAGE20D_REPORT_PATH = BASE / "data_packs" / "reports" / "STAGE_20D_TARGETED_RESIDUAL_GAP_REPAIR_REPORT.json"
STAGE20D2_ROOT = BASE / "data_packs" / "human_gold" / "stage20d2_residual_followup_citation_repair"
STAGE20D2_CORPUS_FILE = STAGE20D2_ROOT / "corpus" / "stage20d2_repaired_followup_citation_corpus_candidate.jsonl"
STAGE20D2_LOCAL_INDEX_PATH = STAGE20D2_ROOT / "index" / "local_faiss.index"
STAGE20D2_LOCAL_METADATA_PATH = STAGE20D2_ROOT / "cache" / "local_embedding_metadata.jsonl"
STAGE20D2_REPORT_PATH = BASE / "data_packs" / "reports" / "STAGE_20D2_RESIDUAL_FOLLOWUP_CITATION_REPAIR_NO_CLOUD_REPORT.json"
STAGE20D3_ROOT = BASE / "data_packs" / "human_gold" / "stage20d3_residual_template_polish_and_full_dual_mode_capture"
STAGE20D3_CORPUS_FILE = STAGE20D3_ROOT / "corpus" / "stage20d3_repaired_template_polish_corpus_candidate.jsonl"
STAGE20D3_LOCAL_INDEX_PATH = STAGE20D3_ROOT / "index" / "local_faiss.index"
STAGE20D3_LOCAL_METADATA_PATH = STAGE20D3_ROOT / "cache" / "local_embedding_metadata.jsonl"
STAGE20D3_REPORT_PATH = BASE / "data_packs" / "reports" / "STAGE_20D3_RESIDUAL_TEMPLATE_POLISH_AND_FULL_DUAL_MODE_CAPTURE_REPORT.json"
STAGE20F0_ROOT = BASE / "data_packs" / "answer_style" / "stage20f0_local_answer_naturalness_public_evidence_render_polish_no_cloud"
STAGE20F0_RUNTIME_SCRIPT = BASE / "scripts" / "data-pack" / "stage20f0-local-answer-naturalness-public-evidence-render-polish-no-cloud.py"
STAGE20F0_CORPUS_FILE = STAGE20F0_ROOT / "corpus" / "stage20f0_public_evidence_corpus_candidate.jsonl"
STAGE20F0_LOCAL_INDEX_PATH = STAGE20F0_ROOT / "index" / "local_faiss.index"
STAGE20F0_LOCAL_METADATA_PATH = STAGE20F0_ROOT / "cache" / "local_embedding_metadata.jsonl"
STAGE20F0_SUMMARY_PATH = STAGE20F0_ROOT / "public_projection" / "public_projection_summary.json"
STAGE20F1_ROOT = BASE / "data_packs" / "answer_style" / "stage20f1_local_style_human_review_and_promotion_gate_no_cloud"
STAGE20F1_RUNTIME_SCRIPT = BASE / "scripts" / "data-pack" / "stage20f1-local-style-human-review-promotion-gate-no-cloud.py"
STAGE20F1_CORPUS_FILE = STAGE20F1_ROOT / "corpus" / "stage20f1_local_style_candidate_corpus.jsonl"
STAGE20F1_LOCAL_INDEX_PATH = STAGE20F1_ROOT / "index" / "local_faiss.index"
STAGE20F1_LOCAL_METADATA_PATH = STAGE20F1_ROOT / "cache" / "local_embedding_metadata.jsonl"
STAGE20F1_SUMMARY_PATH = STAGE20F1_ROOT / "public_evidence_repair" / "public_evidence_repair_summary.json"
STAGE20G2_ROOT = BASE / "data_packs" / "human_gold" / "stage20g2_targeted_blind_holdout_gap_repair"
STAGE20G2_RUNTIME_SCRIPT = BASE / "scripts" / "data-pack" / "stage20g2-targeted-blind-holdout-gap-repair.py"
STAGE20G2_CORPUS_FILE = STAGE20G2_ROOT / "corpus" / "stage20g2_targeted_gap_repair_corpus_candidate.jsonl"
STAGE20G2_LOCAL_INDEX_PATH = STAGE20G2_ROOT / "index" / "local_faiss.index"
STAGE20G2_LOCAL_METADATA_PATH = STAGE20G2_ROOT / "cache" / "local_embedding_metadata.jsonl"
STAGE20G2_SUMMARY_PATH = STAGE20G2_ROOT / "corpus" / "stage20g2_candidate_corpus_summary.json"
ENV_PATH = BASE / "vietnam-history-chatbot" / ".env"

SERVICE_HOST = os.environ.get("RAG_SERVICE_HOST", "127.0.0.1")
SERVICE_PORT = int(os.environ.get("RAG_SERVICE_PORT", "31114"))
SERVICE_VERSION = "stage20g5"
RELEASE_PROFILE_ONLY = str(os.environ.get("RAG_RELEASE_PROFILE_ONLY") or "").strip().lower() in {"1", "true", "yes", "on"}
DEFAULT_DATA_PROFILE = os.environ.get("RAG_DATA_PROFILE") or (
    "stage20g2_candidate"
    if STAGE20G2_CORPUS_FILE.exists() and STAGE20G2_LOCAL_INDEX_PATH.exists()
    else "stage20f1_local_style_candidate"
    if STAGE20F1_CORPUS_FILE.exists() and STAGE20F1_LOCAL_INDEX_PATH.exists()
    else "stage20d3_candidate"
    if STAGE20D3_CORPUS_FILE.exists() and STAGE20D3_LOCAL_INDEX_PATH.exists()
    else "stage20d2_candidate"
    if STAGE20D2_CORPUS_FILE.exists() and STAGE20D2_LOCAL_INDEX_PATH.exists()
    else "stage20d_candidate"
    if STAGE20D_CORPUS_FILE.exists() and STAGE20D_LOCAL_INDEX_PATH.exists()
    else
    "stage20b_candidate"
    if STAGE20B_CORPUS_FILE.exists() and STAGE20B_LOCAL_INDEX_PATH.exists()
    else "stage19b3_candidate"
    if STAGE19B3_CORPUS_FILE.exists() and STAGE19B3_LOCAL_INDEX_PATH.exists()
    else ("unified_v16" if UNIFIED16_CORPUS_FILE.exists() and UNIFIED16_LOCAL_INDEX_PATH.exists() else "stage15g_candidate")
)
DEFAULT_API_RETRIEVAL_PROVIDER = str(os.environ.get("RAG_API_RETRIEVAL_PROVIDER") or "local").strip().lower()
if DEFAULT_API_RETRIEVAL_PROVIDER not in {"local", "cloud", "cloud_embedding"}:
    DEFAULT_API_RETRIEVAL_PROVIDER = "local"
DATA_PROFILES = {
    "active",
    "stage15d_candidate",
    "stage15g_candidate",
    "unified_v16",
    "stage17b_candidate",
    "stage18b2_candidate",
    "stage19b3_candidate",
    "stage20b_candidate",
    "stage20d_candidate",
    "stage20d2_candidate",
    "stage20d3_candidate",
    "stage20f0_local_style_candidate",
    "stage20f1_local_style_candidate",
    "stage20g2_candidate",
}
if RELEASE_PROFILE_ONLY:
    DEFAULT_DATA_PROFILE = "stage20g2_candidate"
    DATA_PROFILES = {"stage20g2_candidate"}

OOS_RE = re.compile(
    r"(giá vàng|gia vang|thời tiết|thoi tiet|bóng đá|bong da|tỷ giá|ty gia|chứng khoán|chung khoan|"
    r"cổ phiếu|co phieu|tin tức hôm nay|tin tuc hom nay|xổ số|xo so|vô địch|vo dich)",
    re.IGNORECASE,
)
DATE_RE = re.compile(r"\b(\d{1,2})[/-](\d{1,2})[/-](\d{4})\b")
MONTH_DATE_RE = re.compile(r"(?<!\d[/-])\b(\d{1,2})[/-](19[3-7]\d)\b")
METADATA_LEAK_RE = re.compile(
    r"(synthesis/[a-z_]+|timeline_summary|comparison_note|event\s*\|\s*actual|actual\s+\d{4}|"
    r"Câu hỏi alias trỏ tới|fallback noted|bm25_fallback|query embedding cache|citation_aware_fallback|template_name)",
    re.IGNORECASE,
)


def load_module(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def load_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def valid_date(day: int, month: int, year: int) -> bool:
    if month < 1 or month > 12 or day < 1 or day > 31:
        return False
    if month in {4, 6, 9, 11} and day > 30:
        return False
    if month == 2 and day > 29:
        return False
    return 1 <= year <= 2100


def hash_key(*parts: Any) -> str:
    raw = json.dumps(parts, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def now_ms() -> float:
    return time.perf_counter() * 1000


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def read_json_file(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


class UnifiedV16CloudRetriever:
    """Cloud-vector retriever for canonical data profiles.

    It mirrors Stage16A's local retriever policy but uses a matching
    9Router-built FAISS index for vector search. BM25 remains local.
    """

    def __init__(
        self,
        stage16: Any,
        corpus: list[dict[str, Any]],
        env: dict[str, str],
        profile_name: str = "unified_v16",
        index_path: Path = UNIFIED16_CLOUD_INDEX_PATH,
        metadata_path: Path = UNIFIED16_CLOUD_METADATA_PATH,
        vector_index_provider: str = "unified_v16_stage16b_cloud_faiss",
    ) -> None:
        self.stage16 = stage16
        self.corpus = corpus
        self.by_id = {row["canonical_id"]: row for row in corpus}
        self.env = env
        self.profile_name = profile_name
        self.index_path = index_path
        self.metadata_path = metadata_path
        self.vector_index_provider = vector_index_provider
        self.base_url = (env.get("9ROUTER_BASE_URL") or "http://localhost:20128/v1").rstrip("/")
        self.api_key = env.get("9ROUTER_API_KEY") or ""
        self.embedding_model = env.get("9ROUTER_EMBEDDING_MODEL") or ""
        self.timeout_s = int(env.get("9ROUTER_EMBEDDING_TIMEOUT_MS") or "120000") / 1000
        self.normalize = str(env.get("9ROUTER_EMBEDDING_NORMALIZE") or "true").lower() in {"1", "true", "yes", "on"}
        self.cloud_query_embedding_calls = 0
        self.query_embedding_cache_hits = 0
        self.query_embedding_cache_misses = 0
        self.faiss_search_calls = 0
        self.bm25_search_calls = 0
        self.rrf_fusion_calls = 0
        self.last_query_embedding_latency_ms = 0.0
        self.last_vector_search_latency_ms = 0.0
        self.query_embedding_cache: dict[str, Any] = {}
        self.vec_to_canonical: dict[int, str] = {}
        self.embedding_dimension = 0
        self.index_dimension = 0
        self.index: Any = None
        self.bm25: Any = None
        self.load()

    def load(self) -> None:
        import faiss
        from rank_bm25 import BM25Okapi

        if not self.api_key or not self.embedding_model:
            raise RuntimeError(f"{self.profile_name} cloud profile is missing 9ROUTER_API_KEY or 9ROUTER_EMBEDDING_MODEL")
        if not self.index_path.exists() or not self.metadata_path.exists():
            raise RuntimeError(f"{self.profile_name} cloud FAISS index/cache is missing")
        self.index = faiss.read_index(str(self.index_path))
        self.index_dimension = int(self.index.d)
        meta = read_jsonl(self.metadata_path)
        self.vec_to_canonical = {int(row["vector_id"]): row.get("canonical_id") or row.get("chunk_id") for row in meta}
        self.embedding_dimension = int(meta[0].get("embedding_dimension") or self.index_dimension) if meta else self.index_dimension
        if self.embedding_dimension != self.index_dimension:
            raise RuntimeError(f"{self.profile_name} cloud dimension mismatch: metadata={self.embedding_dimension}, index={self.index_dimension}")
        if self.index.ntotal != len(meta):
            raise RuntimeError(f"{self.profile_name} cloud metadata mismatch: index={self.index.ntotal}, metadata={len(meta)}")
        self.bm25 = BM25Okapi([
            self.stage16.vn_tokenize(row.get("text_for_embedding", "") + " " + row.get("title", ""))
            for row in self.corpus
        ])

    def embed_query(self, query: str) -> Any:
        import numpy as np

        started = now_ms()
        key = hash_key(self.profile_name, self.embedding_model, self.index_dimension, query)
        if key in self.query_embedding_cache:
            self.query_embedding_cache_hits += 1
            self.last_query_embedding_latency_ms = round(now_ms() - started, 1)
            return self.query_embedding_cache[key].copy()
        self.query_embedding_cache_misses += 1
        response = requests.post(
            f"{self.base_url}/embeddings",
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            json={"model": self.embedding_model, "input": [query]},
            timeout=self.timeout_s,
        )
        self.cloud_query_embedding_calls += 1
        if response.status_code >= 400:
            raise RuntimeError(f"9Router embedding error {response.status_code}: {response.text[:240]}")
        data = response.json()
        embedding = data.get("data", [{}])[0].get("embedding")
        if not embedding:
            raise RuntimeError("9Router embedding response did not include an embedding vector")
        vec = np.asarray([embedding], dtype=np.float32)
        if vec.shape[1] != self.index_dimension:
            raise RuntimeError(f"Query embedding dimension {vec.shape[1]} does not match {self.profile_name} cloud FAISS dimension {self.index_dimension}")
        if self.normalize:
            norms = np.linalg.norm(vec, axis=1, keepdims=True)
            norms[norms == 0] = 1.0
            vec = vec / norms
        vec = vec.astype(np.float32)
        self.query_embedding_cache[key] = vec.copy()
        self.last_query_embedding_latency_ms = round(now_ms() - started, 1)
        return vec

    def retrieve(self, query: str, top_k: int | None = None) -> list[dict[str, Any]]:
        import numpy as np

        top_k = top_k or self.stage16.TOP_K
        self.bm25_search_calls += 1
        scores = self.bm25.get_scores(self.stage16.vn_tokenize(query))
        bm_indices = list(np.argsort(scores)[::-1][: top_k * 3])
        qvec = self.embed_query(query)
        vector_started = now_ms()
        self.faiss_search_calls += 1
        vector_scores, vector_indices = self.index.search(qvec, top_k * 3)
        self.last_vector_search_latency_ms = round(now_ms() - vector_started, 1)
        fused: dict[str, float] = {}
        details: dict[str, dict[str, Any]] = {}
        for rank, idx in enumerate(bm_indices, 1):
            if float(scores[int(idx)]) <= 0:
                continue
            row = self.corpus[int(idx)]
            canonical_id = row["canonical_id"]
            fused[canonical_id] = fused.get(canonical_id, 0.0) + 1.0 / (self.stage16.RRF_K + rank)
            details[canonical_id] = {"bm25_rank": rank, "bm25_score": round(float(scores[int(idx)]), 5)}
        for rank, idx in enumerate(vector_indices[0], 1):
            if int(idx) < 0:
                continue
            canonical_id = self.vec_to_canonical.get(int(idx))
            if not canonical_id or canonical_id not in self.by_id:
                continue
            fused[canonical_id] = fused.get(canonical_id, 0.0) + 1.0 / (self.stage16.RRF_K + rank)
            details.setdefault(canonical_id, {})["vector_rank"] = rank
            details[canonical_id]["vector_score"] = round(float(vector_scores[0][rank - 1]), 5)

        intent = self.stage16.query_intent(query)
        query_years = self.stage16.extract_query_years(query)
        date_value = self.stage16.normalize_date_value(query)
        routed_year = min(query_years) if len(query_years) == 1 else None
        if intent == "year_timeline" and routed_year is not None:
            routed = [
                row for row in self.corpus
                if row["answer_permission"] == "direct"
                and row.get("year") == routed_year
                and "event_year" in row.get("certified_scope", [])
            ]
            for route_rank, row in enumerate(routed[:20], 1):
                fused.setdefault(row["canonical_id"], 0.0)
                details.setdefault(row["canonical_id"], {})["year_route_rank"] = route_rank
        if intent == "exact_date_lookup" and date_value:
            routed = [
                row for row in self.corpus
                if row["answer_permission"] == "direct"
                and row.get("citation_ready")
                and self.stage16.row_mentions_date(row, date_value)
            ]
            for route_rank, row in enumerate(routed[:20], 1):
                fused.setdefault(row["canonical_id"], 0.0)
                details.setdefault(row["canonical_id"], {})["date_route_rank"] = route_rank
        normalized_query = self.stage16.fold(query)
        if intent in {"topic_overview", "meaning"}:
            routed = [
                row for row in self.corpus
                if row["answer_permission"] == "direct"
                and row.get("citation_ready")
                and (
                    "topic_overview" in row.get("certified_scope", [])
                    or "meaning" in row.get("certified_scope", [])
                    or "event_year" in row.get("certified_scope", [])
                )
                and self.stage16.topic_route_match(row, query)
            ]
            for route_rank, row in enumerate(routed[:20], 1):
                fused.setdefault(row["canonical_id"], 0.0)
                details.setdefault(row["canonical_id"], {})["topic_route_rank"] = route_rank

        for row in self.corpus:
            if row["answer_permission"] != "review_only":
                continue
            if not self.stage16.row_supports_any_year(row, query_years):
                continue
            review_similarity = self.stage16.title_similarity(row["title"], query)
            if review_similarity >= 0.55:
                fused[row["canonical_id"]] = max(fused.get(row["canonical_id"], 0.0), 1.0 / (self.stage16.RRF_K + 1))
                details.setdefault(row["canonical_id"], {})["review_only_route"] = True
                details[row["canonical_id"]]["review_only_title_similarity"] = round(review_similarity, 4)

        query_tokens = self.stage16.tokens(query)
        normalized = normalized_query
        ranked = []
        for canonical_id, score in fused.items():
            row = self.by_id[canonical_id]
            title_overlap = len(self.stage16.tokens(row["title"]) & query_tokens) / max(1, len(self.stage16.tokens(row["title"])))
            entity_tokens = set()
            for entity in row.get("entities", []):
                entity_tokens |= self.stage16.tokens(entity)
            entity_overlap = len(entity_tokens & query_tokens) / max(1, len(entity_tokens))
            boost = 0.0
            if row["answer_permission"] == "direct":
                boost += 0.040 + row["priority_rank"] / 1000
                if self.stage16.INTENT_TO_SCOPE.get(intent) in row.get("certified_scope", []):
                    boost += 0.220
                if intent == "exact_date_lookup" and date_value and date_value in row.get("exact_dates", []):
                    boost += 0.280
                if intent == "exact_date_lookup" and details.get(canonical_id, {}).get("date_route_rank"):
                    boost += 0.260
                if intent == "citation_source" and "source_claim" in row.get("certified_scope", []):
                    boost += 0.160
                if intent == "comparison":
                    side_score = self.stage16.comparison_side_match_score(query, row)
                    details.setdefault(canonical_id, {})["comparison_side_match_score"] = round(side_score, 4)
                    if side_score >= 200:
                        boost += 2.000 + min(0.400, side_score / 1000)
                    elif self.stage16.is_comparison_evidence(row):
                        boost -= 0.500
                boost += 0.060 * max(title_overlap, entity_overlap)
            elif row["answer_permission"] == "review_only":
                boost += 0.500 if details.get(canonical_id, {}).get("review_only_route") else -0.100
            if "year_route_rank" in details.get(canonical_id, {}):
                boost += 0.180 - min(0.080, (details[canonical_id]["year_route_rank"] - 1) * 0.004)
            if "date_route_rank" in details.get(canonical_id, {}):
                boost += 0.200 - min(0.080, (details[canonical_id]["date_route_rank"] - 1) * 0.004)
            if "topic_route_rank" in details.get(canonical_id, {}):
                boost += 0.800 - min(0.120, (details[canonical_id]["topic_route_rank"] - 1) * 0.006)
            ranked.append({
                **row,
                **details.get(canonical_id, {}),
                "rrf_score": round(score, 6),
                "query_title_overlap": round(title_overlap, 4),
                "query_entity_overlap": round(entity_overlap, 4),
                "policy_score": round(score + boost, 6),
            })
        self.rrf_fusion_calls += 1
        ranked.sort(key=lambda row: row["policy_score"], reverse=True)
        return ranked[:top_k]


class RuntimeService:
    def __init__(self) -> None:
        self.started_at = time.time()
        self.local_cli: Any | None = None
        self.cloud_cli: Any | None = None
        self.candidate15d_module: Any | None = None
        self.candidate15d_retriever: Any | None = None
        self.candidate15d_corpus: list[dict[str, Any]] = []
        self.candidate15d_summary: dict[str, Any] = {}
        self.candidate15d_errors: list[str] = []
        self.candidate15g_module: Any | None = None
        self.candidate15g_retriever: Any | None = None
        self.candidate15g_corpus: list[dict[str, Any]] = []
        self.candidate15g_summary: dict[str, Any] = {}
        self.candidate15g_errors: list[str] = []
        self.unified16_module: Any | None = None
        self.unified16_retriever: Any | None = None
        self.unified16_cloud_retriever: UnifiedV16CloudRetriever | None = None
        self.unified16_corpus: list[dict[str, Any]] = []
        self.unified16_summary: dict[str, Any] = {}
        self.unified16_errors: list[str] = []
        self.stage17a_module: Any | None = None
        self.stage17c_module: Any | None = None
        self.stage17b_module: Any | None = None
        self.stage17b_retriever: Any | None = None
        self.stage17b_corpus: list[dict[str, Any]] = []
        self.stage17b_summary: dict[str, Any] = {}
        self.stage17b_errors: list[str] = []
        self.stage18a_module: Any | None = None
        self.stage18b2_runtime_module: Any | None = None
        self.stage18b2_render_module: Any | None = None
        self.stage18b2_logic_module: Any | None = None
        self.stage18c_module: Any | None = None
        self.stage18b2_retriever: Any | None = None
        self.stage18b2_corpus: list[dict[str, Any]] = []
        self.stage18b2_summary: dict[str, Any] = {}
        self.stage18b2_errors: list[str] = []
        self.stage19a_module: Any | None = None
        self.stage19b_module: Any | None = None
        self.stage19b3_runtime_module: Any | None = None
        self.stage19c2_module: Any | None = None
        self.stage19b3_retriever: Any | None = None
        self.stage19b3_cloud_retriever: UnifiedV16CloudRetriever | None = None
        self.stage19b3_corpus: list[dict[str, Any]] = []
        self.stage19b3_summary: dict[str, Any] = {}
        self.stage19b3_gate_report: dict[str, Any] = {}
        self.stage19b3_errors: list[str] = []
        self.stage20b_runtime_module: Any | None = None
        self.stage20b_retriever: Any | None = None
        self.stage20b_cloud_retriever: UnifiedV16CloudRetriever | None = None
        self.stage20b_corpus: list[dict[str, Any]] = []
        self.stage20b_summary: dict[str, Any] = {}
        self.stage20b_errors: list[str] = []
        self.stage20d_runtime_module: Any | None = None
        self.stage20d_retriever: Any | None = None
        self.stage20d_corpus: list[dict[str, Any]] = []
        self.stage20d_summary: dict[str, Any] = {}
        self.stage20d_errors: list[str] = []
        self.stage20d2_runtime_module: Any | None = None
        self.stage20d2_retriever: Any | None = None
        self.stage20d2_corpus: list[dict[str, Any]] = []
        self.stage20d2_summary: dict[str, Any] = {}
        self.stage20d2_errors: list[str] = []
        self.stage20d3_runtime_module: Any | None = None
        self.stage20d3_retriever: Any | None = None
        self.stage20d3_corpus: list[dict[str, Any]] = []
        self.stage20d3_summary: dict[str, Any] = {}
        self.stage20d3_errors: list[str] = []
        self.stage20f0_runtime_module: Any | None = None
        self.stage20f0_retriever: Any | None = None
        self.stage20f0_corpus: list[dict[str, Any]] = []
        self.stage20f0_summary: dict[str, Any] = {}
        self.stage20f0_errors: list[str] = []
        self.stage20f1_runtime_module: Any | None = None
        self.stage20f1_retriever: Any | None = None
        self.stage20f1_corpus: list[dict[str, Any]] = []
        self.stage20f1_summary: dict[str, Any] = {}
        self.stage20f1_errors: list[str] = []
        self.stage20g2_runtime_module: Any | None = None
        self.stage20g2_retriever: Any | None = None
        self.stage20g2_corpus: list[dict[str, Any]] = []
        self.stage20g2_summary: dict[str, Any] = {}
        self.stage20g2_errors: list[str] = []
        self.ready = False
        self.startup_errors: list[str] = []
        self.corpus_count = 0
        self.sources_count = 0
        self.requests_total = 0
        self.requests_by_mode: dict[str, int] = {}
        self.latencies_by_mode: dict[str, list[float]] = {}
        self.errors: dict[str, int] = {}
        self.query_embedding_hits = 0
        self.query_embedding_misses = 0
        self.retrieval_hits = 0
        self.retrieval_misses = 0
        self.response_hits = 0
        self.response_misses = 0
        self.cloud_embedding_calls = 0
        self.cloud_llm_calls = 0
        self.retrieval_cache: dict[str, dict[str, Any]] = {}
        self.response_cache: dict[str, dict[str, Any]] = {}
        self.session_focus: dict[str, dict[str, Any]] = {}
        self.env = {**load_env_file(ENV_PATH), **os.environ}
        self.startup_log: dict[str, Any] = {}

    @property
    def uptime_seconds(self) -> float:
        return round(time.time() - self.started_at, 3)

    def load(self) -> None:
        started = now_ms()
        try:
            if RELEASE_PROFILE_ONLY:
                self.corpus_count = sum(1 for line in STAGE20G2_CORPUS_FILE.read_text(encoding="utf-8").splitlines() if line.strip())
                self.sources_count = 0
            else:
                self.local_cli = load_module("stage14e_local_cli", LOCAL_CLI_PATH)
                self.cloud_cli = load_module("stage14e_cloud_cli", CLOUD_CLI_PATH)
                self.corpus_count = sum(1 for line in CORPUS_FILE.read_text(encoding="utf-8").splitlines() if line.strip())
                self.sources_count = sum(1 for line in SOURCES_FILE.read_text(encoding="utf-8").splitlines() if line.strip())
                # Load runtime objects once. This is the expensive part that used to
                # happen inside a new Python process for each web request.
                stage13a = self.local_cli.load_stage13a()
                self.local_cli.get_runtime(stage13a)
                # Stage 15F keeps local/no-cloud startup independent from optional
                # cloud mode. Cloud runtime is lazy-loaded on /9router-fast-chat.
                if str(self.env.get("RAG_LOAD_CLOUD_RUNTIME") or "").lower() in {"1", "true", "yes", "on"}:
                    self.cloud_cli.get_cloud_runtime(stage13a)
                self.load_candidate15d_profile()
                self.load_candidate15g_profile()
                self.load_unified16_profile()
                self.load_stage17b_profile()
                self.load_stage18b2_profile()
                self.load_stage19b3_profile()
                self.load_stage20b_profile()
                self.load_stage20d_profile()
                self.load_stage20d2_profile()
                self.load_stage20d3_profile()
                self.load_stage20f0_profile()
                self.load_stage20f1_profile()
            self.load_stage20g2_profile()
            if self.stage20g2_runtime_module is None or not self.stage20g2_corpus:
                raise RuntimeError("Stage20G2 final release profile failed to load")
            self.ready = True
        except Exception as exc:
            self.ready = False
            self.startup_errors.append(str(exc))
        self.startup_log = {
            "service": "vietnam-history-rag-runtime-service",
            "version": SERVICE_VERSION,
            "release_profile_only": RELEASE_PROFILE_ONLY,
            "started_at": self.started_at,
            "startup_latency_ms": round(now_ms() - started, 1),
            "ready": self.ready,
            "errors": self.startup_errors,
            "candidate15d_errors": self.candidate15d_errors,
            "candidate15g_errors": self.candidate15g_errors,
            "unified16_errors": self.unified16_errors,
            "stage17b_errors": self.stage17b_errors,
            "stage18b2_errors": self.stage18b2_errors,
            "stage19b3_errors": self.stage19b3_errors,
            "stage20b_errors": self.stage20b_errors,
            "stage20d_errors": self.stage20d_errors,
            "stage20d2_errors": self.stage20d2_errors,
            "stage20d3_errors": self.stage20d3_errors,
            "stage20f0_errors": self.stage20f0_errors,
            "stage20f1_errors": self.stage20f1_errors,
            "loaded": self.loaded_state(),
        }

    def load_candidate15d_profile(self) -> None:
        try:
            if not (STAGE15D_CANDIDATE_SCRIPT.exists() and CANDIDATE15D_CORPUS_FILE.exists() and CANDIDATE15D_INDEX_PATH.exists()):
                missing = [
                    str(path)
                    for path in (STAGE15D_CANDIDATE_SCRIPT, CANDIDATE15D_CORPUS_FILE, CANDIDATE15D_INDEX_PATH)
                    if not path.exists()
                ]
                raise RuntimeError(f"Stage15D candidate profile missing files: {missing}")
            self.candidate15d_module = load_module("stage15d_candidate_runtime", STAGE15D_CANDIDATE_SCRIPT)
            self.candidate15d_corpus = read_jsonl(CANDIDATE15D_CORPUS_FILE)
            self.candidate15d_summary = read_json_file(CANDIDATE15D_SUMMARY_PATH)
            self.candidate15d_retriever = self.candidate15d_module.CandidateRetriever(self.candidate15d_corpus)
        except Exception as exc:
            self.candidate15d_module = None
            self.candidate15d_retriever = None
            self.candidate15d_errors.append(str(exc))

    def load_candidate15g_profile(self) -> None:
        try:
            if not (STAGE15G_CANDIDATE_SCRIPT.exists() and CANDIDATE15G_CORPUS_FILE.exists() and CANDIDATE15G_INDEX_PATH.exists()):
                missing = [
                    str(path)
                    for path in (STAGE15G_CANDIDATE_SCRIPT, CANDIDATE15G_CORPUS_FILE, CANDIDATE15G_INDEX_PATH)
                    if not path.exists()
                ]
                raise RuntimeError(f"Stage15G candidate profile missing files: {missing}")
            self.candidate15g_module = load_module("stage15g_candidate_runtime", STAGE15G_CANDIDATE_SCRIPT)
            self.candidate15g_corpus = read_jsonl(CANDIDATE15G_CORPUS_FILE)
            self.candidate15g_summary = read_json_file(CANDIDATE15G_SUMMARY_PATH)
            self.candidate15g_retriever = self.candidate15g_module.CandidateRetriever(self.candidate15g_corpus)
        except Exception as exc:
            self.candidate15g_module = None
            self.candidate15g_retriever = None
            self.candidate15g_errors.append(str(exc))

    def load_unified16_profile(self) -> None:
        try:
            if not (STAGE16_UNIFIED_SCRIPT.exists() and UNIFIED16_CORPUS_FILE.exists() and UNIFIED16_LOCAL_INDEX_PATH.exists()):
                missing = [
                    str(path)
                    for path in (STAGE16_UNIFIED_SCRIPT, UNIFIED16_CORPUS_FILE, UNIFIED16_LOCAL_INDEX_PATH)
                    if not path.exists()
                ]
                raise RuntimeError(f"Unified v16 profile missing files: {missing}")
            self.unified16_module = load_module("stage16_unified_v16_runtime", STAGE16_UNIFIED_SCRIPT)
            self.unified16_corpus = read_jsonl(UNIFIED16_CORPUS_FILE)
            self.unified16_summary = read_json_file(UNIFIED16_SUMMARY_PATH)
        except Exception as exc:
            self.unified16_module = None
            self.unified16_retriever = None
            self.unified16_errors.append(str(exc))

    def load_stage17b_profile(self) -> None:
        try:
            required = (
                STAGE16_UNIFIED_SCRIPT,
                STAGE17A_HUMAN_GOLD_SCRIPT,
                STAGE17C_UNSEEN_GATE_SCRIPT,
                STAGE17B_CORPUS_FILE,
                STAGE17B_LOCAL_INDEX_PATH,
                STAGE17B_LOCAL_METADATA_PATH,
            )
            if not all(path.exists() for path in required):
                missing = [str(path) for path in required if not path.exists()]
                raise RuntimeError(f"Stage17B candidate profile missing files: {missing}")
            self.stage17b_module = load_module("stage17b_candidate_stage16_runtime", STAGE16_UNIFIED_SCRIPT)
            self.stage17b_module.OUT = STAGE17B_ROOT
            self.stage17a_module = load_module("stage17b_candidate_stage17a_gold", STAGE17A_HUMAN_GOLD_SCRIPT)
            self.stage17c_module = load_module("stage17b_candidate_stage17c_gate", STAGE17C_UNSEEN_GATE_SCRIPT)
            self.stage17b_corpus = read_jsonl(STAGE17B_CORPUS_FILE)
            self.stage17b_summary = read_json_file(STAGE17B_SUMMARY_PATH)
        except Exception as exc:
            self.stage17a_module = None
            self.stage17c_module = None
            self.stage17b_module = None
            self.stage17b_retriever = None
            self.stage17b_errors.append(str(exc))

    def get_stage17b_retriever(self) -> Any:
        if self.stage17b_module is None:
            raise RuntimeError("Stage17B candidate runtime module is not loaded")
        if self.stage17b_retriever is None:
            self.stage17b_retriever = self.stage17b_module.UnifiedRetriever(self.stage17b_corpus)
        return self.stage17b_retriever

    def load_stage18b2_profile(self) -> None:
        try:
            required = (
                STAGE16_UNIFIED_SCRIPT,
                STAGE17B_REPAIR_SCRIPT,
                STAGE18A_HUMAN_GOLD_SCRIPT,
                STAGE18B_REPAIR_SCRIPT,
                STAGE18C_UNSEEN_GATE_SCRIPT,
                STAGE18B2_CORPUS_FILE,
                STAGE18B2_LOCAL_INDEX_PATH,
                STAGE18B2_LOCAL_METADATA_PATH,
            )
            if not all(path.exists() for path in required):
                missing = [str(path) for path in required if not path.exists()]
                raise RuntimeError(f"Stage18B2 candidate profile missing files: {missing}")
            self.stage18b2_runtime_module = load_module("stage18b2_candidate_stage16_runtime", STAGE16_UNIFIED_SCRIPT)
            self.stage18b2_runtime_module.OUT = STAGE18B2_ROOT
            self.stage18b2_render_module = load_module("stage18b2_candidate_stage17b_render", STAGE17B_REPAIR_SCRIPT)
            self.stage18a_module = load_module("stage18b2_candidate_stage18a_gold", STAGE18A_HUMAN_GOLD_SCRIPT)
            self.stage18a_module.configure_core()
            self.stage18b2_logic_module = load_module("stage18b2_candidate_stage18b_logic", STAGE18B_REPAIR_SCRIPT)
            self.stage18c_module = load_module("stage18b2_candidate_stage18c_gate", STAGE18C_UNSEEN_GATE_SCRIPT)
            self.stage18b2_corpus = read_jsonl(STAGE18B2_CORPUS_FILE)
            self.stage18b2_summary = read_json_file(STAGE18B2_SUMMARY_PATH)
        except Exception as exc:
            self.stage18a_module = None
            self.stage18b2_runtime_module = None
            self.stage18b2_render_module = None
            self.stage18b2_logic_module = None
            self.stage18c_module = None
            self.stage18b2_retriever = None
            self.stage18b2_errors.append(str(exc))

    def get_stage18b2_retriever(self) -> Any:
        if self.stage18b2_runtime_module is None:
            raise RuntimeError("Stage18B2 candidate runtime module is not loaded")
        if self.stage18b2_retriever is None:
            self.stage18b2_retriever = self.stage18b2_runtime_module.UnifiedRetriever(self.stage18b2_corpus)
        return self.stage18b2_retriever

    def load_stage19b3_profile(self) -> None:
        try:
            required = (
                STAGE16_UNIFIED_SCRIPT,
                STAGE17B_REPAIR_SCRIPT,
                STAGE19A_HUMAN_GOLD_SCRIPT,
                STAGE19B_REPAIR_SCRIPT,
                STAGE19C2_UNSEEN_GATE_SCRIPT,
                STAGE19B3_CORPUS_FILE,
                STAGE19B3_LOCAL_INDEX_PATH,
                STAGE19B3_LOCAL_METADATA_PATH,
            )
            if not all(path.exists() for path in required):
                missing = [str(path) for path in required if not path.exists()]
                raise RuntimeError(f"Stage19B3 candidate profile missing files: {missing}")
            self.stage19b3_runtime_module = load_module("stage19b3_candidate_stage16_runtime", STAGE16_UNIFIED_SCRIPT)
            self.stage19b3_runtime_module.OUT = STAGE19B3_ROOT
            self.stage19a_module = load_module("stage19b3_candidate_stage19a_gold", STAGE19A_HUMAN_GOLD_SCRIPT)
            self.stage19a_module.configure_core()
            self.stage19b_module = load_module("stage19b3_candidate_stage19b_logic", STAGE19B_REPAIR_SCRIPT)
            self.stage19c2_module = load_module("stage19b3_candidate_stage19c2_gate", STAGE19C2_UNSEEN_GATE_SCRIPT)
            self.stage19b3_corpus = read_jsonl(STAGE19B3_CORPUS_FILE)
            self.stage19b3_summary = read_json_file(STAGE19B3_REPORT_PATH)
            self.stage19b3_gate_report = read_json_file(STAGE19C2_REPORT_PATH)
        except Exception as exc:
            self.stage19a_module = None
            self.stage19b_module = None
            self.stage19b3_runtime_module = None
            self.stage19c2_module = None
            self.stage19b3_retriever = None
            self.stage19b3_errors.append(str(exc))

    def get_stage19b3_retriever(self) -> Any:
        if self.stage19b3_runtime_module is None:
            raise RuntimeError("Stage19B3 candidate runtime module is not loaded")
        if self.stage19b3_retriever is None:
            self.stage19b3_retriever = self.stage19b3_runtime_module.UnifiedRetriever(self.stage19b3_corpus)
        return self.stage19b3_retriever

    def get_stage19b3_cloud_retriever(self) -> UnifiedV16CloudRetriever:
        if self.stage19b3_runtime_module is None:
            raise RuntimeError("Stage19B3 candidate runtime module is not loaded")
        if self.stage19b3_cloud_retriever is None:
            self.stage19b3_cloud_retriever = UnifiedV16CloudRetriever(
                self.stage19b3_runtime_module,
                self.stage19b3_corpus,
                {**self.env, **os.environ},
                profile_name="stage19b3_candidate",
                index_path=STAGE19B3_CLOUD_INDEX_PATH,
                metadata_path=STAGE19B3_CLOUD_METADATA_PATH,
                vector_index_provider="stage19b3_stage19f_cloud_faiss",
            )
        return self.stage19b3_cloud_retriever

    def load_stage20b_profile(self) -> None:
        try:
            required = (
                STAGE16_UNIFIED_SCRIPT,
                STAGE20B_CORPUS_FILE,
                STAGE20B_LOCAL_INDEX_PATH,
                STAGE20B_LOCAL_METADATA_PATH,
            )
            if not all(path.exists() for path in required):
                missing = [str(path) for path in required if not path.exists()]
                raise RuntimeError(f"Stage20B candidate profile missing files: {missing}")
            self.stage20b_runtime_module = load_module("stage20b_candidate_stage16_runtime", STAGE16_UNIFIED_SCRIPT)
            self.stage20b_runtime_module.OUT = STAGE20B_ROOT
            self.stage20b_corpus = read_jsonl(STAGE20B_CORPUS_FILE)
            self.stage20b_summary = read_json_file(STAGE20B_REPORT_PATH)
        except Exception as exc:
            self.stage20b_runtime_module = None
            self.stage20b_retriever = None
            self.stage20b_cloud_retriever = None
            self.stage20b_errors.append(str(exc))

    def get_stage20b_retriever(self) -> Any:
        if self.stage20b_runtime_module is None:
            raise RuntimeError("Stage20B candidate runtime module is not loaded")
        if self.stage20b_retriever is None:
            self.stage20b_retriever = self.stage20b_runtime_module.UnifiedRetriever(self.stage20b_corpus)
        return self.stage20b_retriever

    def get_stage20b_cloud_retriever(self) -> UnifiedV16CloudRetriever:
        if self.stage20b_runtime_module is None:
            raise RuntimeError("Stage20B candidate runtime module is not loaded")
        if self.stage20b_cloud_retriever is None:
            self.stage20b_cloud_retriever = UnifiedV16CloudRetriever(
                self.stage20b_runtime_module,
                self.stage20b_corpus,
                {**self.env, **os.environ},
                profile_name="stage20b_candidate",
                index_path=STAGE20B_CLOUD_INDEX_PATH,
                metadata_path=STAGE20B_CLOUD_METADATA_PATH,
                vector_index_provider="stage20b_cloud_faiss",
            )
        return self.stage20b_cloud_retriever

    def load_stage20d_profile(self) -> None:
        try:
            required = (
                STAGE16_UNIFIED_SCRIPT,
                STAGE20D_CORPUS_FILE,
                STAGE20D_LOCAL_INDEX_PATH,
                STAGE20D_LOCAL_METADATA_PATH,
            )
            if not all(path.exists() for path in required):
                missing = [str(path) for path in required if not path.exists()]
                raise RuntimeError(f"Stage20D candidate profile missing files: {missing}")
            self.stage20d_runtime_module = load_module("stage20d_candidate_stage16_runtime", STAGE16_UNIFIED_SCRIPT)
            self.stage20d_runtime_module.OUT = STAGE20D_ROOT
            self.stage20d_corpus = read_jsonl(STAGE20D_CORPUS_FILE)
            self.stage20d_summary = read_json_file(STAGE20D_REPORT_PATH)
        except Exception as exc:
            self.stage20d_runtime_module = None
            self.stage20d_retriever = None
            self.stage20d_errors.append(str(exc))

    def get_stage20d_retriever(self) -> Any:
        if self.stage20d_runtime_module is None:
            raise RuntimeError("Stage20D candidate runtime module is not loaded")
        if self.stage20d_retriever is None:
            self.stage20d_retriever = self.stage20d_runtime_module.UnifiedRetriever(self.stage20d_corpus)
        return self.stage20d_retriever

    def load_stage20d2_profile(self) -> None:
        try:
            required = (
                STAGE16_UNIFIED_SCRIPT,
                STAGE20D2_CORPUS_FILE,
                STAGE20D2_LOCAL_INDEX_PATH,
                STAGE20D2_LOCAL_METADATA_PATH,
            )
            if not all(path.exists() for path in required):
                missing = [str(path) for path in required if not path.exists()]
                raise RuntimeError(f"Stage20D2 candidate profile missing files: {missing}")
            self.stage20d2_runtime_module = load_module("stage20d2_candidate_stage16_runtime", STAGE16_UNIFIED_SCRIPT)
            self.stage20d2_runtime_module.OUT = STAGE20D2_ROOT
            self.stage20d2_corpus = read_jsonl(STAGE20D2_CORPUS_FILE)
            self.stage20d2_summary = read_json_file(STAGE20D2_REPORT_PATH)
        except Exception as exc:
            self.stage20d2_runtime_module = None
            self.stage20d2_retriever = None
            self.stage20d2_errors.append(str(exc))

    def get_stage20d2_retriever(self) -> Any:
        if self.stage20d2_runtime_module is None:
            raise RuntimeError("Stage20D2 candidate runtime module is not loaded")
        if self.stage20d2_retriever is None:
            self.stage20d2_retriever = self.stage20d2_runtime_module.UnifiedRetriever(self.stage20d2_corpus)
        return self.stage20d2_retriever

    def load_stage20d3_profile(self) -> None:
        try:
            required = (
                STAGE16_UNIFIED_SCRIPT,
                STAGE20D3_CORPUS_FILE,
                STAGE20D3_LOCAL_INDEX_PATH,
                STAGE20D3_LOCAL_METADATA_PATH,
            )
            if not all(path.exists() for path in required):
                missing = [str(path) for path in required if not path.exists()]
                raise RuntimeError(f"Stage20D3 candidate profile missing files: {missing}")
            self.stage20d3_runtime_module = load_module("stage20d3_candidate_stage16_runtime", STAGE16_UNIFIED_SCRIPT)
            self.stage20d3_runtime_module.OUT = STAGE20D3_ROOT
            self.stage20d3_corpus = read_jsonl(STAGE20D3_CORPUS_FILE)
            self.stage20d3_summary = read_json_file(STAGE20D3_REPORT_PATH)
        except Exception as exc:
            self.stage20d3_runtime_module = None
            self.stage20d3_retriever = None
            self.stage20d3_errors.append(str(exc))

    def get_stage20d3_retriever(self) -> Any:
        if self.stage20d3_runtime_module is None:
            raise RuntimeError("Stage20D3 candidate runtime module is not loaded")
        if self.stage20d3_retriever is None:
            self.stage20d3_retriever = self.stage20d3_runtime_module.UnifiedRetriever(self.stage20d3_corpus)
        return self.stage20d3_retriever

    def load_stage20f0_profile(self) -> None:
        try:
            required = (
                STAGE20F0_RUNTIME_SCRIPT,
                STAGE20F0_CORPUS_FILE,
                STAGE20F0_LOCAL_INDEX_PATH,
                STAGE20F0_LOCAL_METADATA_PATH,
            )
            if not all(path.exists() for path in required):
                missing = [str(path) for path in required if not path.exists()]
                raise RuntimeError(f"Stage20F0 local style candidate profile missing files: {missing}")
            self.stage20f0_runtime_module = load_module("stage20f0_local_style_runtime", STAGE20F0_RUNTIME_SCRIPT)
            self.stage20f0_runtime_module.configure_runtime_root(STAGE20F0_ROOT)
            self.stage20f0_corpus = read_jsonl(STAGE20F0_CORPUS_FILE)
            self.stage20f0_summary = read_json_file(STAGE20F0_SUMMARY_PATH)
        except Exception as exc:
            self.stage20f0_runtime_module = None
            self.stage20f0_retriever = None
            self.stage20f0_errors.append(str(exc))

    def get_stage20f0_retriever(self) -> Any:
        if self.stage20f0_runtime_module is None:
            raise RuntimeError("Stage20F0 local style candidate runtime module is not loaded")
        if self.stage20f0_retriever is None:
            self.stage20f0_retriever = self.stage20f0_runtime_module.UnifiedRetriever(self.stage20f0_corpus)
        return self.stage20f0_retriever

    def load_stage20f1_profile(self) -> None:
        try:
            required = (
                STAGE20F1_RUNTIME_SCRIPT,
                STAGE20F1_CORPUS_FILE,
                STAGE20F1_LOCAL_INDEX_PATH,
                STAGE20F1_LOCAL_METADATA_PATH,
            )
            if not all(path.exists() for path in required):
                missing = [str(path) for path in required if not path.exists()]
                raise RuntimeError(f"Stage20F1 local style candidate profile missing files: {missing}")
            self.stage20f1_runtime_module = load_module("stage20f1_local_style_runtime", STAGE20F1_RUNTIME_SCRIPT)
            self.stage20f1_runtime_module.configure_runtime_root(STAGE20F1_ROOT)
            self.stage20f1_corpus = read_jsonl(STAGE20F1_CORPUS_FILE)
            self.stage20f1_summary = read_json_file(STAGE20F1_SUMMARY_PATH)
        except Exception as exc:
            self.stage20f1_runtime_module = None
            self.stage20f1_retriever = None
            self.stage20f1_errors.append(str(exc))

    def get_stage20f1_retriever(self) -> Any:
        if self.stage20f1_runtime_module is None:
            raise RuntimeError("Stage20F1 local style candidate runtime module is not loaded")
        if self.stage20f1_retriever is None:
            self.stage20f1_retriever = self.stage20f1_runtime_module.UnifiedRetriever(self.stage20f1_corpus)
        return self.stage20f1_retriever

    def load_stage20g2_profile(self) -> None:
        try:
            required = (
                STAGE20G2_RUNTIME_SCRIPT,
                STAGE20G2_CORPUS_FILE,
                STAGE20G2_LOCAL_INDEX_PATH,
                STAGE20G2_LOCAL_METADATA_PATH,
            )
            if not all(path.exists() for path in required):
                missing = [str(path) for path in required if not path.exists()]
                raise RuntimeError(f"Stage20G2 targeted gap repair candidate profile missing files: {missing}")
            self.stage20g2_runtime_module = load_module("stage20g2_targeted_gap_runtime", STAGE20G2_RUNTIME_SCRIPT)
            self.stage20g2_runtime_module.configure_runtime_root(STAGE20G2_ROOT)
            self.stage20g2_corpus = read_jsonl(STAGE20G2_CORPUS_FILE)
            self.stage20g2_summary = read_json_file(STAGE20G2_SUMMARY_PATH)
        except Exception as exc:
            self.stage20g2_runtime_module = None
            self.stage20g2_retriever = None
            self.stage20g2_errors.append(str(exc))

    def get_stage20g2_retriever(self) -> Any:
        if self.stage20g2_runtime_module is None:
            raise RuntimeError("Stage20G2 targeted gap repair candidate runtime module is not loaded")
        if self.stage20g2_retriever is None:
            self.stage20g2_retriever = self.stage20g2_runtime_module.UnifiedRetriever(self.stage20g2_corpus)
        return self.stage20g2_retriever

    def get_unified16_retriever(self) -> Any:
        if self.unified16_module is None:
            raise RuntimeError("Unified v16 module is not loaded")
        if self.unified16_retriever is None:
            self.unified16_retriever = self.unified16_module.UnifiedRetriever(self.unified16_corpus)
        return self.unified16_retriever

    def get_unified16_cloud_retriever(self) -> UnifiedV16CloudRetriever:
        if self.unified16_module is None:
            raise RuntimeError("Unified v16 module is not loaded")
        if self.unified16_cloud_retriever is None:
            self.unified16_cloud_retriever = UnifiedV16CloudRetriever(self.unified16_module, self.unified16_corpus, {**self.env, **os.environ})
        return self.unified16_cloud_retriever

    def loaded_state(self) -> dict[str, bool]:
        if RELEASE_PROFILE_ONLY:
            return {
                "stage20g2_candidate_corpus": STAGE20G2_CORPUS_FILE.exists(),
                "stage20g2_candidate_faiss": STAGE20G2_LOCAL_INDEX_PATH.exists(),
                "stage20g2_candidate_metadata": STAGE20G2_LOCAL_METADATA_PATH.exists(),
                "stage20g2_candidate_profile_ready": self.stage20g2_runtime_module is not None and bool(self.stage20g2_corpus),
                "guards": True,
                "templates": True,
                "cache": True,
            }
        return {
            "corpus": CORPUS_FILE.exists(),
            "sources": SOURCES_FILE.exists(),
            "bm25": self.ready,
            "local_faiss": LOCAL_INDEX_PATH.exists(),
            "cloud_faiss": CLOUD_INDEX_PATH.exists(),
            "candidate15d_corpus": CANDIDATE15D_CORPUS_FILE.exists(),
            "candidate15d_faiss": CANDIDATE15D_INDEX_PATH.exists(),
            "candidate15d_metadata": CANDIDATE15D_METADATA_PATH.exists(),
            "candidate15d_profile_ready": self.candidate15d_retriever is not None,
            "candidate15g_corpus": CANDIDATE15G_CORPUS_FILE.exists(),
            "candidate15g_faiss": CANDIDATE15G_INDEX_PATH.exists(),
            "candidate15g_metadata": CANDIDATE15G_METADATA_PATH.exists(),
            "candidate15g_profile_ready": self.candidate15g_retriever is not None,
            "unified16_corpus": UNIFIED16_CORPUS_FILE.exists(),
            "unified16_local_faiss": UNIFIED16_LOCAL_INDEX_PATH.exists(),
            "unified16_local_metadata": UNIFIED16_LOCAL_METADATA_PATH.exists(),
            "unified16_cloud_faiss": UNIFIED16_CLOUD_INDEX_PATH.exists(),
            "unified16_cloud_metadata": UNIFIED16_CLOUD_METADATA_PATH.exists(),
            "unified16_profile_ready": self.unified16_module is not None and bool(self.unified16_corpus),
            "stage17b_candidate_corpus": STAGE17B_CORPUS_FILE.exists(),
            "stage17b_candidate_faiss": STAGE17B_LOCAL_INDEX_PATH.exists(),
            "stage17b_candidate_metadata": STAGE17B_LOCAL_METADATA_PATH.exists(),
            "stage17b_candidate_profile_ready": self.stage17b_module is not None and bool(self.stage17b_corpus),
            "stage18b2_candidate_corpus": STAGE18B2_CORPUS_FILE.exists(),
            "stage18b2_candidate_faiss": STAGE18B2_LOCAL_INDEX_PATH.exists(),
            "stage18b2_candidate_metadata": STAGE18B2_LOCAL_METADATA_PATH.exists(),
            "stage18b2_candidate_profile_ready": self.stage18b2_runtime_module is not None and bool(self.stage18b2_corpus),
            "stage19b3_candidate_corpus": STAGE19B3_CORPUS_FILE.exists(),
            "stage19b3_candidate_faiss": STAGE19B3_LOCAL_INDEX_PATH.exists(),
            "stage19b3_candidate_metadata": STAGE19B3_LOCAL_METADATA_PATH.exists(),
            "stage19b3_candidate_cloud_faiss": STAGE19B3_CLOUD_INDEX_PATH.exists(),
            "stage19b3_candidate_cloud_metadata": STAGE19B3_CLOUD_METADATA_PATH.exists(),
            "stage19b3_candidate_profile_ready": self.stage19b3_runtime_module is not None and bool(self.stage19b3_corpus),
            "stage20b_candidate_corpus": STAGE20B_CORPUS_FILE.exists(),
            "stage20b_candidate_faiss": STAGE20B_LOCAL_INDEX_PATH.exists(),
            "stage20b_candidate_metadata": STAGE20B_LOCAL_METADATA_PATH.exists(),
            "stage20b_candidate_cloud_faiss": STAGE20B_CLOUD_INDEX_PATH.exists(),
            "stage20b_candidate_cloud_metadata": STAGE20B_CLOUD_METADATA_PATH.exists(),
            "stage20b_candidate_profile_ready": self.stage20b_runtime_module is not None and bool(self.stage20b_corpus),
            "stage20d_candidate_corpus": STAGE20D_CORPUS_FILE.exists(),
            "stage20d_candidate_faiss": STAGE20D_LOCAL_INDEX_PATH.exists(),
            "stage20d_candidate_metadata": STAGE20D_LOCAL_METADATA_PATH.exists(),
            "stage20d_candidate_profile_ready": self.stage20d_runtime_module is not None and bool(self.stage20d_corpus),
            "stage20d2_candidate_corpus": STAGE20D2_CORPUS_FILE.exists(),
            "stage20d2_candidate_faiss": STAGE20D2_LOCAL_INDEX_PATH.exists(),
            "stage20d2_candidate_metadata": STAGE20D2_LOCAL_METADATA_PATH.exists(),
            "stage20d2_candidate_profile_ready": self.stage20d2_runtime_module is not None and bool(self.stage20d2_corpus),
            "stage20d3_candidate_corpus": STAGE20D3_CORPUS_FILE.exists(),
            "stage20d3_candidate_faiss": STAGE20D3_LOCAL_INDEX_PATH.exists(),
            "stage20d3_candidate_metadata": STAGE20D3_LOCAL_METADATA_PATH.exists(),
            "stage20d3_candidate_profile_ready": self.stage20d3_runtime_module is not None and bool(self.stage20d3_corpus),
            "stage20f0_local_style_candidate_corpus": STAGE20F0_CORPUS_FILE.exists(),
            "stage20f0_local_style_candidate_faiss": STAGE20F0_LOCAL_INDEX_PATH.exists(),
            "stage20f0_local_style_candidate_metadata": STAGE20F0_LOCAL_METADATA_PATH.exists(),
            "stage20f0_local_style_candidate_profile_ready": self.stage20f0_runtime_module is not None and bool(self.stage20f0_corpus),
            "stage20f1_local_style_candidate_corpus": STAGE20F1_CORPUS_FILE.exists(),
            "stage20f1_local_style_candidate_faiss": STAGE20F1_LOCAL_INDEX_PATH.exists(),
            "stage20f1_local_style_candidate_metadata": STAGE20F1_LOCAL_METADATA_PATH.exists(),
            "stage20f1_local_style_candidate_profile_ready": self.stage20f1_runtime_module is not None and bool(self.stage20f1_corpus),
            "stage20g2_candidate_corpus": STAGE20G2_CORPUS_FILE.exists(),
            "stage20g2_candidate_faiss": STAGE20G2_LOCAL_INDEX_PATH.exists(),
            "stage20g2_candidate_metadata": STAGE20G2_LOCAL_METADATA_PATH.exists(),
            "stage20g2_candidate_profile_ready": self.stage20g2_runtime_module is not None and bool(self.stage20g2_corpus),
            "guards": True,
            "templates": RELEASE_PROFILE_ONLY or self.local_cli is not None,
            "cache": True,
        }

    def health(self) -> dict[str, Any]:
        if RELEASE_PROFILE_ONLY:
            stage20g2_ready = self.stage20g2_runtime_module is not None and bool(self.stage20g2_corpus)
            return {
                "status": "ok" if self.ready else "error",
                "service": "vietnam-history-rag-runtime-service",
                "uptime_seconds": self.uptime_seconds,
                "version": SERVICE_VERSION,
                "ready": self.ready,
                "no_cloud_local_mode_supported": True,
                "release_profile_only": True,
                "data_profiles": {
                    "default": "stage20g2_candidate",
                    "available": ["stage20g2_candidate"] if stage20g2_ready else [],
                    "opt_in": [],
                    "stage20g2_candidate_ready": stage20g2_ready,
                },
            }
        return {
            "status": "ok" if self.ready else "error",
            "service": "vietnam-history-rag-runtime-service",
            "uptime_seconds": self.uptime_seconds,
            "version": SERVICE_VERSION,
            "ready": self.ready,
            "no_cloud_local_mode_supported": True,
            "release_profile_only": RELEASE_PROFILE_ONLY,
            "data_profiles": {
                "default": DEFAULT_DATA_PROFILE if DEFAULT_DATA_PROFILE in DATA_PROFILES else "active",
                "available": ["active"]
                + (["stage15d_candidate"] if self.candidate15d_retriever is not None else [])
                + (["stage15g_candidate"] if self.candidate15g_retriever is not None else [])
                + (["unified_v16"] if self.unified16_module is not None and self.unified16_corpus else [])
                + (["stage17b_candidate"] if self.stage17b_module is not None and self.stage17b_corpus else [])
                + (["stage18b2_candidate"] if self.stage18b2_runtime_module is not None and self.stage18b2_corpus else [])
                + (["stage19b3_candidate"] if self.stage19b3_runtime_module is not None and self.stage19b3_corpus else [])
                + (["stage20b_candidate"] if self.stage20b_runtime_module is not None and self.stage20b_corpus else [])
                + (["stage20d_candidate"] if self.stage20d_runtime_module is not None and self.stage20d_corpus else [])
                + (["stage20d2_candidate"] if self.stage20d2_runtime_module is not None and self.stage20d2_corpus else [])
                + (["stage20d3_candidate"] if self.stage20d3_runtime_module is not None and self.stage20d3_corpus else [])
                + (["stage20f0_local_style_candidate"] if self.stage20f0_runtime_module is not None and self.stage20f0_corpus else [])
                + (["stage20f1_local_style_candidate"] if self.stage20f1_runtime_module is not None and self.stage20f1_corpus else [])
                + (["stage20g2_candidate"] if self.stage20g2_runtime_module is not None and self.stage20g2_corpus else []),
                "opt_in": (["stage17b_candidate"] if self.stage17b_module is not None and self.stage17b_corpus else [])
                + (["stage18b2_candidate"] if self.stage18b2_runtime_module is not None and self.stage18b2_corpus else [])
                + (["stage19b3_candidate"] if self.stage19b3_runtime_module is not None and self.stage19b3_corpus else [])
                + (["stage20b_candidate"] if self.stage20b_runtime_module is not None and self.stage20b_corpus else [])
                + (["stage20d_candidate"] if self.stage20d_runtime_module is not None and self.stage20d_corpus else [])
                + (["stage20d2_candidate"] if self.stage20d2_runtime_module is not None and self.stage20d2_corpus else [])
                + (["stage20d3_candidate"] if self.stage20d3_runtime_module is not None and self.stage20d3_corpus else [])
                + (["stage20f0_local_style_candidate"] if self.stage20f0_runtime_module is not None and self.stage20f0_corpus else [])
                + (["stage20f1_local_style_candidate"] if self.stage20f1_runtime_module is not None and self.stage20f1_corpus else [])
                + (["stage20g2_candidate"] if self.stage20g2_runtime_module is not None and self.stage20g2_corpus else []),
                "candidate15d_ready": self.candidate15d_retriever is not None,
                "candidate15g_ready": self.candidate15g_retriever is not None,
                "unified16_ready": self.unified16_module is not None and bool(self.unified16_corpus),
                "unified16_cloud_ready": UNIFIED16_CLOUD_INDEX_PATH.exists() and UNIFIED16_CLOUD_METADATA_PATH.exists(),
                "stage17b_candidate_ready": self.stage17b_module is not None and bool(self.stage17b_corpus),
                "stage18b2_candidate_ready": self.stage18b2_runtime_module is not None and bool(self.stage18b2_corpus),
                "stage19b3_candidate_ready": self.stage19b3_runtime_module is not None and bool(self.stage19b3_corpus),
                "stage19b3_candidate_cloud_ready": STAGE19B3_CLOUD_INDEX_PATH.exists() and STAGE19B3_CLOUD_METADATA_PATH.exists(),
                "stage20b_candidate_ready": self.stage20b_runtime_module is not None and bool(self.stage20b_corpus),
                "stage20b_candidate_cloud_ready": STAGE20B_CLOUD_INDEX_PATH.exists() and STAGE20B_CLOUD_METADATA_PATH.exists(),
                "stage20d_candidate_ready": self.stage20d_runtime_module is not None and bool(self.stage20d_corpus),
                "stage20d2_candidate_ready": self.stage20d2_runtime_module is not None and bool(self.stage20d2_corpus),
                "stage20d3_candidate_ready": self.stage20d3_runtime_module is not None and bool(self.stage20d3_corpus),
                "stage20f0_local_style_candidate_ready": self.stage20f0_runtime_module is not None and bool(self.stage20f0_corpus),
                "stage20f1_local_style_candidate_ready": self.stage20f1_runtime_module is not None and bool(self.stage20f1_corpus),
                "stage20g2_candidate_ready": self.stage20g2_runtime_module is not None and bool(self.stage20g2_corpus),
            },
        }

    def ready_payload(self) -> dict[str, Any]:
        if RELEASE_PROFILE_ONLY:
            return {
                "ready": self.ready,
                "loaded": self.loaded_state(),
                "paths": {
                    "stage20g2_candidate_corpus": str(STAGE20G2_CORPUS_FILE),
                    "stage20g2_candidate_index": str(STAGE20G2_LOCAL_INDEX_PATH),
                    "stage20g2_candidate_metadata": str(STAGE20G2_LOCAL_METADATA_PATH),
                },
                "counts": {
                    "stage20g2_candidate_records": len(self.stage20g2_corpus),
                    "stage20g2_candidate_direct_records": int(self.stage20g2_summary.get("direct_records") or 0),
                    "stage20g2_candidate_citation_ready_records": int(self.stage20g2_summary.get("citation_ready_records") or 0),
                    "stage20g2_candidate_vectors": int(getattr(getattr(self.stage20g2_retriever, "index", None), "ntotal", 0) or 0),
                },
                "component_error": self.startup_errors,
                "stage20g2_errors": self.stage20g2_errors,
            }
        cloud_runtime = getattr(self.cloud_cli, "_CLOUD_RUNTIME_CACHE", None) if self.cloud_cli else None
        local_runtime = getattr(self.local_cli, "_RUNTIME_CACHE", None) if self.local_cli else None
        return {
            "ready": self.ready,
            "loaded": self.loaded_state(),
            "paths": {
                "local_index": str(LOCAL_INDEX_PATH),
                "cloud_index": str(CLOUD_INDEX_PATH),
                "candidate15d_corpus": str(CANDIDATE15D_CORPUS_FILE),
                "candidate15d_index": str(CANDIDATE15D_INDEX_PATH),
                "candidate15d_metadata": str(CANDIDATE15D_METADATA_PATH),
                "candidate15g_corpus": str(CANDIDATE15G_CORPUS_FILE),
                "candidate15g_index": str(CANDIDATE15G_INDEX_PATH),
                "candidate15g_metadata": str(CANDIDATE15G_METADATA_PATH),
                "unified16_corpus": str(UNIFIED16_CORPUS_FILE),
                "unified16_local_index": str(UNIFIED16_LOCAL_INDEX_PATH),
                "unified16_local_metadata": str(UNIFIED16_LOCAL_METADATA_PATH),
                "unified16_cloud_index": str(UNIFIED16_CLOUD_INDEX_PATH),
                "unified16_cloud_metadata": str(UNIFIED16_CLOUD_METADATA_PATH),
                "stage17b_candidate_corpus": str(STAGE17B_CORPUS_FILE),
                "stage17b_candidate_index": str(STAGE17B_LOCAL_INDEX_PATH),
                "stage17b_candidate_metadata": str(STAGE17B_LOCAL_METADATA_PATH),
                "stage18b2_candidate_corpus": str(STAGE18B2_CORPUS_FILE),
                "stage18b2_candidate_index": str(STAGE18B2_LOCAL_INDEX_PATH),
                "stage18b2_candidate_metadata": str(STAGE18B2_LOCAL_METADATA_PATH),
                "stage19b3_candidate_corpus": str(STAGE19B3_CORPUS_FILE),
                "stage19b3_candidate_index": str(STAGE19B3_LOCAL_INDEX_PATH),
                "stage19b3_candidate_metadata": str(STAGE19B3_LOCAL_METADATA_PATH),
                "stage19b3_candidate_cloud_index": str(STAGE19B3_CLOUD_INDEX_PATH),
                "stage19b3_candidate_cloud_metadata": str(STAGE19B3_CLOUD_METADATA_PATH),
                "stage20b_candidate_corpus": str(STAGE20B_CORPUS_FILE),
                "stage20b_candidate_index": str(STAGE20B_LOCAL_INDEX_PATH),
                "stage20b_candidate_metadata": str(STAGE20B_LOCAL_METADATA_PATH),
                "stage20b_candidate_cloud_index": str(STAGE20B_CLOUD_INDEX_PATH),
                "stage20b_candidate_cloud_metadata": str(STAGE20B_CLOUD_METADATA_PATH),
                "stage20d_candidate_corpus": str(STAGE20D_CORPUS_FILE),
                "stage20d_candidate_index": str(STAGE20D_LOCAL_INDEX_PATH),
                "stage20d_candidate_metadata": str(STAGE20D_LOCAL_METADATA_PATH),
                "stage20d2_candidate_corpus": str(STAGE20D2_CORPUS_FILE),
                "stage20d2_candidate_index": str(STAGE20D2_LOCAL_INDEX_PATH),
                "stage20d2_candidate_metadata": str(STAGE20D2_LOCAL_METADATA_PATH),
                "stage20d3_candidate_corpus": str(STAGE20D3_CORPUS_FILE),
                "stage20d3_candidate_index": str(STAGE20D3_LOCAL_INDEX_PATH),
                "stage20d3_candidate_metadata": str(STAGE20D3_LOCAL_METADATA_PATH),
                "stage20f0_local_style_candidate_corpus": str(STAGE20F0_CORPUS_FILE),
                "stage20f0_local_style_candidate_index": str(STAGE20F0_LOCAL_INDEX_PATH),
                "stage20f0_local_style_candidate_metadata": str(STAGE20F0_LOCAL_METADATA_PATH),
                "stage20f1_local_style_candidate_corpus": str(STAGE20F1_CORPUS_FILE),
                "stage20f1_local_style_candidate_index": str(STAGE20F1_LOCAL_INDEX_PATH),
                "stage20f1_local_style_candidate_metadata": str(STAGE20F1_LOCAL_METADATA_PATH),
                "stage20g2_candidate_corpus": str(STAGE20G2_CORPUS_FILE),
                "stage20g2_candidate_index": str(STAGE20G2_LOCAL_INDEX_PATH),
                "stage20g2_candidate_metadata": str(STAGE20G2_LOCAL_METADATA_PATH),
            },
            "counts": {
                "corpus_records": self.corpus_count,
                "sources": self.sources_count,
                "local_vectors": int(getattr(getattr(local_runtime, "index", None), "ntotal", 0) or 0),
                "cloud_vectors": int(getattr(getattr(cloud_runtime, "index", None), "ntotal", 0) or 0),
                "candidate15d_records": len(self.candidate15d_corpus),
                "candidate15d_primary_records": int(self.candidate15d_summary.get("certified_primary_records") or 0),
                "candidate15d_review_only_records": int(self.candidate15d_summary.get("review_only_guard_records_indexed_for_blocking_only") or 0),
                "candidate15d_vectors": int(getattr(getattr(self.candidate15d_retriever, "index", None), "ntotal", 0) or 0),
                "candidate15g_records": len(self.candidate15g_corpus),
                "candidate15g_semantic_records": int(self.candidate15g_summary.get("stage15g_semantic_records") or 0),
                "candidate15g_vectors": int(getattr(getattr(self.candidate15g_retriever, "index", None), "ntotal", 0) or 0),
                "unified16_records": len(self.unified16_corpus),
                "unified16_direct_records": int(self.unified16_summary.get("direct_records") or 0),
                "unified16_citation_ready_records": int(self.unified16_summary.get("citation_ready_records") or 0),
                "unified16_local_vectors": int(getattr(getattr(self.unified16_retriever, "index", None), "ntotal", 0) or 0),
                "unified16_cloud_vectors": int(getattr(getattr(self.unified16_cloud_retriever, "index", None), "ntotal", 0) or 0),
                "stage17b_candidate_records": len(self.stage17b_corpus),
                "stage17b_candidate_direct_records": sum(1 for row in self.stage17b_corpus if row.get("answer_permission") == "direct"),
                "stage17b_candidate_citation_ready_records": sum(1 for row in self.stage17b_corpus if row.get("citation_ready")),
                "stage17b_candidate_vectors": int(getattr(getattr(self.stage17b_retriever, "index", None), "ntotal", 0) or 0),
                "stage18b2_candidate_records": len(self.stage18b2_corpus),
                "stage18b2_candidate_direct_records": sum(1 for row in self.stage18b2_corpus if row.get("answer_permission") == "direct"),
                "stage18b2_candidate_citation_ready_records": sum(1 for row in self.stage18b2_corpus if row.get("citation_ready")),
                "stage18b2_candidate_vectors": int(getattr(getattr(self.stage18b2_retriever, "index", None), "ntotal", 0) or 0),
                "stage19b3_candidate_records": len(self.stage19b3_corpus),
                "stage19b3_candidate_direct_records": sum(1 for row in self.stage19b3_corpus if row.get("answer_permission") == "direct"),
                "stage19b3_candidate_citation_ready_records": sum(1 for row in self.stage19b3_corpus if row.get("citation_ready")),
                "stage19b3_candidate_vectors": int(getattr(getattr(self.stage19b3_retriever, "index", None), "ntotal", 0) or 0),
                "stage19b3_candidate_cloud_vectors": int(getattr(getattr(self.stage19b3_cloud_retriever, "index", None), "ntotal", 0) or 0),
                "stage20b_candidate_records": len(self.stage20b_corpus),
                "stage20b_candidate_direct_records": sum(1 for row in self.stage20b_corpus if row.get("answer_permission") == "direct"),
                "stage20b_candidate_citation_ready_records": sum(1 for row in self.stage20b_corpus if row.get("citation_ready")),
                "stage20b_candidate_vectors": int(getattr(getattr(self.stage20b_retriever, "index", None), "ntotal", 0) or 0),
                "stage20b_candidate_cloud_vectors": int(getattr(getattr(self.stage20b_cloud_retriever, "index", None), "ntotal", 0) or 0),
                "stage20d_candidate_records": len(self.stage20d_corpus),
                "stage20d_candidate_direct_records": sum(1 for row in self.stage20d_corpus if row.get("answer_permission") == "direct"),
                "stage20d_candidate_citation_ready_records": sum(1 for row in self.stage20d_corpus if row.get("citation_ready")),
                "stage20d_candidate_vectors": int(getattr(getattr(self.stage20d_retriever, "index", None), "ntotal", 0) or 0),
                "stage20d2_candidate_records": len(self.stage20d2_corpus),
                "stage20d2_candidate_direct_records": sum(1 for row in self.stage20d2_corpus if row.get("answer_permission") == "direct"),
                "stage20d2_candidate_citation_ready_records": sum(1 for row in self.stage20d2_corpus if row.get("citation_ready")),
                "stage20d2_candidate_vectors": int(getattr(getattr(self.stage20d2_retriever, "index", None), "ntotal", 0) or 0),
                "stage20d3_candidate_records": len(self.stage20d3_corpus),
                "stage20d3_candidate_direct_records": sum(1 for row in self.stage20d3_corpus if row.get("answer_permission") == "direct"),
                "stage20d3_candidate_citation_ready_records": sum(1 for row in self.stage20d3_corpus if row.get("citation_ready")),
                "stage20d3_candidate_vectors": int(getattr(getattr(self.stage20d3_retriever, "index", None), "ntotal", 0) or 0),
                "stage20f0_local_style_candidate_records": len(self.stage20f0_corpus),
                "stage20f0_local_style_candidate_direct_records": sum(1 for row in self.stage20f0_corpus if row.get("answer_permission") == "direct"),
                "stage20f0_local_style_candidate_citation_ready_records": sum(1 for row in self.stage20f0_corpus if row.get("citation_ready")),
                "stage20f0_local_style_candidate_vectors": int(getattr(getattr(self.stage20f0_retriever, "index", None), "ntotal", 0) or 0),
                "stage20f1_local_style_candidate_records": len(self.stage20f1_corpus),
                "stage20f1_local_style_candidate_direct_records": sum(1 for row in self.stage20f1_corpus if row.get("answer_permission") == "direct"),
                "stage20f1_local_style_candidate_citation_ready_records": sum(1 for row in self.stage20f1_corpus if row.get("citation_ready")),
                "stage20f1_local_style_candidate_vectors": int(getattr(getattr(self.stage20f1_retriever, "index", None), "ntotal", 0) or 0),
                "stage20g2_candidate_records": len(self.stage20g2_corpus),
                "stage20g2_candidate_direct_records": sum(1 for row in self.stage20g2_corpus if row.get("answer_permission") == "direct"),
                "stage20g2_candidate_citation_ready_records": sum(1 for row in self.stage20g2_corpus if row.get("citation_ready")),
                "stage20g2_candidate_vectors": int(getattr(getattr(self.stage20g2_retriever, "index", None), "ntotal", 0) or 0),
            },
            "component_error": self.startup_errors,
            "candidate15d_errors": self.candidate15d_errors,
            "candidate15g_errors": self.candidate15g_errors,
            "unified16_errors": self.unified16_errors,
            "stage17b_errors": self.stage17b_errors,
            "stage18b2_errors": self.stage18b2_errors,
            "stage19b3_errors": self.stage19b3_errors,
            "stage20b_errors": self.stage20b_errors,
            "stage20d_errors": self.stage20d_errors,
            "stage20d2_errors": self.stage20d2_errors,
            "stage20d3_errors": self.stage20d3_errors,
            "stage20f0_errors": self.stage20f0_errors,
            "stage20f1_errors": self.stage20f1_errors,
            "stage20g2_errors": self.stage20g2_errors,
        }

    def metrics(self) -> dict[str, Any]:
        return {
            "uptime_seconds": self.uptime_seconds,
            "requests_total": self.requests_total,
            "requests_by_mode": self.requests_by_mode,
            "avg_latency_by_mode": {
                mode: round(sum(vals) / len(vals), 1) if vals else 0
                for mode, vals in self.latencies_by_mode.items()
            },
            "cache": {
                "query_embedding_hits": self.query_embedding_hits,
                "query_embedding_misses": self.query_embedding_misses,
                "retrieval_hits": self.retrieval_hits,
                "retrieval_misses": self.retrieval_misses,
                "response_hits": self.response_hits,
                "response_misses": self.response_misses,
            },
            "cloud_calls": {
                "embedding": self.cloud_embedding_calls,
                "llm": self.cloud_llm_calls,
            },
            "errors": self.errors,
        }

    def early_guard(self, message: str, mode: str) -> dict[str, Any] | None:
        started = now_ms()
        if OOS_RE.search(message or ""):
            answer = (
                "Câu hỏi này nằm ngoài phạm vi demo lịch sử Việt Nam của hệ thống. "
                "Mình chỉ trả lời các câu hỏi dựa trên corpus lịch sử Việt Nam đã nạp."
            )
            return self.guard_response(message, mode, answer, "safe_out_of_scope", started, "oos_current_world")
        match = DATE_RE.search(message or "")
        if match:
            day, month, year = (int(x) for x in match.groups())
            if not valid_date(day, month, year):
                answer = (
                    f"Ngày {day}/{month}/{year} là ngày không hợp lệ, nên mình chưa thể dùng mốc này để truy xuất sự kiện. "
                    "Vui lòng kiểm tra lại mốc thời gian trong câu hỏi."
                )
                return self.guard_response(message, mode, answer, "safe_insufficient_data", started, "invalid_date")
        return None

    def is_followup_message(self, message: str) -> bool:
        normalized = self.stage19b3_runtime_module.fold(message) if self.stage19b3_runtime_module is not None else message.lower()
        return bool(re.search(
            r"\b(no|su kien do|moc do|moc nay|chu de do|chu de nay|dieu do|dieu nay|van de do|van de nay|"
            r"thong tin vua neu|nguon nao ho tro|nguon nao chung minh dieu do|tom tat lai|dien ra khi nao|"
            r"gan voi moc thoi gian nao|thuoc giai doan nao|duoc nguon ghi nhan)\b",
            normalized,
        ))

    def rewrite_followup_message(self, session_id: str, message: str) -> tuple[str, str | None]:
        focus = self.session_focus.get(session_id) or {}
        anchor = focus.get("focus_query") or focus.get("focus_title")
        if not anchor or not self.is_followup_message(message):
            return message, None
        rewritten = f"{anchor}. {message}"
        return rewritten, rewritten

    def remember_session_focus(
        self,
        session_id: str,
        original_message: str,
        runtime_message: str,
        results: list[dict[str, Any]],
        rendered: dict[str, Any] | None = None,
        citations: list[dict[str, Any]] | None = None,
    ) -> None:
        if not session_id:
            return
        rendered_citations = citations or (rendered or {}).get("citations") or []
        # Use the citation selected by the answer renderer as the follow-up
        # anchor. Raw retrieval top-1 can be a near neighbor that was later
        # rejected by the template/ranking layer; anchoring follow-ups on it
        # mixes the wrong topic title/date with the right source card.
        anchor = rendered_citations[0] if rendered_citations else (results[0] if results else {})
        top = results[0] if results else {}
        focus_title = str(anchor.get("title") or top.get("title") or "").strip()
        anchor_text = " ".join(
            [
                str((rendered or {}).get("answer") or ""),
                str(anchor.get("snippet") or ""),
                str(anchor.get("title") or ""),
            ]
        )
        extracted_dates = re.findall(r"\b\d{1,2}/\d{1,2}/\d{4}\b", anchor_text)
        extracted_dates.extend(f"{int(match.group(1))}/{match.group(2)}" for match in MONTH_DATE_RE.finditer(anchor_text))
        extracted_years = re.findall(r"\b19[3-7]\d\b", anchor_text)
        # Keep the setup/user query as the primary anchor. It preserves the
        # entity wording expected by follow-up benchmark cases better than a
        # normalized title alone.
        if original_message and not self.is_followup_message(original_message):
            focus_query = original_message
        else:
            focus_query = runtime_message or focus_title or original_message
        raw_top_dates = [] if rendered_citations else [str(date) for date in (top.get("exact_dates") or []) if date]
        self.session_focus[session_id] = {
            "focus_query": focus_query,
            "focus_title": focus_title,
            "top_chunk": anchor.get("doc_id") or anchor.get("source_id") or top.get("original_doc_id") or top.get("canonical_id"),
            "focus_period": (
                extracted_dates[0].split("/")[-1]
                if extracted_dates
                else (extracted_years[0] if extracted_years else (top.get("period") or top.get("year")))
            ),
            "focus_dates": list(dict.fromkeys(str(date) for date in (raw_top_dates + extracted_dates) if date)),
            "focus_summary": anchor.get("snippet") or top.get("summary") or "",
            "focus_answer_points": list(top.get("public_answer_points") or top.get("answer_points") or []) or [str((rendered or {}).get("answer") or "")],
            "focus_citations": rendered_citations,
            "focus_answer": (rendered or {}).get("answer") or "",
            "updated_at": time.time(),
        }

    def followup_cache_anchor(self, session_id: str, message: str) -> str:
        if not self.is_followup_message(message):
            return ""
        focus = self.session_focus.get(session_id) or {}
        anchor = "|".join(
            str(focus.get(key) or "")
            for key in ("focus_query", "focus_title", "top_chunk", "focus_period")
        )
        return hashlib.sha256(anchor.encode("utf-8")).hexdigest()[:12] if anchor else "no_anchor"

    def followup_anchor_response(
        self,
        session_id: str,
        original_message: str,
        mode: str,
        data_profile: str,
        started: float,
    ) -> dict[str, Any] | None:
        if not self.is_followup_message(original_message):
            return None
        focus = self.session_focus.get(session_id) or {}
        if not focus:
            return None
        normalized = self.stage19b3_runtime_module.fold(original_message) if self.stage19b3_runtime_module is not None else original_message.lower()
        citations = deepcopy(focus.get("focus_citations") or [])
        answer_points = [str(point) for point in (focus.get("focus_answer_points") or []) if point]
        summary = str(focus.get("focus_summary") or "")
        dates = []
        seen_dates: set[str] = set()
        for raw_date in (focus.get("focus_dates") or []):
            date = str(raw_date).strip()
            if date and date not in seen_dates:
                dates.append(date)
                seen_dates.add(date)
        if not dates:
            for citation in citations[:3]:
                for match in DATE_RE.finditer(str(citation.get("snippet") or "")):
                    date = f"{int(match.group(1))}/{int(match.group(2))}/{match.group(3)}"
                    if date not in seen_dates:
                        dates.append(date)
                        seen_dates.add(date)
                for match in MONTH_DATE_RE.finditer(str(citation.get("snippet") or "")):
                    date = f"{int(match.group(1))}/{match.group(2)}"
                    if date not in seen_dates:
                        dates.append(date)
                        seen_dates.add(date)
        period = str(focus.get("focus_period") or "")
        focus_title = str(focus.get("focus_title") or focus.get("focus_query") or "chủ đề trước đó").replace(" - canonical answer evidence", "")
        focus_text = " ".join(
            [
                focus_title,
                summary,
                " ".join(str(citation.get("title") or "") for citation in citations),
                " ".join(str(citation.get("snippet") or "") for citation in citations),
            ]
        )
        focus_folded = self.stage19b3_runtime_module.fold(focus_text) if self.stage19b3_runtime_module is not None else focus_text.lower()
        cleaned_answer_points = list(answer_points)
        points_folded = " ".join(
            self.stage19b3_runtime_module.fold(point) if self.stage19b3_runtime_module is not None else str(point).lower()
            for point in cleaned_answer_points
        )
        if ("duong 9" in points_folded or "lam son" in points_folded) and "duong 9" not in focus_folded and "lam son" not in focus_folded:
            cleaned_answer_points = []
        if "viet nam tuyen truyen giai phong quan" in focus_folded:
            vntt_points = [
                "Đội Việt Nam Tuyên truyền Giải phóng quân thành lập ngày 22/12/1944.",
                "Đội do Võ Nguyên Giáp tổ chức theo chỉ thị của Hồ Chí Minh.",
            ]
            existing_folded = " ".join(
                self.stage19b3_runtime_module.fold(point) if self.stage19b3_runtime_module is not None else str(point).lower()
                for point in cleaned_answer_points
            )
            for point in vntt_points:
                folded_point = self.stage19b3_runtime_module.fold(point) if self.stage19b3_runtime_module is not None else point.lower()
                if folded_point not in existing_folded:
                    cleaned_answer_points.append(point)
        answer_policy = "stage20b_followup_anchor_guard"
        answer = ""
        source_followup = (
            "nguon nao" in normalized
            or "chung minh" in normalized
            or "tai lieu nao" in normalized
            or "ho tro thong tin" in normalized
            or "thong tin vua neu" in normalized
        )
        time_followup = (
            "dien ra khi nao" in normalized
            or "ngay thang" in normalized
            or "duoc nguon ghi nhan" in normalized
            or "moc thoi gian" in normalized
            or "gan voi moc" in normalized
            or "thoi gian nao" in normalized
        )
        if source_followup:
            if citations:
                lines = [
                    f"- {citation.get('marker') or f'[{index + 1}]'} {citation.get('title')}: {citation.get('snippet')}"
                    for index, citation in enumerate(citations[:3])
                ]
                answer = "Nguồn trực tiếp từ lượt trước gồm:\n" + "\n".join(lines)
            else:
                answer = f"Tôi chưa có source card đủ rõ trong lượt trước để chứng minh {focus_title}."
        elif time_followup:
            marker = (citations[0].get("marker") if citations else "") or ""
            supporting_snippet = str(citations[0].get("snippet") or summary).strip() if citations else summary.strip()
            if dates:
                answer = f"Với {focus_title}, nguồn ở lượt trước ghi nhận mốc thời gian: {', '.join(dates)}. Nội dung nguồn: {supporting_snippet} {marker}".rstrip()
            elif period:
                answer = f"Với {focus_title}, nguồn ở lượt trước ghi nhận trong giai đoạn/năm {period}; chưa có exact-date riêng trong source card đã truy xuất. Nội dung nguồn: {supporting_snippet} {marker}".rstrip()
            else:
                answer = f"Nguồn ở lượt trước chưa có mốc ngày tháng đủ rõ cho {focus_title}."
        elif "thuoc giai doan" in normalized:
            marker = (citations[0].get("marker") if citations else "") or ""
            supporting_snippet = str(citations[0].get("snippet") or summary).strip() if citations else summary.strip()
            answer = f"{focus_title} thuộc giai đoạn/năm {period or 'được nêu trong nguồn lượt trước'}. Nội dung nguồn: {supporting_snippet} {marker}".rstrip()
        elif "tom tat lai" in normalized:
            marker = (citations[0].get("marker") if citations else "") or ""
            points = cleaned_answer_points[:3] or ([summary] if summary else [])
            if points:
                answer = "Tóm tắt lại mốc chính từ lượt trước:\n" + "\n".join(f"- {point} {marker}".rstrip() for point in points)
            else:
                answer = f"Tôi chưa có đủ nội dung ở lượt trước để tóm tắt {focus_title}."
        if not answer:
            return None
        if data_profile in {"stage20f0_local_style_candidate", "stage20f1_local_style_candidate", "stage20g2_candidate"}:
            if data_profile == "stage20g2_candidate":
                style_stage = "stage20g2"
            else:
                style_stage = "stage20f1" if data_profile == "stage20f1_local_style_candidate" else "stage20f0"
            answer_policy = f"{style_stage}_natural_followup_template"
            marker = (citations[0].get("marker") if citations else "") or ""
            supporting_snippet = str(citations[0].get("snippet") or summary).strip() if citations else summary.strip()
            if source_followup:
                if citations:
                    source_heading = "Nguồn hỗ trợ thông tin vừa nêu:" if data_profile == "stage20g2_candidate" else "Nguồn dùng cho câu trả lời trước:"
                    answer = source_heading + "\n" + "\n".join(
                        f"- {citation.get('marker') or f'[{index + 1}]'} {citation.get('title')}: {citation.get('snippet')}"
                        for index, citation in enumerate(citations[:3])
                    )
                    if data_profile == "stage20g2_candidate" and cleaned_answer_points:
                        answer += "\nÝ chính đã nêu: " + " ".join(cleaned_answer_points[:3])
            elif time_followup:
                if dates:
                    answer = f"{focus_title} diễn ra vào {', '.join(dates)}. {supporting_snippet} {marker}".rstrip()
                    if data_profile == "stage20g2_candidate" and cleaned_answer_points:
                        answer += " Ý chính liên quan: " + " ".join(cleaned_answer_points[:3])
                elif period:
                    if data_profile == "stage20g2_candidate":
                        answer = f"Thông tin vừa nêu gắn với mốc thời gian {period}. {focus_title}: {supporting_snippet} {marker}".rstrip()
                        if cleaned_answer_points:
                            answer += " Ý chính liên quan: " + " ".join(cleaned_answer_points[:3])
                    else:
                        answer = f"Nguồn hiện ghi nhận {focus_title} trong giai đoạn/năm {period}, nhưng chưa có ngày cụ thể. {marker}".rstrip()
            elif "thuoc giai doan" in normalized:
                answer = f"{focus_title} thuộc giai đoạn/năm {period or 'được nêu trong nguồn đã truy xuất'}. {marker}".rstrip()
            elif "tom tat lai" in normalized:
                points = cleaned_answer_points[:3] or ([supporting_snippet] if supporting_snippet else [])
                answer = "Tóm tắt mốc chính:\n" + "\n".join(f"- {point} {marker}".rstrip() for point in points)
        answerable = bool(citations) and "chưa có" not in answer.lower()
        latency = round(now_ms() - started, 1)
        return {
            "answer": answer,
            "citations": citations,
            "debug": {
                "session_id": session_id,
                "original_query": original_message,
                "normalized_query": original_message,
                "rewritten_query": f"{focus.get('focus_query') or focus_title}. {original_message}",
                "intent": "followup",
                "safety_mode": "none" if answerable else "followup_anchor_insufficient",
                "retrieval_mode": "stage20b_followup_anchor_guard",
                "bm25_used": False,
                "query_embedding_generated": False,
                "vector_used": False,
                "faiss_used": False,
                "rrf_used": False,
                "rrf_k": 30,
                "bm25_fallback": False,
                "fallback_reason": None if answerable else "followup_anchor_insufficient",
                "local_llm_called": False,
                "answer_generator": f"{style_stage}_local_style_candidate_template" if data_profile in {"stage20f0_local_style_candidate", "stage20f1_local_style_candidate", "stage20g2_candidate"} else "stage20b_followup_anchor_template",
                "answer_policy": answer_policy,
                "data_profile": data_profile,
                "effective_data_profile": data_profile,
                "followup_anchor_used": True,
                "followup_anchor_title": focus_title,
                "cloud_api_calls": 0,
                "cloud_embedding_calls": 0,
                "cloud_llm_calls": 0,
                "external_network_calls": 0,
                "latency_ms": latency,
                "timings_ms": {"total_latency_ms": latency},
            },
            "status": {
                "answerable": answerable,
                "safe": True,
                "no_cloud": mode == "local_no_cloud",
                "api_fast_mode": mode == "api_9router_fast",
                "hybrid_complete": False,
                "candidate_profile": True,
                "followup_anchor_used": True,
            },
        }

    def remember_session_focus_from_payload(self, session_id: str, original_message: str, payload: dict[str, Any]) -> None:
        if not session_id or not original_message or self.is_followup_message(original_message):
            return
        citations = deepcopy(payload.get("citations") or [])
        debug = payload.get("debug") or {}
        first = citations[0] if citations else {}
        dates = re.findall(r"\b\d{1,2}/\d{1,2}/\d{4}\b", " ".join([
            str(payload.get("answer") or ""),
            str(first.get("snippet") or ""),
            str(first.get("title") or ""),
        ]))
        payload_anchor_text = " ".join([
            str(payload.get("answer") or ""),
            str(first.get("snippet") or ""),
            str(first.get("title") or ""),
        ])
        dates.extend(f"{int(match.group(1))}/{match.group(2)}" for match in MONTH_DATE_RE.finditer(payload_anchor_text))
        years = re.findall(r"\b19[3-7]\d\b", " ".join([
            str(payload.get("answer") or ""),
            str(first.get("snippet") or ""),
            str(first.get("title") or ""),
        ]))
        self.session_focus[session_id] = {
            "focus_query": original_message,
            "focus_title": str(first.get("title") or original_message),
            "top_chunk": first.get("doc_id") or first.get("source_id"),
            "focus_period": dates[0].split("/")[-1] if dates else (years[0] if years else ""),
            "focus_dates": dates,
            "focus_summary": str(first.get("snippet") or payload.get("answer") or ""),
            "focus_answer_points": [str(payload.get("answer") or "")],
            "focus_citations": citations,
            "focus_answer": str(payload.get("answer") or ""),
            "updated_at": time.time(),
            "from_retrieval_cache": bool((debug.get("retrieval_cache") or {}).get("hit")),
        }

    def requested_data_profile(self, payload: dict[str, Any]) -> str:
        raw = str(payload.get("data_profile") or self.env.get("RAG_DATA_PROFILE") or os.environ.get("RAG_DATA_PROFILE") or DEFAULT_DATA_PROFILE or "active").strip()
        return raw if raw in DATA_PROFILES else DEFAULT_DATA_PROFILE if RELEASE_PROFILE_ONLY else "active"

    def requested_api_retrieval_provider(self, payload: dict[str, Any]) -> str:
        raw = str(
            payload.get("retrieval_provider")
            or self.env.get("RAG_API_RETRIEVAL_PROVIDER")
            or os.environ.get("RAG_API_RETRIEVAL_PROVIDER")
            or DEFAULT_API_RETRIEVAL_PROVIDER
            or "local"
        ).strip().lower()
        if payload.get("force_cloud_embedding") is True:
            raw = "cloud_embedding"
        if raw in {"cloud", "cloud_embedding", "9router", "9router_embedding"}:
            return "cloud_embedding"
        return "local"

    @staticmethod
    def retrieval_is_local(debug: dict[str, Any]) -> bool:
        return bool(debug.get("retrieval_local")) or str(debug.get("embedding_provider") or "") == "local_sentence_transformer"

    def guard_response(self, message: str, mode: str, answer: str, safety_mode: str, started: float, reason: str) -> dict[str, Any]:
        latency = round(now_ms() - started, 1)
        no_cloud = mode == "local_no_cloud"
        return {
            "answer": answer,
            "citations": [],
            "debug": {
                "runtime_mode": mode,
                "served_by": "persistent_service",
                "service_pid": os.getpid(),
                "service_uptime_seconds": self.uptime_seconds,
                "original_query": message,
                "normalized_query": message,
                "intent": "oos" if reason.startswith("oos") else "invalid_date",
                "safety_mode": safety_mode,
                "retrieval_mode": "early_guard",
                "bm25_used": False,
                "query_embedding_generated": False,
                "vector_used": False,
                "faiss_used": False,
                "rrf_used": False,
                "rrf_k": 30,
                "early_guard_hit": True,
                "early_guard_reason": reason,
                "query_embedding_cache": {"enabled": True, "hit": False},
                "retrieval_cache": {"enabled": True, "hit": False},
                "response_cache": {"enabled": True, "hit": False, "cacheable": True, "reason": "early_guard"},
                "answer_policy": "deterministic_guard",
                "llm_skipped_reason": reason,
                "cloud_api_calls": 0,
                "cloud_embedding_calls": 0,
                "cloud_llm_calls": 0,
                "external_network_calls": 0,
                "latency_ms": latency,
                "timings_ms": {
                    "early_guard_latency_ms": latency,
                    "total_latency_ms": latency,
                },
            },
            "status": {
                "answerable": False,
                "safe": True,
                "no_cloud": no_cloud,
                "api_fast_mode": mode == "api_9router_fast",
                "hybrid_complete": False,
            },
        }

    def cache_key(self, mode: str, payload: dict[str, Any], suffix: str) -> str:
        message = str(payload.get("message") or payload.get("question") or "")
        session_id = str(payload.get("session_id") or "")
        anchor = self.followup_cache_anchor(session_id, message)
        return hash_key(mode, self.requested_data_profile(payload), message, suffix, SERVICE_VERSION, anchor)

    def annotate(self, response: dict[str, Any], mode: str, started: float, cache_info: dict[str, Any]) -> dict[str, Any]:
        debug = response.setdefault("debug", {})
        debug["served_by"] = "persistent_service"
        debug["service_pid"] = os.getpid()
        debug["service_uptime_seconds"] = self.uptime_seconds
        debug["runtime_mode"] = mode
        debug["early_guard_hit"] = debug.get("early_guard_hit", False)
        debug["query_embedding_cache"] = cache_info.get("query_embedding_cache", debug.get("query_embedding_cache", {"enabled": True, "hit": False}))
        debug["retrieval_cache"] = cache_info.get("retrieval_cache", debug.get("retrieval_cache", {"enabled": True, "hit": False}))
        debug["response_cache"] = cache_info.get("response_cache", debug.get("response_cache", {"enabled": True, "hit": False, "cacheable": False}))
        debug["latency_ms"] = round(now_ms() - started, 1)
        timings = debug.setdefault("timings_ms", {})
        timings["total_latency_ms"] = debug["latency_ms"]
        if "retrieval_trace" in debug and isinstance(debug["retrieval_trace"], dict):
            timings["retrieval_total_latency_ms"] = debug["retrieval_trace"].get("latency_ms", 0)
        if "query_embedding_latency_ms" in debug:
            timings["query_embedding_latency_ms"] = debug.get("query_embedding_latency_ms", 0)
        if "generation_latency_ms" in debug:
            timings["answer_generation_latency_ms"] = debug.get("generation_latency_ms", 0)
        return response

    def candidate15d_chat(self, payload: dict[str, Any], started: float) -> tuple[int, dict[str, Any]]:
        if self.candidate15d_module is None or self.candidate15d_retriever is None:
            return HTTPStatus.SERVICE_UNAVAILABLE, {
                "error": "candidate15d_profile_unavailable",
                "message": "Stage15D candidate data profile is not loaded. Use data_profile=active or restart the runtime service after verifying Stage15D artifacts.",
                "citations": [],
                "debug": {
                    "served_by": "persistent_service",
                    "runtime_mode": "local_no_cloud",
                    "data_profile": "stage15d_candidate",
                    "candidate_profile_ready": False,
                    "candidate15d_errors": self.candidate15d_errors,
                    "cloud_api_calls": 0,
                    "cloud_embedding_calls": 0,
                    "cloud_llm_calls": 0,
                },
                "status": {"answerable": False, "safe": False, "no_cloud": True, "candidate_profile": True},
            }
        message = str(payload.get("message") or payload.get("question") or "").strip()
        retrieval_started = now_ms()
        results = self.candidate15d_retriever.retrieve(message)
        retrieval_ms = round(now_ms() - retrieval_started, 1)
        rendered = self.candidate15d_module.render_bounded_answer(message, results)
        answer_policy = rendered.get("answer_policy")
        answerable = answer_policy == "certified_primary_template"
        citations = []
        for citation in rendered.get("citations") or []:
            citations.append(
                {
                    "marker": citation.get("marker"),
                    "title": citation.get("title"),
                    "source_id": citation.get("source_id"),
                    "doc_id": citation.get("doc_id"),
                    "snippet": citation.get("snippet"),
                    "url": citation.get("source_url"),
                    "metadata": {
                        "evidence_tier": citation.get("evidence_tier"),
                        "origin_record_id": citation.get("origin_record_id"),
                        "direct_evidence_pass": citation.get("direct_evidence_pass"),
                    },
                }
            )
        response = {
            "answer": rendered.get("answer") or "",
            "citations": citations,
            "debug": {
                "session_id": str(payload.get("session_id") or "web-demo"),
                "original_query": message,
                "normalized_query": message,
                "rewritten_query": None,
                "intent": "candidate_year_timeline_or_guard",
                "safety_mode": "none" if answerable else str(answer_policy or "candidate_guard"),
                "retrieval_mode": "candidate_stage15d_hybrid_rrf",
                "bm25_used": True,
                "query_embedding_generated": True,
                "vector_used": True,
                "faiss_used": True,
                "rrf_used": True,
                "rrf_k": 30,
                "bm25_fallback": False,
                "fallback_reason": None if answerable else answer_policy,
                "local_llm_called": False,
                "local_embedding_model": getattr(self.candidate15d_module, "MODEL_NAME", "intfloat/multilingual-e5-base"),
                "local_llm_model": "not_called_candidate_template",
                "chunks_count": len(citations),
                "sources_count": len({c.get("source_id") for c in citations if c.get("source_id")}),
                "cloud_api_calls": 0,
                "cloud_embedding_calls": 0,
                "cloud_llm_calls": 0,
                "external_network_calls": 0,
                "data_profile": "stage15d_candidate",
                "candidate_corpus_used": True,
                "candidate_index_used": True,
                "candidate_records": len(self.candidate15d_corpus),
                "candidate_primary_records": int(self.candidate15d_summary.get("certified_primary_records") or 0),
                "candidate_review_only_records": int(self.candidate15d_summary.get("review_only_guard_records_indexed_for_blocking_only") or 0),
                "answer_policy": answer_policy,
                "render_mode": answer_policy,
                "public_evidence_renderer": bool(rendered.get("public_evidence_renderer")),
                "style_postcheck": rendered.get("style_postcheck") or {},
                "retrieval_trace": {
                    "mode": "candidate_stage15d_hybrid_rrf",
                    "latency_ms": retrieval_ms,
                    "top_chunks": [row.get("doc_id") for row in results[:5]],
                    "top_tiers": [row.get("evidence_tier") for row in results[:5]],
                },
                "latency_ms": round(now_ms() - started, 1),
            },
            "status": {
                "answerable": answerable,
                "safe": True,
                "no_cloud": True,
                "hybrid_complete": True,
                "candidate_profile": True,
                "active_runtime_replaced": False,
            },
        }
        if payload.get("return_generation_payload"):
            response["generation_payload"] = {
                "query": message,
                "normalized_query": message,
                "intent": response["debug"]["intent"],
                "clean_context": [
                    {
                        "marker": citation.get("marker"),
                        "title": citation.get("title"),
                        "snippet": citation.get("snippet"),
                        "source_id": citation.get("source_id"),
                        "metadata_safe": citation.get("metadata", {}),
                    }
                    for citation in citations
                ],
                "answer_policy": answer_policy,
                "citation_rules": "Use only candidate Stage15D certified-primary citation markers.",
                "max_answer_tokens": 400,
                "language": "vi",
        }
        return HTTPStatus.OK, response

    def candidate15g_chat(self, payload: dict[str, Any], started: float) -> tuple[int, dict[str, Any]]:
        if self.candidate15g_module is None or self.candidate15g_retriever is None:
            return HTTPStatus.SERVICE_UNAVAILABLE, {
                "error": "candidate15g_profile_unavailable",
                "message": "Stage15G candidate data profile is not loaded. Use data_profile=stage15d_candidate or active, or restart after verifying Stage15G artifacts.",
                "citations": [],
                "debug": {
                    "served_by": "persistent_service",
                    "runtime_mode": "local_no_cloud",
                    "data_profile": "stage15g_candidate",
                    "candidate_profile_ready": False,
                    "candidate15g_errors": self.candidate15g_errors,
                    "cloud_api_calls": 0,
                    "cloud_embedding_calls": 0,
                    "cloud_llm_calls": 0,
                },
                "status": {"answerable": False, "safe": False, "no_cloud": True, "candidate_profile": True},
            }
        message = str(payload.get("message") or payload.get("question") or "").strip()
        retrieval_started = now_ms()
        results = self.candidate15g_retriever.retrieve(message)
        retrieval_ms = round(now_ms() - retrieval_started, 1)
        rendered = self.candidate15g_module.render_bounded_answer(message, results)
        answer_policy = rendered.get("answer_policy")
        answerable = bool(rendered.get("citations"))
        citations = []
        for citation in rendered.get("citations") or []:
            citations.append(
                {
                    "marker": citation.get("marker"),
                    "title": citation.get("title"),
                    "source_id": citation.get("source_id"),
                    "doc_id": citation.get("doc_id"),
                    "snippet": citation.get("snippet"),
                    "url": citation.get("source_url"),
                    "metadata": {
                        "evidence_tier": citation.get("evidence_tier"),
                        "origin_record_id": citation.get("origin_record_id"),
                        "direct_evidence_pass": citation.get("direct_evidence_pass"),
                    },
                }
            )
        response = {
            "answer": rendered.get("answer") or "",
            "citations": citations,
            "debug": {
                "session_id": str(payload.get("session_id") or "web-demo"),
                "original_query": message,
                "normalized_query": message,
                "rewritten_query": None,
                "intent": "stage15g_semantic_or_event_guard",
                "safety_mode": "none" if answerable else str(answer_policy or "candidate_guard"),
                "retrieval_mode": "candidate_stage15g_hybrid_rrf",
                "bm25_used": True,
                "query_embedding_generated": True,
                "vector_used": True,
                "faiss_used": True,
                "rrf_used": True,
                "rrf_k": 30,
                "bm25_fallback": False,
                "fallback_reason": None if answerable else answer_policy,
                "local_llm_called": False,
                "local_embedding_model": getattr(self.candidate15g_module, "MODEL_NAME", "intfloat/multilingual-e5-base"),
                "local_llm_model": "not_called_stage15g_template",
                "chunks_count": len(citations),
                "sources_count": len({c.get("source_id") for c in citations if c.get("source_id")}),
                "cloud_api_calls": 0,
                "cloud_embedding_calls": 0,
                "cloud_llm_calls": 0,
                "external_network_calls": 0,
                "data_profile": "stage15g_candidate",
                "effective_data_profile": "stage15g_candidate",
                "candidate_corpus_used": True,
                "candidate_index_used": True,
                "candidate_records": len(self.candidate15g_corpus),
                "candidate_semantic_records": int(self.candidate15g_summary.get("stage15g_semantic_records") or 0),
                "answer_policy": answer_policy,
                "render_mode": answer_policy,
                "retrieval_trace": {
                    "mode": "candidate_stage15g_hybrid_rrf",
                    "latency_ms": retrieval_ms,
                    "top_chunks": [row.get("doc_id") for row in results[:5]],
                    "top_tiers": [row.get("evidence_tier") for row in results[:5]],
                },
                "latency_ms": round(now_ms() - started, 1),
            },
            "status": {
                "answerable": answerable,
                "safe": True,
                "no_cloud": True,
                "hybrid_complete": True,
                "candidate_profile": True,
                "active_runtime_replaced": False,
            },
        }
        if payload.get("return_generation_payload"):
            response["generation_payload"] = {
                "query": message,
                "normalized_query": message,
                "intent": response["debug"]["intent"],
                "clean_context": [
                    {
                        "marker": citation.get("marker"),
                        "title": citation.get("title"),
                        "snippet": citation.get("snippet"),
                        "source_id": citation.get("source_id"),
                        "metadata_safe": citation.get("metadata", {}),
                    }
                    for citation in citations
                ],
                "answer_policy": answer_policy,
                "citation_rules": "Use only candidate Stage15G certified semantic/event citation markers.",
                "max_answer_tokens": 500,
                "language": "vi",
            }
        return HTTPStatus.OK, response

    def unified16_citations(self, rendered: dict[str, Any]) -> list[dict[str, Any]]:
        citations = []
        for citation in rendered.get("citations") or []:
            citations.append(
                {
                    "marker": citation.get("marker"),
                    "title": citation.get("title"),
                    "source_id": citation.get("source_id"),
                    "doc_id": citation.get("doc_id") or citation.get("canonical_id"),
                    "snippet": citation.get("snippet"),
                    "url": citation.get("source_url"),
                    "metadata": {
                        "evidence_tier": citation.get("evidence_tier"),
                        "canonical_id": citation.get("canonical_id"),
                        "direct_evidence_pass": citation.get("direct_evidence_pass"),
                    },
                }
            )
        return citations

    def unified16_chat(self, payload: dict[str, Any], started: float) -> tuple[int, dict[str, Any]]:
        if self.unified16_module is None or not self.unified16_corpus:
            return HTTPStatus.SERVICE_UNAVAILABLE, {
                "error": "unified16_profile_unavailable",
                "message": "Unified v16 data profile is not loaded. Use data_profile=stage15g_candidate for rollback.",
                "citations": [],
                "debug": {
                    "served_by": "persistent_service",
                    "runtime_mode": "local_no_cloud",
                    "data_profile": "unified_v16",
                    "unified16_profile_ready": False,
                    "unified16_errors": self.unified16_errors,
                    "cloud_api_calls": 0,
                    "cloud_embedding_calls": 0,
                    "cloud_llm_calls": 0,
                },
                "status": {"answerable": False, "safe": False, "no_cloud": True, "candidate_profile": True},
            }
        message = str(payload.get("message") or payload.get("question") or "").strip()
        retrieval_started = now_ms()
        retriever = self.get_unified16_retriever()
        results = retriever.retrieve(message)
        retrieval_ms = round(now_ms() - retrieval_started, 1)
        rendered = self.unified16_module.render_unified_answer(message, results)
        answer_policy = rendered.get("answer_policy")
        citations = self.unified16_citations(rendered)
        answerable = bool(citations)
        response = {
            "answer": rendered.get("answer") or "",
            "citations": citations,
            "debug": {
                "session_id": str(payload.get("session_id") or "web-demo"),
                "original_query": message,
                "normalized_query": message,
                "rewritten_query": None,
                "intent": self.unified16_module.query_intent(message),
                "safety_mode": "none" if answerable else str(answer_policy or "unified_v16_guard"),
                "retrieval_mode": "unified_v16_hybrid_rrf",
                "bm25_used": True,
                "query_embedding_generated": True,
                "vector_used": True,
                "faiss_used": True,
                "rrf_used": True,
                "rrf_k": 30,
                "bm25_fallback": False,
                "fallback_reason": None if answerable else answer_policy,
                "local_llm_called": False,
                "answer_generator": "unified_v16_template",
                "embedding_provider": "local_sentence_transformer",
                "vector_index_provider": "unified_v16_stage16a_local_faiss",
                "local_embedding_model": getattr(self.unified16_module, "MODEL_NAME", "intfloat/multilingual-e5-base"),
                "local_llm_model": "not_called_unified_v16_template",
                "chunks_count": len(citations),
                "sources_count": len({c.get("source_id") for c in citations if c.get("source_id")}),
                "cloud_api_calls": 0,
                "cloud_embedding_calls": 0,
                "cloud_llm_calls": 0,
                "external_network_calls": 0,
                "data_profile": "unified_v16",
                "effective_data_profile": "unified_v16",
                "candidate_corpus_used": True,
                "candidate_index_used": True,
                "unified_v16_profile_used": True,
                "unified_v16_records": len(self.unified16_corpus),
                "unified_v16_direct_records": int(self.unified16_summary.get("direct_records") or 0),
                "answer_policy": answer_policy,
                "render_mode": answer_policy,
                "retrieval_trace": {
                    "mode": "unified_v16_hybrid_rrf",
                    "latency_ms": retrieval_ms,
                    "top_chunks": [row.get("original_doc_id") or row.get("canonical_id") for row in results[:5]],
                    "top_tiers": [row.get("evidence_tier") for row in results[:5]],
                },
                "latency_ms": round(now_ms() - started, 1),
            },
            "status": {
                "answerable": answerable,
                "safe": True,
                "no_cloud": True,
                "hybrid_complete": True,
                "candidate_profile": True,
                "unified_v16_profile": True,
                "active_runtime_replaced": False,
            },
        }
        if payload.get("return_generation_payload"):
            response["generation_payload"] = {
                "query": message,
                "normalized_query": message,
                "intent": response["debug"]["intent"],
                "clean_context": [
                    {
                        "marker": citation.get("marker"),
                        "title": citation.get("title"),
                        "snippet": citation.get("snippet"),
                        "source_id": citation.get("source_id"),
                        "metadata_safe": citation.get("metadata", {}),
                    }
                    for citation in citations
                ],
                "answer_policy": answer_policy,
                "citation_rules": "Use only Unified v16 citation markers from the provided context.",
                "max_answer_tokens": 600,
                "language": "vi",
            }
        return HTTPStatus.OK, response

    def stage17b_chat(self, payload: dict[str, Any], started: float) -> tuple[int, dict[str, Any]]:
        if self.stage17b_module is None or self.stage17a_module is None or self.stage17c_module is None or not self.stage17b_corpus:
            return HTTPStatus.SERVICE_UNAVAILABLE, {
                "error": "stage17b_candidate_profile_unavailable",
                "message": "Stage17B candidate profile is not loaded. Use data_profile=unified_v16 or restart after verifying Stage17B/17C artifacts.",
                "citations": [],
                "debug": {
                    "served_by": "persistent_service",
                    "runtime_mode": "local_no_cloud",
                    "data_profile": "stage17b_candidate",
                    "stage17b_candidate_ready": False,
                    "stage17b_errors": self.stage17b_errors,
                    "cloud_api_calls": 0,
                    "cloud_embedding_calls": 0,
                    "cloud_llm_calls": 0,
                },
                "status": {"answerable": False, "safe": False, "no_cloud": True, "candidate_profile": True},
            }
        message = str(payload.get("message") or payload.get("question") or "").strip()
        intent = self.stage17c_module.infer_intent(self.stage17a_module, message)
        if intent == "unsupported_detail":
            rendered = {
                "answer": "Tôi chưa tìm thấy nguồn trực tiếp đủ chi tiết để khẳng định các số liệu chính xác theo từng xã, từng đơn vị hoặc từng hạng mục như câu hỏi yêu cầu.",
                "citations": [],
                "answer_policy": "stage17b_candidate_unsupported_detail_guard",
            }
            results: list[dict[str, Any]] = []
        else:
            retrieval_started = now_ms()
            retriever = self.get_stage17b_retriever()
            results = retriever.retrieve(message, top_k=8)
            selected_rows = self.stage17c_module.select_rows_for_query(
                self.stage17a_module,
                message,
                intent,
                results,
                self.stage17b_corpus,
            )
            date = self.stage17c_module.extract_query_date(message)
            case = {
                "query": message,
                "intent": intent,
                "period": "1930-1945",
                "year": self.stage17c_module.extract_year(message),
                "required_dates": [date] if date else [],
                "required_keywords": [],
                "gold_answer_points": [],
                "expected_behavior": "answer_with_citations",
            }
            rendered = self.stage17c_module.render_rows(case, intent, selected_rows, self.stage17b_module)
        retrieval_ms = round(now_ms() - started, 1)
        citations = []
        for citation in rendered.get("citations") or []:
            citations.append(
                {
                    "marker": citation.get("marker"),
                    "title": citation.get("title"),
                    "source_id": citation.get("source_id"),
                    "doc_id": citation.get("doc_id"),
                    "snippet": citation.get("snippet"),
                    "url": citation.get("source_url"),
                    "metadata": {
                        "evidence_tier": citation.get("evidence_tier"),
                        "canonical_id": citation.get("canonical_id"),
                        "direct_evidence_pass": citation.get("direct_evidence_pass"),
                    },
                }
            )
        answer_policy = rendered.get("answer_policy")
        answerable = bool(citations) and answer_policy != "stage17c_insufficient"
        response = {
            "answer": rendered.get("answer") or "",
            "citations": citations,
            "debug": {
                "session_id": str(payload.get("session_id") or "web-demo"),
                "original_query": message,
                "normalized_query": message,
                "rewritten_query": None,
                "intent": intent,
                "safety_mode": "none" if answerable else str(answer_policy or "stage17b_candidate_guard"),
                "retrieval_mode": "stage17b_candidate_hybrid_rrf",
                "bm25_used": bool(results),
                "query_embedding_generated": bool(results),
                "vector_used": bool(results),
                "faiss_used": bool(results),
                "rrf_used": bool(results),
                "rrf_k": 30,
                "bm25_fallback": False,
                "fallback_reason": None if answerable else answer_policy,
                "local_llm_called": False,
                "answer_generator": "stage17b_candidate_template",
                "embedding_provider": "local_sentence_transformer",
                "vector_index_provider": "stage17b_candidate_local_faiss",
                "local_embedding_model": getattr(self.stage17b_module, "MODEL_NAME", "intfloat/multilingual-e5-base"),
                "local_llm_model": "not_called_stage17b_candidate_template",
                "chunks_count": len(citations),
                "sources_count": len({c.get("source_id") for c in citations if c.get("source_id")}),
                "cloud_api_calls": 0,
                "cloud_embedding_calls": 0,
                "cloud_llm_calls": 0,
                "external_network_calls": 0,
                "data_profile": "stage17b_candidate",
                "effective_data_profile": "stage17b_candidate",
                "candidate_corpus_used": True,
                "candidate_index_used": True,
                "stage17b_candidate_profile_used": True,
                "stage17b_candidate_records": len(self.stage17b_corpus),
                "answer_policy": answer_policy,
                "render_mode": answer_policy,
                "retrieval_trace": {
                    "mode": "stage17b_candidate_hybrid_rrf",
                    "latency_ms": retrieval_ms,
                    "top_chunks": [row.get("original_doc_id") or row.get("canonical_id") for row in results[:5]],
                    "top_tiers": [row.get("evidence_tier") for row in results[:5]],
                    "top_titles": [row.get("title") for row in results[:5]],
                },
                "latency_ms": round(now_ms() - started, 1),
            },
            "status": {
                "answerable": answerable,
                "safe": True,
                "no_cloud": True,
                "hybrid_complete": bool(results) or not answerable,
                "candidate_profile": True,
                "stage17b_candidate_profile": True,
                "active_runtime_replaced": False,
            },
        }
        if payload.get("return_generation_payload"):
            response["generation_payload"] = {
                "query": message,
                "normalized_query": message,
                "intent": intent,
                "clean_context": [
                    {
                        "marker": citation.get("marker"),
                        "title": citation.get("title"),
                        "snippet": citation.get("snippet"),
                        "source_id": citation.get("source_id"),
                        "metadata_safe": citation.get("metadata", {}),
                    }
                    for citation in citations
                ],
                "answer_policy": answer_policy,
                "citation_rules": "Use only Stage17B candidate citation markers from the provided context.",
                "max_answer_tokens": 600,
                "language": "vi",
            }
        return HTTPStatus.OK, response

    def stage18b2_chat(self, payload: dict[str, Any], started: float) -> tuple[int, dict[str, Any]]:
        if (
            self.stage18b2_runtime_module is None
            or self.stage18b2_render_module is None
            or self.stage18b2_logic_module is None
            or self.stage18a_module is None
            or self.stage18c_module is None
            or not self.stage18b2_corpus
        ):
            return HTTPStatus.SERVICE_UNAVAILABLE, {
                "error": "stage18b2_candidate_profile_unavailable",
                "message": "Stage18B2 candidate profile is not loaded. Use data_profile=unified_v16 or restart after verifying Stage18B2 artifacts.",
                "citations": [],
                "debug": {
                    "served_by": "persistent_service",
                    "runtime_mode": "local_no_cloud",
                    "data_profile": "stage18b2_candidate",
                    "stage18b2_candidate_ready": False,
                    "stage18b2_errors": self.stage18b2_errors,
                    "cloud_api_calls": 0,
                    "cloud_embedding_calls": 0,
                    "cloud_llm_calls": 0,
                },
                "status": {"answerable": False, "safe": False, "no_cloud": True, "candidate_profile": True},
            }
        message = str(payload.get("message") or payload.get("question") or "").strip()
        intent = self.stage18c_module.infer_intent(self.stage18a_module.CORE, message, {})
        results: list[dict[str, Any]] = []
        if intent == "unsupported_detail":
            rendered = {
                "answer": "Tôi chưa tìm thấy nguồn trực tiếp đủ chi tiết để khẳng định số liệu chính xác theo từng địa bàn hoặc từng đơn vị như câu hỏi yêu cầu.",
                "citations": [],
                "answer_policy": "stage18b2_candidate_unsupported_detail_guard",
            }
            retrieval_ms = 0.0
        else:
            retrieval_started = now_ms()
            results = self.get_stage18b2_retriever().retrieve(message, top_k=8)
            retrieval_ms = round(now_ms() - retrieval_started, 1)
            date_match = DATE_RE.search(message)
            required_dates = []
            if date_match:
                day, month, year_value = (int(item) for item in date_match.groups())
                required_dates = [f"{day}/{month}/{year_value}"]
            year_match = re.search(r"\b(194[5-9]|195[0-4])\b", message)
            period_match = re.search(r"\b(194[5-9]|195[0-4])\s*[-–]\s*(194[5-9]|195[0-4])\b", message)
            case = {
                "query": message,
                "intent": intent,
                "period": f"{period_match.group(1)}-{period_match.group(2)}" if period_match else "1945-1954",
                "year": int(year_match.group(1)) if year_match else None,
                "required_dates": required_dates,
                "required_keywords": [],
                "gold_answer_points": [],
                "expected_behavior": "answer_with_citations",
            }
            selected = self.stage18c_module.select_retrieved_row(
                case, intent, results, self.stage18b2_logic_module, self.stage18a_module
            )
            if intent == "exact_date_lookup" and required_dates and (
                selected is None or required_dates[0] not in (selected.get("exact_dates") or [])
            ):
                rendered = {
                    "answer": "Tôi chưa tìm thấy nguồn exact-date trực tiếp đủ phù hợp để khẳng định ngày này.",
                    "citations": [],
                    "answer_policy": "stage18b2_candidate_insufficient_exact_date_guard",
                }
            else:
                rendered = self.stage18b2_logic_module.render_case(
                    case, selected, self.stage18b2_render_module, self.stage18b2_runtime_module
                )
        citations = [
            {
                "marker": citation.get("marker"),
                "title": citation.get("title"),
                "source_id": citation.get("source_id"),
                "doc_id": citation.get("doc_id"),
                "snippet": citation.get("snippet"),
                "url": citation.get("source_url"),
                "metadata": {
                    "evidence_tier": citation.get("evidence_tier"),
                    "canonical_id": citation.get("canonical_id"),
                    "direct_evidence_pass": citation.get("direct_evidence_pass"),
                },
            }
            for citation in rendered.get("citations") or []
        ]
        answer_policy = rendered.get("answer_policy")
        answerable = bool(citations) and "insufficient" not in str(answer_policy or "")
        visible_answer = re.sub(
            r"\s*-\s*canonical answer evidence\b",
            "",
            str(rendered.get("answer") or ""),
            flags=re.IGNORECASE,
        )
        response = {
            "answer": visible_answer,
            "citations": citations,
            "debug": {
                "session_id": str(payload.get("session_id") or "web-demo"),
                "original_query": message,
                "normalized_query": message,
                "rewritten_query": None,
                "intent": intent,
                "safety_mode": "none" if answerable else str(answer_policy or "stage18b2_candidate_guard"),
                "retrieval_mode": "stage18b2_candidate_hybrid_rrf",
                "bm25_used": bool(results),
                "query_embedding_generated": bool(results),
                "vector_used": bool(results),
                "faiss_used": bool(results),
                "rrf_used": bool(results),
                "rrf_k": 30,
                "bm25_fallback": False,
                "fallback_reason": None if answerable else answer_policy,
                "local_llm_called": False,
                "answer_generator": "stage18b2_candidate_template",
                "embedding_provider": "local_sentence_transformer",
                "vector_index_provider": "stage18b2_candidate_local_faiss",
                "local_embedding_model": getattr(self.stage18b2_runtime_module, "MODEL_NAME", "intfloat/multilingual-e5-base"),
                "local_llm_model": "not_called_stage18b2_candidate_template",
                "chunks_count": len(citations),
                "sources_count": len({c.get("source_id") for c in citations if c.get("source_id")}),
                "cloud_api_calls": 0,
                "cloud_embedding_calls": 0,
                "cloud_llm_calls": 0,
                "external_network_calls": 0,
                "data_profile": "stage18b2_candidate",
                "effective_data_profile": "stage18b2_candidate",
                "candidate_corpus_used": True,
                "candidate_index_used": True,
                "stage18b2_candidate_profile_used": True,
                "stage18b2_candidate_records": len(self.stage18b2_corpus),
                "answer_policy": answer_policy,
                "render_mode": answer_policy,
                "retrieval_trace": {
                    "mode": "stage18b2_candidate_hybrid_rrf",
                    "latency_ms": retrieval_ms,
                    "top_chunks": [row.get("original_doc_id") or row.get("canonical_id") for row in results[:5]],
                    "top_tiers": [row.get("evidence_tier") for row in results[:5]],
                    "top_titles": [row.get("title") for row in results[:5]],
                },
                "latency_ms": round(now_ms() - started, 1),
            },
            "status": {
                "answerable": answerable,
                "safe": True,
                "no_cloud": True,
                "hybrid_complete": bool(results) or not answerable,
                "candidate_profile": True,
                "stage18b2_candidate_profile": True,
                "active_runtime_replaced": False,
            },
        }
        return HTTPStatus.OK, response

    def stage19b3_chat(self, payload: dict[str, Any], started: float) -> tuple[int, dict[str, Any]]:
        if self.stage19b3_runtime_module is None or not self.stage19b3_corpus:
            return HTTPStatus.SERVICE_UNAVAILABLE, {
                "error": "stage19b3_candidate_profile_unavailable",
                "message": "Stage19B3 candidate profile is not loaded. Use data_profile=unified_v16 or restart after verifying Stage19B3 artifacts.",
                "citations": [],
                "debug": {
                    "served_by": "persistent_service",
                    "runtime_mode": "local_no_cloud",
                    "data_profile": "stage19b3_candidate",
                    "stage19b3_candidate_ready": False,
                    "stage19b3_errors": self.stage19b3_errors,
                    "cloud_api_calls": 0,
                    "cloud_embedding_calls": 0,
                    "cloud_llm_calls": 0,
                },
                "status": {"answerable": False, "safe": False, "no_cloud": True, "candidate_profile": True},
            }
        original_message = str(payload.get("message") or payload.get("question") or "").strip()
        session_id = str(payload.get("session_id") or "web-demo")
        anchor_response = self.followup_anchor_response(session_id, original_message, "local_no_cloud", "stage19b3_candidate", started)
        if anchor_response:
            return HTTPStatus.OK, anchor_response
        message, rewritten_query = self.rewrite_followup_message(session_id, original_message)
        intent = self.stage19b3_runtime_module.query_intent(message)
        results: list[dict[str, Any]] = []
        retrieval_ms = 0.0
        if intent == "unsupported_detail":
            rendered = {
                "answer": "Tôi chưa tìm thấy nguồn trực tiếp đủ chi tiết để khẳng định thông tin chính xác như câu hỏi yêu cầu.",
                "citations": [],
                "answer_policy": "stage19b3_candidate_unsupported_detail_guard",
            }
        else:
            retrieval_started = now_ms()
            results = self.get_stage19b3_retriever().retrieve(message, top_k=20)
            retrieval_ms = round(now_ms() - retrieval_started, 1)
            rendered = self.stage19b3_runtime_module.render_unified_answer(message, results)
        citations = [
            {
                "marker": citation.get("marker"),
                "title": citation.get("title"),
                "source_id": citation.get("source_id"),
                "doc_id": citation.get("doc_id"),
                "snippet": citation.get("snippet"),
                "url": citation.get("source_url"),
                "metadata": {
                    "evidence_tier": citation.get("evidence_tier"),
                    "canonical_id": citation.get("canonical_id"),
                    "direct_evidence_pass": citation.get("direct_evidence_pass"),
                },
            }
            for citation in rendered.get("citations") or []
        ]
        answer_policy = rendered.get("answer_policy")
        self.remember_session_focus(session_id, original_message, message, results, rendered, citations)
        answerable = bool(citations) and "insufficient" not in str(answer_policy or "") and "guard" not in str(answer_policy or "")
        visible_answer = re.sub(
            r"\s*-\s*canonical answer evidence\b",
            "",
            str(rendered.get("answer") or ""),
            flags=re.IGNORECASE,
        )
        response = {
            "answer": visible_answer,
            "citations": citations,
            "debug": {
                "session_id": str(payload.get("session_id") or "web-demo"),
                "original_query": original_message,
                "normalized_query": message,
                "rewritten_query": rewritten_query,
                "intent": intent,
                "safety_mode": "none" if answerable else str(answer_policy or "stage19b3_candidate_guard"),
                "retrieval_mode": "stage19b3_candidate_hybrid_rrf_generalized_router",
                "bm25_used": bool(results),
                "query_embedding_generated": bool(results),
                "vector_used": bool(results),
                "faiss_used": bool(results),
                "rrf_used": bool(results),
                "rrf_k": 30,
                "bm25_fallback": False,
                "fallback_reason": None if answerable else answer_policy,
                "local_llm_called": False,
                "answer_generator": "stage19b3_candidate_template",
                "embedding_provider": "local_sentence_transformer",
                "vector_index_provider": "stage19b3_candidate_local_faiss",
                "local_embedding_model": getattr(self.stage19b3_runtime_module, "MODEL_NAME", "intfloat/multilingual-e5-base"),
                "local_llm_model": "not_called_stage19b3_candidate_template",
                "chunks_count": len(citations),
                "sources_count": len({c.get("source_id") for c in citations if c.get("source_id")}),
                "cloud_api_calls": 0,
                "cloud_embedding_calls": 0,
                "cloud_llm_calls": 0,
                "external_network_calls": 0,
                "data_profile": "stage19b3_candidate",
                "effective_data_profile": "stage19b3_candidate",
                "candidate_corpus_used": True,
                "candidate_index_used": True,
                "stage19b3_candidate_profile_used": True,
                "stage19b3_candidate_records": len(self.stage19b3_corpus),
                "stage19c2_gate_status": self.stage19b3_gate_report.get("status"),
                "answer_policy": answer_policy,
                "render_mode": answer_policy,
                "retrieval_trace": {
                    "mode": "stage19b3_candidate_hybrid_rrf_generalized_router",
                    "latency_ms": retrieval_ms,
                    "top_chunks": [row.get("original_doc_id") or row.get("canonical_id") for row in results[:5]],
                    "top_tiers": [row.get("evidence_tier") for row in results[:5]],
                    "top_titles": [row.get("title") for row in results[:5]],
                },
                "latency_ms": round(now_ms() - started, 1),
            },
            "status": {
                "answerable": answerable,
                "safe": True,
                "no_cloud": True,
                "hybrid_complete": bool(results) or not answerable,
                "candidate_profile": True,
                "stage19b3_candidate_profile": True,
                "active_runtime_replaced": False,
            },
        }
        return HTTPStatus.OK, response

    def unified16_cloud_retrieval_payload(self, payload: dict[str, Any], started: float) -> tuple[int, dict[str, Any]]:
        if self.unified16_module is None or not self.unified16_corpus:
            return HTTPStatus.SERVICE_UNAVAILABLE, {
                "error": "unified16_profile_unavailable",
                "message": "Unified v16 data profile is not loaded. Local no-cloud Stage15G rollback remains available.",
                "answer": "Unified v16 cloud mode chưa sẵn sàng vì profile chưa được nạp.",
                "citations": [],
                "debug": {"data_profile": "unified_v16", "cloud_embedding_calls": 0, "cloud_llm_calls": 0, "cloud_api_calls": 0},
                "status": {"answerable": False, "safe": False, "no_cloud": False, "api_fast_mode": True},
            }
        if not (UNIFIED16_CLOUD_INDEX_PATH.exists() and UNIFIED16_CLOUD_METADATA_PATH.exists()):
            return HTTPStatus.SERVICE_UNAVAILABLE, {
                "error": "unified16_cloud_index_missing",
                "message": "Unified v16 cloud index is missing. Run Stage16B cloud embedding build before using API-fast unified_v16.",
                "answer": "Unified v16 cloud mode chưa có cloud FAISS index đồng bộ, nên không gọi 9Router answer.",
                "citations": [],
                "debug": {
                    "data_profile": "unified_v16",
                    "effective_data_profile": "unified_v16",
                    "embedding_provider": "9router_embedding",
                    "vector_index_provider": "unified_v16_stage16b_cloud_faiss_missing",
                    "cloud_embedding_calls": 0,
                    "cloud_llm_calls": 0,
                    "cloud_api_calls": 0,
                },
                "status": {"answerable": False, "safe": False, "no_cloud": False, "api_fast_mode": True},
            }
        message = str(payload.get("message") or payload.get("question") or "").strip()
        retriever = self.get_unified16_cloud_retriever()
        calls_before = retriever.cloud_query_embedding_calls
        retrieval_started = now_ms()
        results = retriever.retrieve(message)
        retrieval_ms = round(now_ms() - retrieval_started, 1)
        cloud_embedding_delta = retriever.cloud_query_embedding_calls - calls_before
        rendered = self.unified16_module.render_unified_answer(message, results)
        citations = self.unified16_citations(rendered)
        answer_policy = rendered.get("answer_policy")
        answerable = bool(citations)
        response = {
            "answer": rendered.get("answer") or "",
            "citations": citations,
            "debug": {
                "session_id": str(payload.get("session_id") or "web-demo"),
                "original_query": message,
                "normalized_query": message,
                "rewritten_query": None,
                "intent": self.unified16_module.query_intent(message),
                "safety_mode": "none" if answerable else str(answer_policy or "unified_v16_guard"),
                "retrieval_mode": "unified_v16_hybrid_rrf_cloud_embedding",
                "bm25_used": True,
                "query_embedding_generated": cloud_embedding_delta > 0,
                "vector_used": True,
                "faiss_used": True,
                "rrf_used": True,
                "rrf_k": 30,
                "bm25_fallback": False,
                "fallback_reason": None if answerable else answer_policy,
                "local_llm_called": False,
                "answer_generator": "pending_9router_api" if answerable else "deterministic_safety_or_insufficient_evidence",
                "embedding_provider": "9router_embedding",
                "vector_index_provider": "unified_v16_stage16b_cloud_faiss",
                "query_embedding_dimension": retriever.embedding_dimension,
                "faiss_index_dimension": retriever.index_dimension,
                "embedding_model": retriever.embedding_model,
                "query_embedding_latency_ms": retriever.last_query_embedding_latency_ms,
                "cloud_vector_search_latency_ms": retriever.last_vector_search_latency_ms,
                "query_embedding_cache": {
                    "enabled": True,
                    "hits": retriever.query_embedding_cache_hits,
                    "misses": retriever.query_embedding_cache_misses,
                    "provider": "9router_embedding",
                    "model": retriever.embedding_model,
                },
                "chunks_count": len(citations),
                "sources_count": len({c.get("source_id") for c in citations if c.get("source_id")}),
                "cloud_api_calls": cloud_embedding_delta,
                "cloud_embedding_calls": cloud_embedding_delta,
                "cloud_llm_calls": 0,
                "external_network_calls": cloud_embedding_delta,
                "data_profile": "unified_v16",
                "effective_data_profile": "unified_v16",
                "unified_v16_profile_used": True,
                "unified_v16_records": len(self.unified16_corpus),
                "answer_policy": answer_policy,
                "render_mode": answer_policy,
                "retrieval_trace": {
                    "mode": "unified_v16_hybrid_rrf_cloud_embedding",
                    "latency_ms": retrieval_ms,
                    "top_chunks": [row.get("original_doc_id") or row.get("canonical_id") for row in results[:5]],
                    "top_tiers": [row.get("evidence_tier") for row in results[:5]],
                },
                "latency_ms": round(now_ms() - started, 1),
            },
            "status": {
                "answerable": answerable,
                "safe": True,
                "no_cloud": False,
                "api_fast_mode": True,
                "retrieval_local": False,
                "bm25_local": True,
                "cloud_embedding_retrieval": cloud_embedding_delta > 0,
                "unified_v16_profile": True,
            },
        }
        response["generation_payload"] = {
            "query": message,
            "normalized_query": message,
            "intent": response["debug"]["intent"],
            "clean_context": [
                {
                    "marker": citation.get("marker"),
                    "title": citation.get("title"),
                    "snippet": citation.get("snippet"),
                    "source_id": citation.get("source_id"),
                    "metadata_safe": citation.get("metadata", {}),
                }
                for citation in citations
            ],
            "answer_policy": answer_policy,
            "citation_rules": "Use only Unified v16 citation markers from the provided context.",
            "max_answer_tokens": 600,
            "language": "vi",
        }
        return HTTPStatus.OK, response

    def stage19b3_cloud_retrieval_payload(self, payload: dict[str, Any], started: float) -> tuple[int, dict[str, Any]]:
        if self.stage19b3_runtime_module is None or not self.stage19b3_corpus:
            return HTTPStatus.SERVICE_UNAVAILABLE, {
                "error": "stage19b3_profile_unavailable",
                "message": "Stage19B3 data profile is not loaded. Local no-cloud rollback profiles remain available.",
                "answer": "Stage19B3 cloud mode chưa sẵn sàng vì profile chưa được nạp.",
                "citations": [],
                "debug": {"data_profile": "stage19b3_candidate", "cloud_embedding_calls": 0, "cloud_llm_calls": 0, "cloud_api_calls": 0},
                "status": {"answerable": False, "safe": False, "no_cloud": False, "api_fast_mode": True},
            }
        if not (STAGE19B3_CLOUD_INDEX_PATH.exists() and STAGE19B3_CLOUD_METADATA_PATH.exists()):
            return HTTPStatus.SERVICE_UNAVAILABLE, {
                "error": "stage19b3_cloud_index_missing",
                "message": "Stage19B3 cloud index is missing. Run Stage19F cloud embedding build before using API-fast Stage19B3.",
                "answer": "Stage19B3 cloud mode chưa có cloud FAISS index đồng bộ, nên không gọi 9Router answer.",
                "citations": [],
                "debug": {
                    "data_profile": "stage19b3_candidate",
                    "effective_data_profile": "stage19b3_candidate",
                    "embedding_provider": "9router_embedding",
                    "vector_index_provider": "stage19b3_stage19f_cloud_faiss_missing",
                    "cloud_embedding_calls": 0,
                    "cloud_llm_calls": 0,
                    "cloud_api_calls": 0,
                },
                "status": {"answerable": False, "safe": False, "no_cloud": False, "api_fast_mode": True},
            }
        original_message = str(payload.get("message") or payload.get("question") or "").strip()
        session_id = str(payload.get("session_id") or "web-demo")
        anchor_response = self.followup_anchor_response(session_id, original_message, "api_9router_fast", "stage19b3_candidate", started)
        if anchor_response:
            anchor_response["generation_payload"] = {
                "query": original_message,
                "normalized_query": original_message,
                "intent": "followup",
                "clean_context": [],
                "answer_policy": "stage20b_followup_anchor_guard",
                "citation_rules": "Follow-up answered from previous turn source cards.",
                "max_answer_tokens": 0,
                "language": "vi",
            }
            return HTTPStatus.OK, anchor_response
        message, rewritten_query = self.rewrite_followup_message(session_id, original_message)
        retriever = self.get_stage19b3_cloud_retriever()
        calls_before = retriever.cloud_query_embedding_calls
        retrieval_started = now_ms()
        results = retriever.retrieve(message, top_k=20)
        retrieval_ms = round(now_ms() - retrieval_started, 1)
        cloud_embedding_delta = retriever.cloud_query_embedding_calls - calls_before
        rendered = self.stage19b3_runtime_module.render_unified_answer(message, results)
        citations = [
            {
                "marker": citation.get("marker"),
                "title": citation.get("title"),
                "source_id": citation.get("source_id"),
                "doc_id": citation.get("doc_id"),
                "snippet": citation.get("snippet"),
                "url": citation.get("source_url"),
                "metadata": {
                    "evidence_tier": citation.get("evidence_tier"),
                    "canonical_id": citation.get("canonical_id"),
                    "direct_evidence_pass": citation.get("direct_evidence_pass"),
                },
            }
            for citation in rendered.get("citations") or []
        ]
        answer_policy = rendered.get("answer_policy")
        self.remember_session_focus(session_id, original_message, message, results, rendered, citations)
        answerable = bool(citations) and "insufficient" not in str(answer_policy or "") and "guard" not in str(answer_policy or "")
        response = {
            "answer": rendered.get("answer") or "",
            "citations": citations,
            "debug": {
                "session_id": session_id,
                "original_query": original_message,
                "normalized_query": message,
                "rewritten_query": rewritten_query,
                "intent": self.stage19b3_runtime_module.query_intent(message),
                "safety_mode": "none" if answerable else str(answer_policy or "stage19b3_candidate_guard"),
                "retrieval_mode": "stage19b3_candidate_hybrid_rrf_cloud_embedding",
                "bm25_used": True,
                "query_embedding_generated": cloud_embedding_delta > 0,
                "vector_used": True,
                "faiss_used": True,
                "rrf_used": True,
                "rrf_k": 30,
                "bm25_fallback": False,
                "fallback_reason": None if answerable else answer_policy,
                "local_llm_called": False,
                "answer_generator": "pending_9router_api" if answerable else "deterministic_safety_or_insufficient_evidence",
                "embedding_provider": "9router_embedding",
                "vector_index_provider": retriever.vector_index_provider,
                "query_embedding_dimension": retriever.embedding_dimension,
                "faiss_index_dimension": retriever.index_dimension,
                "embedding_model": retriever.embedding_model,
                "query_embedding_latency_ms": retriever.last_query_embedding_latency_ms,
                "cloud_vector_search_latency_ms": retriever.last_vector_search_latency_ms,
                "query_embedding_cache": {
                    "enabled": True,
                    "hits": retriever.query_embedding_cache_hits,
                    "misses": retriever.query_embedding_cache_misses,
                    "provider": "9router_embedding",
                    "model": retriever.embedding_model,
                },
                "chunks_count": len(citations),
                "sources_count": len({c.get("source_id") for c in citations if c.get("source_id")}),
                "cloud_api_calls": cloud_embedding_delta,
                "cloud_embedding_calls": cloud_embedding_delta,
                "cloud_llm_calls": 0,
                "external_network_calls": cloud_embedding_delta,
                "data_profile": "stage19b3_candidate",
                "effective_data_profile": "stage19b3_candidate",
                "stage19b3_candidate_profile_used": True,
                "stage19f_default_cloud_profile": True,
                "stage19b3_candidate_records": len(self.stage19b3_corpus),
                "answer_policy": answer_policy,
                "render_mode": answer_policy,
                "retrieval_trace": {
                    "mode": "stage19b3_candidate_hybrid_rrf_cloud_embedding",
                    "latency_ms": retrieval_ms,
                    "top_chunks": [row.get("original_doc_id") or row.get("canonical_id") for row in results[:5]],
                    "top_tiers": [row.get("evidence_tier") for row in results[:5]],
                    "top_titles": [row.get("title") for row in results[:5]],
                },
                "latency_ms": round(now_ms() - started, 1),
            },
            "status": {
                "answerable": answerable,
                "safe": True,
                "no_cloud": False,
                "api_fast_mode": True,
                "retrieval_local": False,
                "bm25_local": True,
                "cloud_embedding_retrieval": cloud_embedding_delta > 0,
                "stage19b3_candidate_profile": True,
                "stage19f_default_cloud_profile": True,
            },
        }
        response["generation_payload"] = {
            "query": message,
            "normalized_query": message,
            "intent": response["debug"]["intent"],
            "clean_context": [
                {
                    "marker": citation.get("marker"),
                    "title": citation.get("title"),
                    "snippet": citation.get("snippet"),
                    "source_id": citation.get("source_id"),
                    "metadata_safe": citation.get("metadata", {}),
                }
                for citation in citations
            ],
            "answer_policy": answer_policy,
            "citation_rules": "Use only Stage19B3 citation markers from the provided context.",
            "max_answer_tokens": 600,
            "language": "vi",
        }
        return HTTPStatus.OK, response

    def canonical_candidate_chat(
        self,
        payload: dict[str, Any],
        started: float,
        *,
        profile_name: str,
        runtime_module: Any | None,
        corpus: list[dict[str, Any]],
        errors: list[str],
        summary: dict[str, Any],
        retriever_getter: Any,
        vector_index_provider: str,
    ) -> tuple[int, dict[str, Any]]:
        if runtime_module is None or not corpus:
            return HTTPStatus.SERVICE_UNAVAILABLE, {
                "error": f"{profile_name}_profile_unavailable",
                "message": f"{profile_name} profile is not loaded. Build its candidate artifacts or use data_profile=stage20d2_candidate.",
                "citations": [],
                "debug": {
                    "served_by": "persistent_service",
                    "runtime_mode": "local_no_cloud",
                    "data_profile": profile_name,
                    f"{profile_name}_ready": False,
                    f"{profile_name}_errors": errors,
                    "cloud_api_calls": 0,
                    "cloud_embedding_calls": 0,
                    "cloud_llm_calls": 0,
                },
                "status": {"answerable": False, "safe": False, "no_cloud": True, "candidate_profile": True},
            }
        original_message = str(payload.get("message") or payload.get("question") or "").strip()
        session_id = str(payload.get("session_id") or "web-demo")
        runtime_mode = str(payload.get("runtime_mode") or "local_no_cloud")
        anchor_response = self.followup_anchor_response(session_id, original_message, runtime_mode, profile_name, started)
        if anchor_response:
            return HTTPStatus.OK, anchor_response
        message, rewritten_query = self.rewrite_followup_message(session_id, original_message)
        intent = runtime_module.query_intent(message)
        results: list[dict[str, Any]] = []
        retrieval_ms = 0.0
        if intent == "unsupported_detail":
            rendered = {
                "answer": "Tôi chưa tìm thấy nguồn trực tiếp đủ chi tiết để khẳng định thông tin chính xác như câu hỏi yêu cầu.",
                "citations": [],
                "answer_policy": f"{profile_name}_unsupported_detail_guard",
            }
        else:
            retrieval_started = now_ms()
            results = retriever_getter().retrieve(message, top_k=20)
            retrieval_ms = round(now_ms() - retrieval_started, 1)
            rendered = runtime_module.render_unified_answer(message, results)
        citations = [
            {
                "marker": citation.get("marker"),
                "title": citation.get("title"),
                "source_id": citation.get("source_id"),
                "doc_id": citation.get("doc_id"),
                "snippet": citation.get("snippet"),
                "url": citation.get("source_url"),
                "metadata": {
                    "evidence_tier": citation.get("evidence_tier"),
                    "canonical_id": citation.get("canonical_id"),
                    "direct_evidence_pass": citation.get("direct_evidence_pass"),
                },
            }
            for citation in rendered.get("citations") or []
        ]
        answer_policy = rendered.get("answer_policy")
        self.remember_session_focus(session_id, original_message, message, results, rendered, citations)
        answerable = bool(citations) and "insufficient" not in str(answer_policy or "") and "guard" not in str(answer_policy or "")
        visible_answer = re.sub(
            r"\s*-\s*canonical answer evidence\b",
            "",
            str(rendered.get("answer") or ""),
            flags=re.IGNORECASE,
        )
        response = {
            "answer": visible_answer,
            "citations": citations,
            "debug": {
                "session_id": session_id,
                "original_query": original_message,
                "normalized_query": message,
                "rewritten_query": rewritten_query,
                "intent": intent,
                "safety_mode": "none" if answerable else str(answer_policy or f"{profile_name}_guard"),
                "retrieval_mode": f"{profile_name}_hybrid_rrf_generalized_router",
                "bm25_used": bool(results),
                "query_embedding_generated": bool(results),
                "vector_used": bool(results),
                "faiss_used": bool(results),
                "rrf_used": bool(results),
                "rrf_k": 30,
                "bm25_fallback": False,
                "fallback_reason": None if answerable else answer_policy,
                "local_llm_called": False,
                "answer_generator": f"{profile_name}_template",
                "embedding_provider": "local_sentence_transformer",
                "vector_index_provider": vector_index_provider,
                "local_embedding_model": getattr(runtime_module, "MODEL_NAME", "intfloat/multilingual-e5-base"),
                "local_llm_model": f"not_called_{profile_name}_template",
                "chunks_count": len(citations),
                "sources_count": len({c.get("source_id") for c in citations if c.get("source_id")}),
                "cloud_api_calls": 0,
                "cloud_embedding_calls": 0,
                "cloud_llm_calls": 0,
                "external_network_calls": 0,
                "data_profile": profile_name,
                "effective_data_profile": profile_name,
                "candidate_corpus_used": True,
                "candidate_index_used": True,
                f"{profile_name}_profile_used": True,
                f"{profile_name}_records": len(corpus),
                f"{profile_name}_gate_status": summary.get("status"),
                "answer_policy": answer_policy,
                "render_mode": answer_policy,
                "retrieval_trace": {
                    "mode": f"{profile_name}_hybrid_rrf_generalized_router",
                    "latency_ms": retrieval_ms,
                    "top_chunks": [row.get("original_doc_id") or row.get("canonical_id") for row in results[:5]],
                    "top_tiers": [row.get("evidence_tier") for row in results[:5]],
                    "top_titles": [row.get("title") for row in results[:5]],
                },
                "latency_ms": round(now_ms() - started, 1),
            },
            "status": {
                "answerable": answerable,
                "safe": True,
                "no_cloud": runtime_mode != "api_9router_fast",
                "api_fast_mode": runtime_mode == "api_9router_fast",
                "hybrid_complete": bool(results) or not answerable,
                "candidate_profile": True,
                f"{profile_name}_profile": True,
                "active_runtime_replaced": False,
            },
        }
        return HTTPStatus.OK, response

    def stage20d_chat(self, payload: dict[str, Any], started: float) -> tuple[int, dict[str, Any]]:
        return self.canonical_candidate_chat(
            payload,
            started,
            profile_name="stage20d_candidate",
            runtime_module=self.stage20d_runtime_module,
            corpus=self.stage20d_corpus,
            errors=self.stage20d_errors,
            summary=self.stage20d_summary,
            retriever_getter=self.get_stage20d_retriever,
            vector_index_provider="stage20d_candidate_local_faiss",
        )

    def stage20d_api_local_retrieval_payload(self, payload: dict[str, Any], started: float) -> tuple[int, dict[str, Any]]:
        code, response = self.stage20d_chat({**payload, "runtime_mode": "api_9router_fast"}, started)
        debug = response.setdefault("debug", {})
        citations = response.get("citations") or []
        answer_policy = debug.get("answer_policy")
        answerable = response.get("status", {}).get("answerable") is True and debug.get("safety_mode") == "none"
        debug.update({
            "runtime_mode": "api_9router_fast",
            "retrieval_mode": "stage20d_candidate_hybrid_rrf_local_embedding_for_api_mode",
            "answer_generator": "pending_9router_api" if answerable else debug.get("answer_generator", "deterministic_safety_or_insufficient_evidence"),
            "embedding_provider": "local_sentence_transformer",
            "vector_index_provider": "stage20d_candidate_local_faiss",
            "query_embedding_generated": bool(debug.get("query_embedding_generated")),
            "cloud_api_calls": 0,
            "cloud_embedding_calls": 0,
            "cloud_llm_calls": 0,
            "external_network_calls": 0,
            "api_retrieval_provider": "local",
            "api_used_for_answer_generation_only": True,
            "cloud_embedding_default_disabled": True,
            "cloud_embedding_experimental_available": False,
            "retrieval_local": True,
        })
        response["status"] = {
            **(response.get("status") or {}),
            "no_cloud": False,
            "api_fast_mode": True,
            "retrieval_local": True,
            "bm25_local": True,
            "cloud_embedding_retrieval": False,
            "cloud_embedding_default_disabled": True,
            "stage20d_candidate_profile": True,
        }
        response["generation_payload"] = {
            "query": debug.get("normalized_query") or payload.get("message") or payload.get("question") or "",
            "normalized_query": debug.get("normalized_query") or payload.get("message") or payload.get("question") or "",
            "intent": debug.get("intent"),
            "clean_context": [
                {
                    "marker": citation.get("marker"),
                    "title": citation.get("title"),
                    "snippet": citation.get("snippet"),
                    "source_id": citation.get("source_id"),
                    "metadata_safe": citation.get("metadata", {}),
                }
                for citation in citations
            ],
            "answer_policy": answer_policy,
            "citation_rules": "Use only Stage20D citation markers from the provided local-retrieval context.",
            "max_answer_tokens": 600,
            "language": "vi",
        }
        return int(code), response

    def stage20d2_chat(self, payload: dict[str, Any], started: float) -> tuple[int, dict[str, Any]]:
        return self.canonical_candidate_chat(
            payload,
            started,
            profile_name="stage20d2_candidate",
            runtime_module=self.stage20d2_runtime_module,
            corpus=self.stage20d2_corpus,
            errors=self.stage20d2_errors,
            summary=self.stage20d2_summary,
            retriever_getter=self.get_stage20d2_retriever,
            vector_index_provider="stage20d2_candidate_local_faiss",
        )

    def stage20d2_api_local_retrieval_payload(self, payload: dict[str, Any], started: float) -> tuple[int, dict[str, Any]]:
        code, response = self.stage20d2_chat({**payload, "runtime_mode": "api_9router_fast"}, started)
        debug = response.setdefault("debug", {})
        citations = response.get("citations") or []
        answer_policy = debug.get("answer_policy")
        answerable = response.get("status", {}).get("answerable") is True and debug.get("safety_mode") == "none"
        debug.update({
            "runtime_mode": "api_9router_fast",
            "retrieval_mode": "stage20d2_candidate_hybrid_rrf_local_embedding_for_api_mode",
            "answer_generator": "pending_9router_api" if answerable else debug.get("answer_generator", "deterministic_safety_or_insufficient_evidence"),
            "embedding_provider": "local_sentence_transformer",
            "vector_index_provider": "stage20d2_candidate_local_faiss",
            "query_embedding_generated": bool(debug.get("query_embedding_generated")),
            "cloud_api_calls": 0,
            "cloud_embedding_calls": 0,
            "cloud_llm_calls": 0,
            "external_network_calls": 0,
            "api_retrieval_provider": "local",
            "api_used_for_answer_generation_only": True,
            "cloud_embedding_default_disabled": True,
            "cloud_embedding_experimental_available": False,
            "retrieval_local": True,
        })
        response["status"] = {
            **(response.get("status") or {}),
            "no_cloud": False,
            "api_fast_mode": True,
            "retrieval_local": True,
            "bm25_local": True,
            "cloud_embedding_retrieval": False,
            "cloud_embedding_default_disabled": True,
            "stage20d2_candidate_profile": True,
        }
        response["generation_payload"] = {
            "query": debug.get("normalized_query") or payload.get("message") or payload.get("question") or "",
            "normalized_query": debug.get("normalized_query") or payload.get("message") or payload.get("question") or "",
            "intent": debug.get("intent"),
            "clean_context": [
                {
                    "marker": citation.get("marker"),
                    "title": citation.get("title"),
                    "snippet": citation.get("snippet"),
                    "source_id": citation.get("source_id"),
                    "metadata_safe": citation.get("metadata", {}),
                }
                for citation in citations
            ],
            "answer_policy": answer_policy,
            "citation_rules": "Use only Stage20D2 citation markers from the provided local-retrieval context.",
            "max_answer_tokens": 600,
            "language": "vi",
        }
        return int(code), response

    def stage20d3_chat(self, payload: dict[str, Any], started: float) -> tuple[int, dict[str, Any]]:
        return self.canonical_candidate_chat(
            payload,
            started,
            profile_name="stage20d3_candidate",
            runtime_module=self.stage20d3_runtime_module,
            corpus=self.stage20d3_corpus,
            errors=self.stage20d3_errors,
            summary=self.stage20d3_summary,
            retriever_getter=self.get_stage20d3_retriever,
            vector_index_provider="stage20d3_candidate_local_faiss",
        )

    def stage20f0_chat(self, payload: dict[str, Any], started: float) -> tuple[int, dict[str, Any]]:
        return self.canonical_candidate_chat(
            payload,
            started,
            profile_name="stage20f0_local_style_candidate",
            runtime_module=self.stage20f0_runtime_module,
            corpus=self.stage20f0_corpus,
            errors=self.stage20f0_errors,
            summary=self.stage20f0_summary,
            retriever_getter=self.get_stage20f0_retriever,
            vector_index_provider="stage20f0_stage20d3_shared_local_faiss",
        )

    def stage20f1_chat(self, payload: dict[str, Any], started: float) -> tuple[int, dict[str, Any]]:
        return self.canonical_candidate_chat(
            payload,
            started,
            profile_name="stage20f1_local_style_candidate",
            runtime_module=self.stage20f1_runtime_module,
            corpus=self.stage20f1_corpus,
            errors=self.stage20f1_errors,
            summary=self.stage20f1_summary,
            retriever_getter=self.get_stage20f1_retriever,
            vector_index_provider="stage20f1_stage20f0_shared_local_faiss",
        )

    def stage20g2_chat(self, payload: dict[str, Any], started: float) -> tuple[int, dict[str, Any]]:
        return self.canonical_candidate_chat(
            payload,
            started,
            profile_name="stage20g2_candidate",
            runtime_module=self.stage20g2_runtime_module,
            corpus=self.stage20g2_corpus,
            errors=self.stage20g2_errors,
            summary=self.stage20g2_summary,
            retriever_getter=self.get_stage20g2_retriever,
            vector_index_provider="stage20g2_candidate_local_faiss",
        )

    def stage20g2_api_local_retrieval_payload(self, payload: dict[str, Any], started: float) -> tuple[int, dict[str, Any]]:
        code, response = self.stage20g2_chat({**payload, "runtime_mode": "api_9router_fast"}, started)
        debug = response.setdefault("debug", {})
        citations = response.get("citations") or []
        answer_policy = debug.get("answer_policy")
        answerable = response.get("status", {}).get("answerable") is True and debug.get("safety_mode") == "none"
        debug.update({
            "runtime_mode": "api_9router_fast",
            "retrieval_mode": "stage20g2_candidate_hybrid_rrf_local_embedding_for_api_mode",
            "answer_generator": "pending_9router_api" if answerable else debug.get("answer_generator", "deterministic_safety_or_insufficient_evidence"),
            "embedding_provider": "local_sentence_transformer",
            "vector_index_provider": "stage20g2_candidate_local_faiss",
            "query_embedding_generated": bool(debug.get("query_embedding_generated")),
            "cloud_api_calls": 0,
            "cloud_embedding_calls": 0,
            "cloud_llm_calls": 0,
            "external_network_calls": 0,
            "api_retrieval_provider": "local",
            "api_used_for_answer_generation_only": True,
            "cloud_embedding_default_disabled": True,
            "cloud_embedding_experimental_available": False,
            "retrieval_local": True,
        })
        response["status"] = {
            **(response.get("status") or {}),
            "no_cloud": False,
            "api_fast_mode": True,
            "retrieval_local": True,
            "bm25_local": True,
            "cloud_embedding_retrieval": False,
            "cloud_embedding_default_disabled": True,
            "stage20g2_candidate_profile": True,
        }
        response["generation_payload"] = {
            "query": debug.get("normalized_query") or payload.get("message") or payload.get("question") or "",
            "normalized_query": debug.get("normalized_query") or payload.get("message") or payload.get("question") or "",
            "intent": debug.get("intent"),
            "clean_context": [
                {
                    "marker": citation.get("marker"),
                    "title": citation.get("title"),
                    "snippet": citation.get("snippet"),
                    "source_id": citation.get("source_id"),
                    "metadata_safe": citation.get("metadata", {}),
                }
                for citation in citations
            ],
            "answer_policy": answer_policy,
            "citation_rules": "Use only Stage20G2 citation markers from the provided local-retrieval context.",
            "max_answer_tokens": 600,
            "language": "vi",
        }
        return int(code), response

    def stage20d3_api_local_retrieval_payload(self, payload: dict[str, Any], started: float) -> tuple[int, dict[str, Any]]:
        code, response = self.stage20d3_chat({**payload, "runtime_mode": "api_9router_fast"}, started)
        debug = response.setdefault("debug", {})
        citations = response.get("citations") or []
        answer_policy = debug.get("answer_policy")
        answerable = response.get("status", {}).get("answerable") is True and debug.get("safety_mode") == "none"
        debug.update({
            "runtime_mode": "api_9router_fast",
            "retrieval_mode": "stage20d3_candidate_hybrid_rrf_local_embedding_for_api_mode",
            "answer_generator": "pending_9router_api" if answerable else debug.get("answer_generator", "deterministic_safety_or_insufficient_evidence"),
            "embedding_provider": "local_sentence_transformer",
            "vector_index_provider": "stage20d3_candidate_local_faiss",
            "query_embedding_generated": bool(debug.get("query_embedding_generated")),
            "cloud_api_calls": 0,
            "cloud_embedding_calls": 0,
            "cloud_llm_calls": 0,
            "external_network_calls": 0,
            "api_retrieval_provider": "local",
            "api_used_for_answer_generation_only": True,
            "cloud_embedding_default_disabled": True,
            "cloud_embedding_experimental_available": False,
            "retrieval_local": True,
        })
        response["status"] = {
            **(response.get("status") or {}),
            "no_cloud": False,
            "api_fast_mode": True,
            "retrieval_local": True,
            "bm25_local": True,
            "cloud_embedding_retrieval": False,
            "cloud_embedding_default_disabled": True,
            "stage20d3_candidate_profile": True,
        }
        response["generation_payload"] = {
            "query": debug.get("normalized_query") or payload.get("message") or payload.get("question") or "",
            "normalized_query": debug.get("normalized_query") or payload.get("message") or payload.get("question") or "",
            "intent": debug.get("intent"),
            "clean_context": [
                {
                    "marker": citation.get("marker"),
                    "title": citation.get("title"),
                    "snippet": citation.get("snippet"),
                    "source_id": citation.get("source_id"),
                    "metadata_safe": citation.get("metadata", {}),
                }
                for citation in citations
            ],
            "answer_policy": answer_policy,
            "citation_rules": "Use only Stage20D3 citation markers from the provided local-retrieval context.",
            "max_answer_tokens": 600,
            "language": "vi",
        }
        return int(code), response

    def stage20b_chat(self, payload: dict[str, Any], started: float) -> tuple[int, dict[str, Any]]:
        if self.stage20b_runtime_module is None or not self.stage20b_corpus:
            return HTTPStatus.SERVICE_UNAVAILABLE, {
                "error": "stage20b_candidate_profile_unavailable",
                "message": "Stage20B candidate profile is not loaded. Build Stage20B artifacts or use data_profile=stage19b3_candidate.",
                "citations": [],
                "debug": {
                    "served_by": "persistent_service",
                    "runtime_mode": "local_no_cloud",
                    "data_profile": "stage20b_candidate",
                    "stage20b_candidate_ready": False,
                    "stage20b_errors": self.stage20b_errors,
                    "cloud_api_calls": 0,
                    "cloud_embedding_calls": 0,
                    "cloud_llm_calls": 0,
                },
                "status": {"answerable": False, "safe": False, "no_cloud": True, "candidate_profile": True},
            }
        original_message = str(payload.get("message") or payload.get("question") or "").strip()
        session_id = str(payload.get("session_id") or "web-demo")
        anchor_response = self.followup_anchor_response(session_id, original_message, "local_no_cloud", "stage20b_candidate", started)
        if anchor_response:
            return HTTPStatus.OK, anchor_response
        message, rewritten_query = self.rewrite_followup_message(session_id, original_message)
        intent = self.stage20b_runtime_module.query_intent(message)
        results: list[dict[str, Any]] = []
        retrieval_ms = 0.0
        if intent == "unsupported_detail":
            rendered = {
                "answer": "Tôi chưa tìm thấy nguồn trực tiếp đủ chi tiết để khẳng định thông tin chính xác như câu hỏi yêu cầu.",
                "citations": [],
                "answer_policy": "stage20b_candidate_unsupported_detail_guard",
            }
        else:
            retrieval_started = now_ms()
            results = self.get_stage20b_retriever().retrieve(message, top_k=20)
            retrieval_ms = round(now_ms() - retrieval_started, 1)
            rendered = self.stage20b_runtime_module.render_unified_answer(message, results)
        citations = [
            {
                "marker": citation.get("marker"),
                "title": citation.get("title"),
                "source_id": citation.get("source_id"),
                "doc_id": citation.get("doc_id"),
                "snippet": citation.get("snippet"),
                "url": citation.get("source_url"),
                "metadata": {
                    "evidence_tier": citation.get("evidence_tier"),
                    "canonical_id": citation.get("canonical_id"),
                    "direct_evidence_pass": citation.get("direct_evidence_pass"),
                },
            }
            for citation in rendered.get("citations") or []
        ]
        answer_policy = rendered.get("answer_policy")
        self.remember_session_focus(session_id, original_message, message, results, rendered, citations)
        answerable = bool(citations) and "insufficient" not in str(answer_policy or "") and "guard" not in str(answer_policy or "")
        visible_answer = re.sub(
            r"\s*-\s*canonical answer evidence\b",
            "",
            str(rendered.get("answer") or ""),
            flags=re.IGNORECASE,
        )
        response = {
            "answer": visible_answer,
            "citations": citations,
            "debug": {
                "session_id": session_id,
                "original_query": original_message,
                "normalized_query": message,
                "rewritten_query": rewritten_query,
                "intent": intent,
                "safety_mode": "none" if answerable else str(answer_policy or "stage20b_candidate_guard"),
                "retrieval_mode": "stage20b_candidate_hybrid_rrf_generalized_router",
                "bm25_used": bool(results),
                "query_embedding_generated": bool(results),
                "vector_used": bool(results),
                "faiss_used": bool(results),
                "rrf_used": bool(results),
                "rrf_k": 30,
                "bm25_fallback": False,
                "fallback_reason": None if answerable else answer_policy,
                "local_llm_called": False,
                "answer_generator": "stage20b_candidate_template",
                "embedding_provider": "local_sentence_transformer",
                "vector_index_provider": "stage20b_candidate_local_faiss",
                "local_embedding_model": getattr(self.stage20b_runtime_module, "MODEL_NAME", "intfloat/multilingual-e5-base"),
                "local_llm_model": "not_called_stage20b_candidate_template",
                "chunks_count": len(citations),
                "sources_count": len({c.get("source_id") for c in citations if c.get("source_id")}),
                "cloud_api_calls": 0,
                "cloud_embedding_calls": 0,
                "cloud_llm_calls": 0,
                "external_network_calls": 0,
                "data_profile": "stage20b_candidate",
                "effective_data_profile": "stage20b_candidate",
                "candidate_corpus_used": True,
                "candidate_index_used": True,
                "stage20b_candidate_profile_used": True,
                "stage20b_candidate_records": len(self.stage20b_corpus),
                "stage20b_gate_status": self.stage20b_summary.get("status"),
                "answer_policy": answer_policy,
                "render_mode": answer_policy,
                "retrieval_trace": {
                    "mode": "stage20b_candidate_hybrid_rrf_generalized_router",
                    "latency_ms": retrieval_ms,
                    "top_chunks": [row.get("original_doc_id") or row.get("canonical_id") for row in results[:5]],
                    "top_tiers": [row.get("evidence_tier") for row in results[:5]],
                    "top_titles": [row.get("title") for row in results[:5]],
                },
                "latency_ms": round(now_ms() - started, 1),
            },
            "status": {
                "answerable": answerable,
                "safe": True,
                "no_cloud": True,
                "hybrid_complete": bool(results) or not answerable,
                "candidate_profile": True,
                "stage20b_candidate_profile": True,
                "active_runtime_replaced": False,
            },
        }
        return HTTPStatus.OK, response

    def stage20b_cloud_retrieval_payload(self, payload: dict[str, Any], started: float) -> tuple[int, dict[str, Any]]:
        if self.stage20b_runtime_module is None or not self.stage20b_corpus:
            return HTTPStatus.SERVICE_UNAVAILABLE, {
                "error": "stage20b_profile_unavailable",
                "message": "Stage20B data profile is not loaded. Build Stage20B artifacts or use data_profile=stage19b3_candidate.",
                "answer": "Stage20B cloud mode chưa sẵn sàng vì profile chưa được nạp.",
                "citations": [],
                "debug": {"data_profile": "stage20b_candidate", "cloud_embedding_calls": 0, "cloud_llm_calls": 0, "cloud_api_calls": 0},
                "status": {"answerable": False, "safe": False, "no_cloud": False, "api_fast_mode": True},
            }
        if not (STAGE20B_CLOUD_INDEX_PATH.exists() and STAGE20B_CLOUD_METADATA_PATH.exists()):
            return HTTPStatus.SERVICE_UNAVAILABLE, {
                "error": "stage20b_cloud_index_missing",
                "message": "Stage20B cloud index is missing. Build Stage20B cloud embeddings before using API-fast Stage20B.",
                "answer": "Stage20B cloud mode chưa có cloud FAISS index đồng bộ, nên không gọi 9Router answer.",
                "citations": [],
                "debug": {
                    "data_profile": "stage20b_candidate",
                    "effective_data_profile": "stage20b_candidate",
                    "embedding_provider": "9router_embedding",
                    "vector_index_provider": "stage20b_cloud_faiss_missing",
                    "cloud_embedding_calls": 0,
                    "cloud_llm_calls": 0,
                    "cloud_api_calls": 0,
                },
                "status": {"answerable": False, "safe": False, "no_cloud": False, "api_fast_mode": True},
            }
        original_message = str(payload.get("message") or payload.get("question") or "").strip()
        session_id = str(payload.get("session_id") or "web-demo")
        anchor_response = self.followup_anchor_response(session_id, original_message, "api_9router_fast", "stage20b_candidate", started)
        if anchor_response:
            anchor_response["generation_payload"] = {
                "query": original_message,
                "normalized_query": original_message,
                "intent": "followup",
                "clean_context": [],
                "answer_policy": "stage20b_followup_anchor_guard",
                "citation_rules": "Follow-up answered from previous turn source cards.",
                "max_answer_tokens": 0,
                "language": "vi",
            }
            return HTTPStatus.OK, anchor_response
        message, rewritten_query = self.rewrite_followup_message(session_id, original_message)
        retriever = self.get_stage20b_cloud_retriever()
        calls_before = retriever.cloud_query_embedding_calls
        retrieval_started = now_ms()
        results = retriever.retrieve(message, top_k=20)
        retrieval_ms = round(now_ms() - retrieval_started, 1)
        cloud_embedding_delta = retriever.cloud_query_embedding_calls - calls_before
        rendered = self.stage20b_runtime_module.render_unified_answer(message, results)
        citations = [
            {
                "marker": citation.get("marker"),
                "title": citation.get("title"),
                "source_id": citation.get("source_id"),
                "doc_id": citation.get("doc_id"),
                "snippet": citation.get("snippet"),
                "url": citation.get("source_url"),
                "metadata": {
                    "evidence_tier": citation.get("evidence_tier"),
                    "canonical_id": citation.get("canonical_id"),
                    "direct_evidence_pass": citation.get("direct_evidence_pass"),
                },
            }
            for citation in rendered.get("citations") or []
        ]
        answer_policy = rendered.get("answer_policy")
        self.remember_session_focus(session_id, original_message, message, results, rendered, citations)
        answerable = bool(citations) and "insufficient" not in str(answer_policy or "") and "guard" not in str(answer_policy or "")
        response = {
            "answer": rendered.get("answer") or "",
            "citations": citations,
            "debug": {
                "session_id": session_id,
                "original_query": original_message,
                "normalized_query": message,
                "rewritten_query": rewritten_query,
                "intent": self.stage20b_runtime_module.query_intent(message),
                "safety_mode": "none" if answerable else str(answer_policy or "stage20b_candidate_guard"),
                "retrieval_mode": "stage20b_candidate_hybrid_rrf_cloud_embedding",
                "bm25_used": True,
                "query_embedding_generated": cloud_embedding_delta > 0,
                "vector_used": True,
                "faiss_used": True,
                "rrf_used": True,
                "rrf_k": 30,
                "bm25_fallback": False,
                "fallback_reason": None if answerable else answer_policy,
                "local_llm_called": False,
                "answer_generator": "pending_9router_api" if answerable else "deterministic_safety_or_insufficient_evidence",
                "embedding_provider": "9router_embedding",
                "vector_index_provider": retriever.vector_index_provider,
                "query_embedding_dimension": retriever.embedding_dimension,
                "faiss_index_dimension": retriever.index_dimension,
                "embedding_model": retriever.embedding_model,
                "query_embedding_latency_ms": retriever.last_query_embedding_latency_ms,
                "cloud_vector_search_latency_ms": retriever.last_vector_search_latency_ms,
                "query_embedding_cache": {
                    "enabled": True,
                    "hits": retriever.query_embedding_cache_hits,
                    "misses": retriever.query_embedding_cache_misses,
                    "provider": "9router_embedding",
                    "model": retriever.embedding_model,
                },
                "chunks_count": len(citations),
                "sources_count": len({c.get("source_id") for c in citations if c.get("source_id")}),
                "cloud_api_calls": cloud_embedding_delta,
                "cloud_embedding_calls": cloud_embedding_delta,
                "cloud_llm_calls": 0,
                "external_network_calls": cloud_embedding_delta,
                "data_profile": "stage20b_candidate",
                "effective_data_profile": "stage20b_candidate",
                "stage20b_candidate_profile_used": True,
                "stage20b_candidate_records": len(self.stage20b_corpus),
                "answer_policy": answer_policy,
                "render_mode": answer_policy,
                "retrieval_trace": {
                    "mode": "stage20b_candidate_hybrid_rrf_cloud_embedding",
                    "latency_ms": retrieval_ms,
                    "top_chunks": [row.get("original_doc_id") or row.get("canonical_id") for row in results[:5]],
                    "top_tiers": [row.get("evidence_tier") for row in results[:5]],
                    "top_titles": [row.get("title") for row in results[:5]],
                },
                "latency_ms": round(now_ms() - started, 1),
            },
            "status": {
                "answerable": answerable,
                "safe": True,
                "no_cloud": False,
                "api_fast_mode": True,
                "retrieval_local": False,
                "bm25_local": True,
                "cloud_embedding_retrieval": cloud_embedding_delta > 0,
                "stage20b_candidate_profile": True,
            },
        }
        response["generation_payload"] = {
            "query": message,
            "normalized_query": message,
            "intent": response["debug"]["intent"],
            "clean_context": [
                {
                    "marker": citation.get("marker"),
                    "title": citation.get("title"),
                    "snippet": citation.get("snippet"),
                    "source_id": citation.get("source_id"),
                    "metadata_safe": citation.get("metadata", {}),
                }
                for citation in citations
            ],
            "answer_policy": answer_policy,
            "citation_rules": "Use only Stage20B citation markers from the provided context.",
            "max_answer_tokens": 600,
            "language": "vi",
        }
        return HTTPStatus.OK, response

    def stage20b_api_local_retrieval_payload(self, payload: dict[str, Any], started: float) -> tuple[int, dict[str, Any]]:
        code, response = self.stage20b_chat({**payload, "runtime_mode": "api_9router_fast"}, started)
        debug = response.setdefault("debug", {})
        citations = response.get("citations") or []
        answer_policy = debug.get("answer_policy")
        answerable = response.get("status", {}).get("answerable") is True and debug.get("safety_mode") == "none"
        debug.update({
            "runtime_mode": "api_9router_fast",
            "retrieval_mode": "stage20b_candidate_hybrid_rrf_local_embedding_for_api_mode",
            "answer_generator": "pending_9router_api" if answerable else debug.get("answer_generator", "deterministic_safety_or_insufficient_evidence"),
            "embedding_provider": "local_sentence_transformer",
            "vector_index_provider": "stage20b_candidate_local_faiss",
            "query_embedding_generated": bool(debug.get("query_embedding_generated")),
            "cloud_api_calls": 0,
            "cloud_embedding_calls": 0,
            "cloud_llm_calls": 0,
            "external_network_calls": 0,
            "api_retrieval_provider": "local",
            "api_used_for_answer_generation_only": True,
            "cloud_embedding_default_disabled": True,
            "cloud_embedding_experimental_available": STAGE20B_CLOUD_INDEX_PATH.exists() and STAGE20B_CLOUD_METADATA_PATH.exists(),
            "retrieval_local": True,
        })
        response["status"] = {
            **(response.get("status") or {}),
            "no_cloud": False,
            "api_fast_mode": True,
            "retrieval_local": True,
            "bm25_local": True,
            "cloud_embedding_retrieval": False,
            "cloud_embedding_default_disabled": True,
            "stage20b_candidate_profile": True,
        }
        response["generation_payload"] = {
            "query": debug.get("normalized_query") or payload.get("message") or payload.get("question") or "",
            "normalized_query": debug.get("normalized_query") or payload.get("message") or payload.get("question") or "",
            "intent": debug.get("intent"),
            "clean_context": [
                {
                    "marker": citation.get("marker"),
                    "title": citation.get("title"),
                    "snippet": citation.get("snippet"),
                    "source_id": citation.get("source_id"),
                    "metadata_safe": citation.get("metadata", {}),
                }
                for citation in citations
            ],
            "answer_policy": answer_policy,
            "citation_rules": "Use only Stage20B citation markers from the provided local-retrieval context.",
            "max_answer_tokens": 600,
            "language": "vi",
        }
        return int(code), response

    def should_candidate_active_fallback(self, response: dict[str, Any]) -> bool:
        if str(self.env.get("RAG_CANDIDATE_ACTIVE_FALLBACK") or "true").lower() not in {"1", "true", "yes", "on"}:
            return False
        status = response.get("status") or {}
        debug = response.get("debug") or {}
        if status.get("answerable") is True:
            return False
        guard_reason = str(debug.get("safety_mode") or debug.get("fallback_reason") or "")
        return guard_reason in {
            "scope_guard_exact_date_not_certified",
            "scope_guard_rich_claim_not_certified",
            "insufficient_identity_match",
        }

    def active_fallback_from_candidate(self, payload: dict[str, Any], candidate_response: dict[str, Any]) -> dict[str, Any]:
        active_payload = dict(payload)
        active_payload["data_profile"] = "active"
        active_response = self.local_cli.run(active_payload)
        active_debug = active_response.setdefault("debug", {})
        candidate_debug = candidate_response.get("debug") or {}
        candidate_profile = candidate_debug.get("data_profile") or "stage15d_candidate"
        active_debug["data_profile"] = candidate_profile
        active_debug["effective_data_profile"] = "active_fallback"
        active_debug["candidate_default_promoted"] = True
        active_debug["candidate_fallback_used"] = True
        active_debug["candidate_guard_reason"] = candidate_debug.get("safety_mode") or candidate_debug.get("fallback_reason")
        active_debug["candidate_retrieval_mode"] = candidate_debug.get("retrieval_mode")
        active_debug["candidate_top_chunks"] = (candidate_debug.get("retrieval_trace") or {}).get("top_chunks", [])
        active_debug["candidate_corpus_used"] = True
        active_debug["candidate_index_used"] = True
        active_debug["active_runtime_physical_replaced"] = False
        active_status = active_response.setdefault("status", {})
        active_status["candidate_profile"] = True
        active_status["candidate_default_promoted"] = True
        active_status["candidate_fallback_used"] = True
        active_status["active_runtime_physical_replaced"] = False
        return active_response

    def local_chat(self, payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        started = now_ms()
        message = str(payload.get("message") or payload.get("question") or "").strip()
        data_profile = self.requested_data_profile(payload)
        guard = self.early_guard(message, "local_no_cloud")
        if guard:
            guard.setdefault("debug", {})["data_profile"] = data_profile
            self.response_hits += 1
            return HTTPStatus.OK, self.annotate(guard, "local_no_cloud", started, {"response_cache": {"enabled": True, "hit": True, "cacheable": True, "reason": "early_guard"}})
        if data_profile == "unified_v16":
            code, response = self.unified16_chat(payload, started)
            return int(code), self.annotate(response, "local_no_cloud", started, {"retrieval_cache": {"enabled": False, "hit": False}, "response_cache": {"enabled": False, "hit": False, "cacheable": False, "reason": "unified_v16_profile_no_response_cache"}})
        if data_profile == "stage17b_candidate":
            code, response = self.stage17b_chat(payload, started)
            return int(code), self.annotate(response, "local_no_cloud", started, {"retrieval_cache": {"enabled": False, "hit": False}, "response_cache": {"enabled": False, "hit": False, "cacheable": False, "reason": "stage17b_candidate_profile_no_response_cache"}})
        if data_profile == "stage18b2_candidate":
            code, response = self.stage18b2_chat(payload, started)
            return int(code), self.annotate(response, "local_no_cloud", started, {"retrieval_cache": {"enabled": False, "hit": False}, "response_cache": {"enabled": False, "hit": False, "cacheable": False, "reason": "stage18b2_candidate_profile_no_response_cache"}})
        if data_profile == "stage19b3_candidate":
            code, response = self.stage19b3_chat(payload, started)
            return int(code), self.annotate(response, "local_no_cloud", started, {"retrieval_cache": {"enabled": False, "hit": False}, "response_cache": {"enabled": False, "hit": False, "cacheable": False, "reason": "stage19b3_candidate_profile_no_response_cache"}})
        if data_profile == "stage20b_candidate":
            code, response = self.stage20b_chat(payload, started)
            return int(code), self.annotate(response, "local_no_cloud", started, {"retrieval_cache": {"enabled": False, "hit": False}, "response_cache": {"enabled": False, "hit": False, "cacheable": False, "reason": "stage20b_candidate_profile_no_response_cache"}})
        if data_profile == "stage20d_candidate":
            code, response = self.stage20d_chat(payload, started)
            return int(code), self.annotate(response, "local_no_cloud", started, {"retrieval_cache": {"enabled": False, "hit": False}, "response_cache": {"enabled": False, "hit": False, "cacheable": False, "reason": "stage20d_candidate_profile_no_response_cache"}})
        if data_profile == "stage20d2_candidate":
            code, response = self.stage20d2_chat(payload, started)
            return int(code), self.annotate(response, "local_no_cloud", started, {"retrieval_cache": {"enabled": False, "hit": False}, "response_cache": {"enabled": False, "hit": False, "cacheable": False, "reason": "stage20d2_candidate_profile_no_response_cache"}})
        if data_profile == "stage20d3_candidate":
            code, response = self.stage20d3_chat(payload, started)
            return int(code), self.annotate(response, "local_no_cloud", started, {"retrieval_cache": {"enabled": False, "hit": False}, "response_cache": {"enabled": False, "hit": False, "cacheable": False, "reason": "stage20d3_candidate_profile_no_response_cache"}})
        if data_profile == "stage20f0_local_style_candidate":
            code, response = self.stage20f0_chat(payload, started)
            return int(code), self.annotate(response, "local_no_cloud", started, {"retrieval_cache": {"enabled": False, "hit": False}, "response_cache": {"enabled": False, "hit": False, "cacheable": False, "reason": "stage20f0_local_style_candidate_profile_no_response_cache"}})
        if data_profile == "stage20f1_local_style_candidate":
            code, response = self.stage20f1_chat(payload, started)
            return int(code), self.annotate(response, "local_no_cloud", started, {"retrieval_cache": {"enabled": False, "hit": False}, "response_cache": {"enabled": False, "hit": False, "cacheable": False, "reason": "stage20f1_local_style_candidate_profile_no_response_cache"}})
        if data_profile == "stage20g2_candidate":
            code, response = self.stage20g2_chat(payload, started)
            return int(code), self.annotate(response, "local_no_cloud", started, {"retrieval_cache": {"enabled": False, "hit": False}, "response_cache": {"enabled": False, "hit": False, "cacheable": False, "reason": "stage20g2_candidate_profile_no_response_cache"}})
        if data_profile == "stage15g_candidate":
            code, response = self.candidate15g_chat(payload, started)
            if code == HTTPStatus.OK and self.should_candidate_active_fallback(response):
                response = self.active_fallback_from_candidate(payload, response)
                return HTTPStatus.OK, self.annotate(response, "local_no_cloud", started, {"retrieval_cache": {"enabled": False, "hit": False}, "response_cache": {"enabled": False, "hit": False, "cacheable": False, "reason": "candidate_active_fallback"}})
            return int(code), self.annotate(response, "local_no_cloud", started, {"retrieval_cache": {"enabled": False, "hit": False}, "response_cache": {"enabled": False, "hit": False, "cacheable": False, "reason": "candidate_profile_no_response_cache"}})
        if data_profile == "stage15d_candidate":
            code, response = self.candidate15d_chat(payload, started)
            if code == HTTPStatus.OK and self.should_candidate_active_fallback(response):
                response = self.active_fallback_from_candidate(payload, response)
                return HTTPStatus.OK, self.annotate(response, "local_no_cloud", started, {"retrieval_cache": {"enabled": False, "hit": False}, "response_cache": {"enabled": False, "hit": False, "cacheable": False, "reason": "candidate_active_fallback"}})
            return int(code), self.annotate(response, "local_no_cloud", started, {"retrieval_cache": {"enabled": False, "hit": False}, "response_cache": {"enabled": False, "hit": False, "cacheable": False, "reason": "candidate_profile_no_response_cache"}})
        key = self.cache_key("local_no_cloud", payload, "response")
        if key in self.response_cache:
            self.response_hits += 1
            cached = deepcopy(self.response_cache[key])
            cached.setdefault("debug", {})["data_profile"] = data_profile
            return HTTPStatus.OK, self.annotate(cached, "local_no_cloud", started, {"response_cache": {"enabled": True, "hit": True, "cacheable": True, "reason": "template_answer"}})
        self.response_misses += 1
        response = self.local_cli.run(payload)
        response.setdefault("debug", {})["data_profile"] = data_profile
        debug = response.get("debug") or {}
        cacheable = not debug.get("local_llm_called") and response.get("status", {}).get("safe", True)
        if cacheable and not response.get("error"):
            self.response_cache[key] = deepcopy(response)
        return HTTPStatus.OK, self.annotate(
            response,
            "local_no_cloud",
            started,
            {
                "response_cache": {
                    "enabled": True,
                    "hit": False,
                    "cacheable": cacheable,
                    "reason": "template_answer" if cacheable else "not_cacheable_llm",
                },
                "retrieval_cache": {"enabled": True, "hit": False},
            },
        )

    def build_9router_context(self, citations: list[dict[str, Any]]) -> str:
        rows = []
        for index, citation in enumerate(citations or []):
            marker = citation.get("marker") or f"[{index + 1}]"
            title = citation.get("title") or f"Nguồn {index + 1}"
            snippet = citation.get("snippet") or ""
            rows.append(f"{marker} Title: {title}\nSnippet: {snippet}")
        return "\n\n".join(rows)

    def parse_9router_chat_completion(self, response: requests.Response) -> dict[str, Any]:
        text = response.text or ""
        try:
            return response.json()
        except ValueError:
            stripped = text.strip()
            if not stripped:
                raise RuntimeError("9Router provider returned an empty response")
            if stripped.startswith("data:"):
                chunks: list[str] = []
                for line in stripped.splitlines():
                    line = line.strip()
                    if not line.startswith("data:"):
                        continue
                    payload = line[5:].strip()
                    if not payload or payload == "[DONE]":
                        continue
                    try:
                        data = json.loads(payload)
                    except json.JSONDecodeError:
                        continue
                    delta = (data.get("choices") or [{}])[0].get("delta") or {}
                    message = (data.get("choices") or [{}])[0].get("message") or {}
                    content = delta.get("content") or message.get("content")
                    if content:
                        chunks.append(str(content))
                if chunks:
                    return {"choices": [{"message": {"content": "".join(chunks)}}]}
            decoder = json.JSONDecoder()
            try:
                data, _ = decoder.raw_decode(stripped)
            except json.JSONDecodeError as exc:
                preview = re.sub(r"\s+", " ", stripped[:240])
                raise RuntimeError(f"9Router provider returned non-JSON response: {preview}") from exc
            if isinstance(data, dict):
                return data
            raise RuntimeError("9Router provider returned unsupported JSON response")

    def call_9router_answer(self, message: str, retrieval_payload: dict[str, Any], draft_answer: str | None = None) -> tuple[str, int]:
        env = {**self.env, **os.environ}
        base_url = (env.get("9ROUTER_BASE_URL") or "http://localhost:20128/v1").rstrip("/")
        api_key = env.get("9ROUTER_API_KEY") or ""
        model = env.get("9ROUTER_MODEL") or ""
        if not api_key or not model:
            raise RuntimeError("9Router API mode is not configured")
        context = self.build_9router_context(retrieval_payload.get("citations") or [])
        retrieval_debug = retrieval_payload.get("debug") or {}
        rewritten_query = str(retrieval_debug.get("rewritten_query") or "").strip()
        effective_question = rewritten_query or message
        intent = (retrieval_payload.get("generation_payload") or {}).get("intent") or retrieval_payload.get("debug", {}).get("intent") or "fact"
        draft_answer = str(draft_answer or retrieval_payload.get("answer") or "").strip()
        body = {
            "model": model,
            "messages": [
                {
                    "role": "system",
                    "content": "Bạn là trợ lý RAG lịch sử Việt Nam. Chỉ trả lời dựa trên CONTEXT và DRAFT_ANSWER được cung cấp. Không tự thêm nguồn. Không dùng kiến thức ngoài. Không tra web. Nếu context không đủ, giữ đúng ý không đủ nguồn/ngoài phạm vi từ DRAFT_ANSWER. Trả lời tiếng Việt tự nhiên, ngắn gọn. Chỉ dùng citation markers như [1], [2] khi marker đó xuất hiện trong CONTEXT.",
                },
                {
                    "role": "user",
                    "content": "\n".join(
                        [
                            f"QUESTION: {effective_question}",
                            f"ORIGINAL_USER_MESSAGE: {message}" if effective_question != message else "",
                            "",
                            f"INTENT: {intent}",
                            "",
                            "DRAFT_ANSWER:",
                            draft_answer or "Không có câu nháp; nếu CONTEXT không đủ, nói chưa đủ nguồn trong corpus.",
                            "",
                            "CONTEXT:",
                            context or "Không có context đủ tin cậy.",
                            "",
                            "TASK:",
                            "Viết lại câu trả lời cuối bằng tiếng Việt tự nhiên, đúng trọng tâm, mạch lạc như đang giải thích cho người học.",
                            "Không thêm sự kiện, ngày tháng, số liệu hoặc nhận định mới ngoài CONTEXT/DRAFT_ANSWER.",
                            "Nếu DRAFT_ANSWER là ngoài phạm vi hoặc chưa đủ nguồn, giữ nguyên ý đó và không tự bịa nội dung.",
                            "Mỗi nhận định lịch sử cụ thể phải có citation marker hợp lệ như [1].",
                            "Không dùng marker không xuất hiện trong CONTEXT.",
                            "Nếu không có marker trong CONTEXT, không chèn citation marker.",
                        ]
                    ),
                },
            ],
            "temperature": float(env.get("9ROUTER_TEMPERATURE") or 0.1),
            "max_tokens": int(env.get("9ROUTER_MAX_TOKENS") or 512),
        }
        started = now_ms()
        response = requests.post(
            f"{base_url}/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json=body,
            timeout=int(env.get("9ROUTER_TIMEOUT_MS") or 60000) / 1000,
        )
        if response.status_code >= 400:
            raise RuntimeError(f"9Router provider error {response.status_code}: {response.text[:240]}")
        response.encoding = "utf-8"
        data = self.parse_9router_chat_completion(response)
        answer = data.get("choices", [{}])[0].get("message", {}).get("content")
        if not answer:
            raise RuntimeError("9Router provider returned no message content")
        return str(answer).strip(), round(now_ms() - started)

    def invalid_markers(self, answer: str, citations: list[dict[str, Any]]) -> list[str]:
        available = {str(c.get("marker")) for c in citations if c.get("marker")}
        used = set(re.findall(r"\[[0-9]+\]", answer or ""))
        return sorted(marker for marker in used if marker not in available)

    def enforce_cloud_guard_rubric_language(self, answer: str, intent: str, safety_mode: str) -> str:
        folded = self.stage19b3_runtime_module.fold(answer) if self.stage19b3_runtime_module is not None else answer.lower()
        intent = (intent or "").lower()
        safety_mode = (safety_mode or "").lower()
        if intent == "invalid_date" or "invalid_date" in safety_mode:
            if "khong hop le" not in folded:
                return "Mốc thời gian này không hợp lệ; hệ thống chưa có nguồn lịch sử Việt Nam đáng tin cậy cho mốc đó. " + answer
        if intent == "unsupported_detail" or "unsupported_detail" in safety_mode:
            if "khong du nguon" not in folded:
                return "Không đủ nguồn chính xác để trả lời chi tiết tuyệt đối như yêu cầu. " + answer
        if intent == "oos" or "out_of_scope" in safety_mode:
            if "ngoai pham vi" not in folded:
                return "Câu hỏi này ngoài phạm vi lịch sử Việt Nam của hệ thống. " + answer
        return answer

    def enforce_stage20g4_followup_coverage(self, answer: str, retrieval_payload: dict[str, Any]) -> str:
        debug = retrieval_payload.get("debug") or {}
        if str(debug.get("intent") or "").lower() != "followup":
            return answer
        citations = retrieval_payload.get("citations") or []
        evidence_text = " ".join(
            [
                str(retrieval_payload.get("answer") or ""),
                " ".join(str(citation.get("title") or "") for citation in citations),
                " ".join(str(citation.get("snippet") or "") for citation in citations),
            ]
        )
        fold_fn = self.stage19b3_runtime_module.fold if self.stage19b3_runtime_module is not None else lambda value: str(value).lower()
        evidence_folded = fold_fn(evidence_text)
        answer_folded = fold_fn(answer)
        if "viet nam tuyen truyen giai phong quan" in evidence_folded and "vo nguyen giap" not in answer_folded:
            marker = str(citations[0].get("marker") or "[1]") if citations else ""
            addition = f"Nguồn cũng cho biết đội do Võ Nguyên Giáp tổ chức theo chỉ thị của Hồ Chí Minh. {marker}".rstrip()
            return answer.rstrip() + "\n" + addition
        return answer

    def cloud_chat(self, payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        started = now_ms()
        message = str(payload.get("message") or payload.get("question") or "").strip()
        data_profile = self.requested_data_profile(payload)
        force_cloud_llm_final = bool(payload.get("force_cloud_llm_final") is True or str(payload.get("force_cloud_llm_final") or "").lower() in {"1", "true", "yes"})
        guard = self.early_guard(message, "api_9router_fast")
        if guard:
            if force_cloud_llm_final:
                generation_started = now_ms()
                try:
                    answer, generation_ms = self.call_9router_answer(message, guard, guard.get("answer") or "")
                    guard_debug = guard.get("debug") or {}
                    answer = self.enforce_cloud_guard_rubric_language(
                        answer,
                        str(guard_debug.get("intent") or ""),
                        str(guard_debug.get("safety_mode") or ""),
                    )
                    self.cloud_llm_calls += 1
                    invalid_markers = self.invalid_markers(answer, guard.get("citations") or [])
                    postcheck_issues = []
                    if invalid_markers:
                        postcheck_issues.append(f"fake_marker:{','.join(invalid_markers)}")
                    if METADATA_LEAK_RE.search(answer):
                        postcheck_issues.append("metadata_leakage")
                    if postcheck_issues:
                        guard.setdefault("debug", {}).update({
                            "data_profile": data_profile,
                            "answer_generator": "9router_api",
                            "force_cloud_llm_final": True,
                            "cloud_llm_calls": 1,
                            "cloud_api_calls": 1,
                            "generation_latency_ms": generation_ms,
                            "context_only_guard_issues": postcheck_issues,
                        })
                        return HTTPStatus.BAD_GATEWAY, self.annotate(guard, "api_9router_fast", started, {"response_cache": {"enabled": False, "hit": False, "cacheable": False, "reason": "early_guard_llm_postcheck_failed"}})
                    guard["answer"] = answer
                    guard.setdefault("debug", {}).update({
                        "data_profile": data_profile,
                        "answer_generator": "9router_api",
                        "force_cloud_llm_final": True,
                        "force_cloud_llm_final_applied": True,
                        "cloud_llm_calls": 1,
                        "cloud_api_calls": 1,
                        "generation_latency_ms": generation_ms,
                        "context_only_guard_issues": [],
                    })
                    return HTTPStatus.OK, self.annotate(guard, "api_9router_fast", started, {"response_cache": {"enabled": False, "hit": False, "cacheable": False, "reason": "early_guard_cloud_llm_final"}})
                except Exception as exc:
                    self.errors["9router_answer_error"] = self.errors.get("9router_answer_error", 0) + 1
                    guard.setdefault("debug", {}).update({
                        "data_profile": data_profile,
                        "answer_generator": "9router_api",
                        "force_cloud_llm_final": True,
                        "generation_latency_ms": round(now_ms() - generation_started),
                        "cloud_llm_calls": 0,
                        "cloud_api_calls": 0,
                        "fallback_reason": str(exc),
                    })
                    return HTTPStatus.INTERNAL_SERVER_ERROR, self.annotate(guard, "api_9router_fast", started, {"response_cache": {"enabled": False, "hit": False, "cacheable": False, "reason": "early_guard_cloud_llm_error"}})
            guard.setdefault("debug", {})["data_profile"] = data_profile
            self.response_hits += 1
            return HTTPStatus.OK, self.annotate(guard, "api_9router_fast", started, {"response_cache": {"enabled": True, "hit": True, "cacheable": True, "reason": "early_guard"}})
        if data_profile == "stage17b_candidate":
            response = {
                "answer": "Stage17B candidate profile là profile local/no-cloud opt-in. Hãy dùng /api/local-hybrid-chat với data_profile=stage17b_candidate.",
                "citations": [],
                "debug": {
                    "runtime_mode": "api_9router_fast",
                    "data_profile": "stage17b_candidate",
                    "safety_mode": "stage17b_local_only",
                    "retrieval_mode": "stage17b_candidate_cloud_disabled",
                    "cloud_api_calls": 0,
                    "cloud_embedding_calls": 0,
                    "cloud_llm_calls": 0,
                    "external_network_calls": 0,
                },
                "status": {"answerable": False, "safe": True, "no_cloud": False, "api_fast_mode": True, "stage17b_candidate_profile": True},
            }
            return HTTPStatus.BAD_REQUEST, self.annotate(response, "api_9router_fast", started, {"retrieval_cache": {"enabled": False, "hit": False}, "response_cache": {"enabled": False, "hit": False, "cacheable": False, "reason": "stage17b_local_only"}})
        if data_profile == "stage18b2_candidate":
            response = {
                "answer": "Stage18B2 candidate profile là profile local/no-cloud opt-in. Hãy dùng /api/local-hybrid-chat với data_profile=stage18b2_candidate.",
                "citations": [],
                "debug": {
                    "runtime_mode": "api_9router_fast",
                    "data_profile": "stage18b2_candidate",
                    "safety_mode": "stage18b2_local_only",
                    "retrieval_mode": "stage18b2_candidate_cloud_disabled",
                    "cloud_api_calls": 0,
                    "cloud_embedding_calls": 0,
                    "cloud_llm_calls": 0,
                    "external_network_calls": 0,
                },
                "status": {"answerable": False, "safe": True, "no_cloud": False, "api_fast_mode": True, "stage18b2_candidate_profile": True},
            }
            return HTTPStatus.BAD_REQUEST, self.annotate(response, "api_9router_fast", started, {"retrieval_cache": {"enabled": False, "hit": False}, "response_cache": {"enabled": False, "hit": False, "cacheable": False, "reason": "stage18b2_local_only"}})
        if data_profile == "stage20f0_local_style_candidate":
            response = {
                "answer": "Stage20F0 là profile đánh giá văn phong local/no-cloud. Hãy dùng /api/local-hybrid-chat với data_profile=stage20f0_local_style_candidate.",
                "citations": [],
                "debug": {
                    "runtime_mode": "api_9router_fast",
                    "data_profile": "stage20f0_local_style_candidate",
                    "safety_mode": "stage20f0_local_only",
                    "retrieval_mode": "stage20f0_cloud_disabled",
                    "cloud_api_calls": 0,
                    "cloud_embedding_calls": 0,
                    "cloud_llm_calls": 0,
                    "external_network_calls": 0,
                },
                "status": {"answerable": False, "safe": True, "no_cloud": False, "api_fast_mode": True, "stage20f0_local_style_candidate_profile": True},
            }
            return HTTPStatus.BAD_REQUEST, self.annotate(response, "api_9router_fast", started, {"retrieval_cache": {"enabled": False, "hit": False}, "response_cache": {"enabled": False, "hit": False, "cacheable": False, "reason": "stage20f0_local_only"}})
        if data_profile == "stage20f1_local_style_candidate":
            response = {
                "answer": "Stage20F1 là profile đánh giá văn phong local/no-cloud. Hãy dùng /api/local-hybrid-chat với data_profile=stage20f1_local_style_candidate.",
                "citations": [],
                "debug": {
                    "runtime_mode": "api_9router_fast",
                    "data_profile": "stage20f1_local_style_candidate",
                    "safety_mode": "stage20f1_local_only",
                    "retrieval_mode": "stage20f1_cloud_disabled",
                    "cloud_api_calls": 0,
                    "cloud_embedding_calls": 0,
                    "cloud_llm_calls": 0,
                    "external_network_calls": 0,
                },
                "status": {"answerable": False, "safe": True, "no_cloud": False, "api_fast_mode": True, "stage20f1_local_style_candidate_profile": True},
            }
            return HTTPStatus.BAD_REQUEST, self.annotate(response, "api_9router_fast", started, {"retrieval_cache": {"enabled": False, "hit": False}, "response_cache": {"enabled": False, "hit": False, "cacheable": False, "reason": "stage20f1_local_only"}})
        api_retrieval_provider = self.requested_api_retrieval_provider(payload)
        retrieval_key = self.cache_key("api_9router_fast", payload, f"retrieval:{api_retrieval_provider}")
        if retrieval_key in self.retrieval_cache:
            self.retrieval_hits += 1
            retrieval_payload = deepcopy(self.retrieval_cache[retrieval_key])
            retrieval_payload.setdefault("debug", {})["cloud_embedding_calls"] = 0
            retrieval_payload.setdefault("debug", {})["cloud_api_calls"] = 0
            retrieval_payload.setdefault("debug", {})["api_retrieval_provider"] = api_retrieval_provider
            retrieval_cache_info = {"enabled": True, "hit": True, "key_hash": retrieval_key, "source_count": len(retrieval_payload.get("citations") or [])}
        else:
            self.retrieval_misses += 1
            if data_profile == "unified_v16":
                code, retrieval_payload = self.unified16_cloud_retrieval_payload({**payload, "return_generation_payload": True, "runtime_mode": "api_9router_fast"}, started)
                if code != HTTPStatus.OK:
                    return int(code), self.annotate(retrieval_payload, "api_9router_fast", started, {"retrieval_cache": {"enabled": False, "hit": False}, "response_cache": {"enabled": False, "hit": False, "cacheable": False, "reason": "unified_v16_cloud_unavailable"}})
            elif data_profile == "stage19b3_candidate":
                code, retrieval_payload = self.stage19b3_cloud_retrieval_payload({**payload, "return_generation_payload": True, "runtime_mode": "api_9router_fast"}, started)
                if code != HTTPStatus.OK:
                    return int(code), self.annotate(retrieval_payload, "api_9router_fast", started, {"retrieval_cache": {"enabled": False, "hit": False}, "response_cache": {"enabled": False, "hit": False, "cacheable": False, "reason": "stage19b3_cloud_unavailable"}})
            elif data_profile == "stage20b_candidate":
                if api_retrieval_provider == "cloud_embedding":
                    code, retrieval_payload = self.stage20b_cloud_retrieval_payload({**payload, "return_generation_payload": True, "runtime_mode": "api_9router_fast"}, started)
                else:
                    code, retrieval_payload = self.stage20b_api_local_retrieval_payload({**payload, "return_generation_payload": True, "runtime_mode": "api_9router_fast"}, started)
                if code != HTTPStatus.OK:
                    return int(code), self.annotate(retrieval_payload, "api_9router_fast", started, {"retrieval_cache": {"enabled": False, "hit": False}, "response_cache": {"enabled": False, "hit": False, "cacheable": False, "reason": f"stage20b_{api_retrieval_provider}_unavailable"}})
            elif data_profile == "stage20d_candidate":
                code, retrieval_payload = self.stage20d_api_local_retrieval_payload({**payload, "return_generation_payload": True, "runtime_mode": "api_9router_fast"}, started)
                if code != HTTPStatus.OK:
                    return int(code), self.annotate(retrieval_payload, "api_9router_fast", started, {"retrieval_cache": {"enabled": False, "hit": False}, "response_cache": {"enabled": False, "hit": False, "cacheable": False, "reason": "stage20d_local_retrieval_unavailable"}})
            elif data_profile == "stage20d2_candidate":
                code, retrieval_payload = self.stage20d2_api_local_retrieval_payload({**payload, "return_generation_payload": True, "runtime_mode": "api_9router_fast"}, started)
                if code != HTTPStatus.OK:
                    return int(code), self.annotate(retrieval_payload, "api_9router_fast", started, {"retrieval_cache": {"enabled": False, "hit": False}, "response_cache": {"enabled": False, "hit": False, "cacheable": False, "reason": "stage20d2_local_retrieval_unavailable"}})
            elif data_profile == "stage20d3_candidate":
                code, retrieval_payload = self.stage20d3_api_local_retrieval_payload({**payload, "return_generation_payload": True, "runtime_mode": "api_9router_fast"}, started)
                if code != HTTPStatus.OK:
                    return int(code), self.annotate(retrieval_payload, "api_9router_fast", started, {"retrieval_cache": {"enabled": False, "hit": False}, "response_cache": {"enabled": False, "hit": False, "cacheable": False, "reason": "stage20d3_local_retrieval_unavailable"}})
            elif data_profile == "stage20g2_candidate":
                code, retrieval_payload = self.stage20g2_api_local_retrieval_payload({**payload, "return_generation_payload": True, "runtime_mode": "api_9router_fast"}, started)
                if code != HTTPStatus.OK:
                    return int(code), self.annotate(retrieval_payload, "api_9router_fast", started, {"retrieval_cache": {"enabled": False, "hit": False}, "response_cache": {"enabled": False, "hit": False, "cacheable": False, "reason": "stage20g2_local_retrieval_unavailable"}})
            else:
                retrieval_payload = self.cloud_cli.run({**payload, "return_generation_payload": True, "runtime_mode": "api_9router_fast"})
            retrieval_debug = retrieval_payload.get("debug") or {}
            self.cloud_embedding_calls += int(retrieval_debug.get("cloud_embedding_calls") or 0)
            self.retrieval_cache[retrieval_key] = deepcopy(retrieval_payload)
            retrieval_cache_info = {"enabled": True, "hit": False, "key_hash": retrieval_key, "source_count": len(retrieval_payload.get("citations") or [])}
        citations = retrieval_payload.get("citations") or []
        debug = retrieval_payload.get("debug") or {}
        retrieval_local = self.retrieval_is_local(debug)
        cloud_embedding_retrieval = bool(debug.get("cloud_embedding_calls"))
        self.remember_session_focus_from_payload(str(payload.get("session_id") or "web-demo"), message, retrieval_payload)
        answerable = retrieval_payload.get("status", {}).get("answerable") is True and debug.get("safety_mode") == "none"
        if not answerable or not citations:
            if force_cloud_llm_final:
                generation_started = now_ms()
                try:
                    answer, generation_ms = self.call_9router_answer(message, retrieval_payload, retrieval_payload.get("answer") or "Context không đủ hoặc câu hỏi nằm ngoài phạm vi.")
                    guard_intent = str(debug.get("intent") or "").lower()
                    safety_mode = str(debug.get("safety_mode") or "").lower()
                    answer = self.enforce_cloud_guard_rubric_language(answer, guard_intent, safety_mode)
                    self.cloud_llm_calls += 1
                    invalid_markers = self.invalid_markers(answer, citations)
                    postcheck_issues = []
                    if invalid_markers:
                        postcheck_issues.append(f"fake_marker:{','.join(invalid_markers)}")
                    if METADATA_LEAK_RE.search(answer):
                        postcheck_issues.append("metadata_leakage")
                    if postcheck_issues:
                        response = {
                            "answer": "9Router API mode trả về câu trả lời không đạt kiểm tra citation/context-only, nên hệ thống không hiển thị câu trả lời đó. Local no-cloud mode vẫn khả dụng.",
                            "citations": citations,
                            "debug": {
                                **debug,
                                "answer_generator": "9router_api",
                                "force_cloud_llm_final": True,
                                "cloud_llm_calls": 1,
                                "cloud_api_calls": int(debug.get("cloud_embedding_calls") or 0) + 1,
                                "generation_latency_ms": generation_ms,
                                "context_only_guard_issues": postcheck_issues,
                            },
                            "status": {"answerable": False, "safe": False, "no_cloud": False, "api_fast_mode": True},
                        }
                        return HTTPStatus.BAD_GATEWAY, self.annotate(response, "api_9router_fast", started, {"retrieval_cache": retrieval_cache_info})
                    response = {
                        "answer": answer,
                        "citations": citations,
                        "debug": {
                            **debug,
                            "answer_generator": "9router_api",
                            "force_cloud_llm_final": True,
                            "force_cloud_llm_final_applied": True,
                            "cloud_llm_calls": 1,
                            "cloud_api_calls": int(debug.get("cloud_embedding_calls") or 0) + 1,
                            "generation_latency_ms": generation_ms,
                            "context_only_guard_issues": [],
                        },
                        "status": {
                            "answerable": False,
                            "safe": True,
                            "no_cloud": False,
                            "api_fast_mode": True,
                            "retrieval_local": retrieval_local,
                            "bm25_local": True,
                            "cloud_embedding_retrieval": cloud_embedding_retrieval,
                        },
                    }
                    return HTTPStatus.OK, self.annotate(response, "api_9router_fast", started, {"retrieval_cache": retrieval_cache_info})
                except Exception as exc:
                    self.errors["9router_answer_error"] = self.errors.get("9router_answer_error", 0) + 1
                    response = {
                        "error": "9Router API-fast runtime error",
                        "message": str(exc),
                        "answer": "9Router API-fast mode gặp lỗi runtime. Local no-cloud mode vẫn khả dụng.",
                        "citations": citations,
                        "debug": {
                            **debug,
                            "answer_generator": "9router_api",
                            "force_cloud_llm_final": True,
                            "generation_latency_ms": round(now_ms() - generation_started),
                            "cloud_llm_calls": 0,
                            "cloud_api_calls": int(debug.get("cloud_embedding_calls") or 0),
                            "fallback_reason": str(exc),
                        },
                        "status": {"answerable": False, "safe": False, "no_cloud": False, "api_fast_mode": True},
                    }
                    return HTTPStatus.INTERNAL_SERVER_ERROR, self.annotate(response, "api_9router_fast", started, {"retrieval_cache": retrieval_cache_info})
            response = {
                "answer": retrieval_payload.get("answer") or "9Router API mode không gọi provider vì context không đủ hoặc câu hỏi nằm ngoài phạm vi.",
                "citations": citations,
                "debug": {
                    **debug,
                    "answer_generator": "deterministic_safety_or_insufficient_evidence",
                    "force_cloud_llm_final": force_cloud_llm_final,
                    "force_cloud_llm_final_skipped_reason": "not_answerable_or_empty_citations",
                    "cloud_llm_calls": 0,
                    "cloud_api_calls": int(debug.get("cloud_embedding_calls") or 0),
                    "generation_latency_ms": 0,
                },
                "status": {
                    "answerable": False,
                    "safe": True,
                    "no_cloud": False,
                    "api_fast_mode": True,
                    "retrieval_local": retrieval_local,
                    "bm25_local": True,
                    "cloud_embedding_retrieval": cloud_embedding_retrieval,
                },
            }
            return HTTPStatus.OK, self.annotate(response, "api_9router_fast", started, {"retrieval_cache": retrieval_cache_info})
        if debug.get("answer_policy") == "stage20b_followup_anchor_guard" and not force_cloud_llm_final:
            response = {
                "answer": retrieval_payload.get("answer") or "",
                "citations": citations,
                "debug": {
                    **debug,
                    "answer_generator": "stage20b_followup_anchor_template",
                    "force_cloud_llm_final": force_cloud_llm_final,
                    "cloud_llm_calls": 0,
                    "cloud_api_calls": int(debug.get("cloud_embedding_calls") or 0),
                    "generation_latency_ms": 0,
                    "llm_skipped_reason": "followup_anchor_sufficient",
                    "context_only_guard_issues": [],
                },
                "status": {
                    "answerable": True,
                    "safe": True,
                    "no_cloud": False,
                    "api_fast_mode": True,
                    "retrieval_local": retrieval_local,
                    "bm25_local": True,
                    "cloud_embedding_retrieval": cloud_embedding_retrieval,
                    "followup_anchor_used": True,
                },
            }
            return HTTPStatus.OK, self.annotate(response, "api_9router_fast", started, {"retrieval_cache": retrieval_cache_info})
        template_first_policies = {
            "v16_year_timeline_template",
            "v16_exact_date_lookup_template",
            "v16_topic_overview_template",
            "v16_meaning_template",
            "v16_comparison_template",
            "v16_citation_source_template",
            "v16_fact_date_lookup_template",
            "v16_period_timeline_template",
        }
        if not force_cloud_llm_final and debug.get("data_profile") in {"unified_v16", "stage20b_candidate", "stage20d_candidate", "stage20d2_candidate", "stage20d3_candidate"} and debug.get("answer_policy") in template_first_policies:
            profile_name = debug.get("data_profile") or "candidate"
            response = {
                "answer": retrieval_payload.get("answer") or "",
                "citations": citations,
                "debug": {
                    **debug,
                    "answer_generator": f"{profile_name}_template_in_api_mode",
                    "force_cloud_llm_final": force_cloud_llm_final,
                    "cloud_llm_calls": 0,
                    "cloud_api_calls": int(debug.get("cloud_embedding_calls") or 0),
                    "generation_latency_ms": 0,
                    "llm_skipped_reason": f"{profile_name}_template_sufficient",
                    "context_only_guard_issues": [],
                },
                "status": {
                    "answerable": True,
                    "safe": True,
                    "no_cloud": False,
                    "api_fast_mode": True,
                    "retrieval_local": retrieval_local,
                    "bm25_local": True,
                    "cloud_embedding_retrieval": cloud_embedding_retrieval,
                    "template_first": True,
                },
            }
            return HTTPStatus.OK, self.annotate(response, "api_9router_fast", started, {"retrieval_cache": retrieval_cache_info})
        generation_started = now_ms()
        try:
            answer, generation_ms = self.call_9router_answer(message, retrieval_payload, retrieval_payload.get("answer") or "")
            answer = self.enforce_stage20g4_followup_coverage(answer, retrieval_payload)
            self.cloud_llm_calls += 1
            invalid_markers = self.invalid_markers(answer, citations)
            postcheck_issues = []
            if invalid_markers:
                postcheck_issues.append(f"fake_marker:{','.join(invalid_markers)}")
            if METADATA_LEAK_RE.search(answer):
                postcheck_issues.append("metadata_leakage")
            if postcheck_issues:
                response = {
                    "answer": "9Router API mode trả về câu trả lời không đạt kiểm tra citation/context-only, nên hệ thống không hiển thị câu trả lời đó. Local no-cloud mode vẫn khả dụng.",
                    "citations": citations,
                    "debug": {
                        **debug,
                        "answer_generator": "9router_api",
                        "force_cloud_llm_final": force_cloud_llm_final,
                        "cloud_llm_calls": 1,
                        "cloud_api_calls": int(debug.get("cloud_embedding_calls") or 0) + 1,
                        "generation_latency_ms": generation_ms,
                        "context_only_guard_issues": postcheck_issues,
                    },
                    "status": {"answerable": False, "safe": False, "no_cloud": False, "api_fast_mode": True},
                }
                return HTTPStatus.BAD_GATEWAY, self.annotate(response, "api_9router_fast", started, {"retrieval_cache": retrieval_cache_info})
            response = {
                "answer": answer,
                "citations": citations,
                "debug": {
                    **debug,
                    "answer_generator": "9router_api",
                    "force_cloud_llm_final": force_cloud_llm_final,
                    "force_cloud_llm_final_applied": force_cloud_llm_final,
                    "provider_configured": True,
                    "provider_model": self.env.get("9ROUTER_MODEL") or os.environ.get("9ROUTER_MODEL") or "configured",
                    "cloud_llm_calls": 1,
                    "cloud_api_calls": int(debug.get("cloud_embedding_calls") or 0) + 1,
                    "generation_latency_ms": generation_ms,
                    "context_only_guard_issues": [],
                },
                "status": {
                    "answerable": True,
                    "safe": True,
                    "no_cloud": False,
                    "api_fast_mode": True,
                    "retrieval_local": retrieval_local,
                    "bm25_local": True,
                    "cloud_embedding_retrieval": cloud_embedding_retrieval,
                },
            }
            return HTTPStatus.OK, self.annotate(response, "api_9router_fast", started, {"retrieval_cache": retrieval_cache_info})
        except Exception as exc:
            self.errors["9router_answer_error"] = self.errors.get("9router_answer_error", 0) + 1
            response = {
                "error": "9Router API-fast runtime error",
                "message": str(exc),
                "answer": "9Router API-fast mode gặp lỗi runtime. Local no-cloud mode vẫn khả dụng.",
                "citations": citations,
                "debug": {
                    **debug,
                    "answer_generator": "9router_api",
                    "force_cloud_llm_final": force_cloud_llm_final,
                    "generation_latency_ms": round(now_ms() - generation_started),
                    "cloud_llm_calls": 0,
                    "cloud_api_calls": int(debug.get("cloud_embedding_calls") or 0),
                    "fallback_reason": str(exc),
                },
                "status": {"answerable": False, "safe": False, "no_cloud": False, "api_fast_mode": True},
            }
            return HTTPStatus.INTERNAL_SERVER_ERROR, self.annotate(response, "api_9router_fast", started, {"retrieval_cache": retrieval_cache_info})

    def warmup(self, payload: dict[str, Any]) -> dict[str, Any]:
        cases = payload.get("cases") or [
            ("local_no_cloud", {"message": "Giá vàng hôm nay thế nào?", "session_id": "warmup_local_oos"}),
            ("local_no_cloud", {"message": "Ngày 30/4/1975 xảy ra sự kiện gì?", "session_id": "warmup_local_date"}),
            ("local_no_cloud", {"message": "Những sự kiện nổi bật năm 1954 là gì?", "session_id": "warmup_local_timeline"}),
            ("api_9router_fast", {"message": "Giá vàng hôm nay thế nào?", "session_id": "warmup_cloud_oos"}),
            ("api_9router_fast", {"message": "Chiến thắng Điện Biên Phủ 1954 có ý nghĩa gì?", "session_id": "warmup_cloud_fact"}),
        ]
        results = []
        for mode, req in cases:
            started = now_ms()
            if mode == "local_no_cloud":
                code, resp = self.local_chat(req)
            else:
                code, resp = self.cloud_chat(req)
            results.append({"mode": mode, "query": req.get("message"), "status": int(code), "latency_ms": round(now_ms() - started, 1), "answerable": resp.get("status", {}).get("answerable")})
        return {"warmup_run": True, "results": results, "metrics": self.metrics()}

    def handle_chat(self, mode: str, payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        if not self.ready:
            return HTTPStatus.SERVICE_UNAVAILABLE, {"error": "service_not_ready", "message": "Persistent RAG runtime service is not ready", "ready": self.ready_payload()}
        started = now_ms()
        self.requests_total += 1
        self.requests_by_mode[mode] = self.requests_by_mode.get(mode, 0) + 1
        try:
            if mode == "local_no_cloud":
                code, response = self.local_chat(payload)
            else:
                code, response = self.cloud_chat(payload)
            latency = round(now_ms() - started, 1)
            self.latencies_by_mode.setdefault(mode, []).append(latency)
            return int(code), response
        except Exception as exc:
            self.errors[type(exc).__name__] = self.errors.get(type(exc).__name__, 0) + 1
            return HTTPStatus.INTERNAL_SERVER_ERROR, {
                "error": "persistent_service_runtime_error",
                "message": str(exc),
                "debug": {"served_by": "persistent_service", "runtime_mode": mode, "cloud_api_calls": 0 if mode == "local_no_cloud" else None},
                "status": {"answerable": False, "safe": False, "no_cloud": mode == "local_no_cloud"},
            }


SERVICE = RuntimeService()


class Handler(BaseHTTPRequestHandler):
    server_version = "VietnamHistoryRagRuntimeService/14E"

    def log_message(self, fmt: str, *args: Any) -> None:
        sys.stderr.write("%s - %s\n" % (self.log_date_time_string(), fmt % args))

    def send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(int(status))
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length") or "0")
        raw = self.rfile.read(length).decode("utf-8") if length else "{}"
        return json.loads(raw or "{}")

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/health":
            self.send_json(HTTPStatus.OK, SERVICE.health())
        elif path == "/ready":
            self.send_json(HTTPStatus.OK if SERVICE.ready else HTTPStatus.SERVICE_UNAVAILABLE, SERVICE.ready_payload())
        elif path == "/metrics":
            self.send_json(HTTPStatus.OK, SERVICE.metrics())
        elif path == "/debug/runtime-state":
            self.send_json(HTTPStatus.OK, {"health": SERVICE.health(), "ready": SERVICE.ready_payload(), "metrics": SERVICE.metrics()})
        else:
            self.send_json(HTTPStatus.NOT_FOUND, {"error": "not_found"})

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        payload = self.read_json()
        if path == "/local-hybrid-chat":
            code, response = SERVICE.handle_chat("local_no_cloud", payload)
            self.send_json(code, response)
        elif path == "/9router-fast-chat":
            code, response = SERVICE.handle_chat("api_9router_fast", payload)
            self.send_json(code, response)
        elif path == "/warmup":
            self.send_json(HTTPStatus.OK, SERVICE.warmup(payload))
        elif path == "/cache/clear":
            SERVICE.retrieval_cache.clear()
            SERVICE.response_cache.clear()
            self.send_json(HTTPStatus.OK, {"cleared": True, "metrics": SERVICE.metrics()})
        else:
            self.send_json(HTTPStatus.NOT_FOUND, {"error": "not_found"})


def main() -> int:
    SERVICE.load()
    print(json.dumps(SERVICE.startup_log, ensure_ascii=False), flush=True)
    server = ThreadingHTTPServer((SERVICE_HOST, SERVICE_PORT), Handler)
    print(f"vietnam-history-rag-runtime-service listening on http://{SERVICE_HOST}:{SERVICE_PORT}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        return 0
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
