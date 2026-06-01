#!/usr/bin/env python3
"""Start the final release runtime with the canonical Stage20G2 profile only."""

from __future__ import annotations

import os
import runpy
from pathlib import Path


os.environ.setdefault("RAG_RELEASE_PROFILE_ONLY", "true")
os.environ.setdefault("RAG_DATA_PROFILE", "stage20g2_candidate")
os.environ.setdefault("RAG_API_DATA_PROFILE", "stage20g2_candidate")
os.environ.setdefault("RAG_API_RETRIEVAL_PROVIDER", "local")
os.environ.setdefault("RAG_SERVICE_HOST", "127.0.0.1")
os.environ.setdefault("RAG_SERVICE_PORT", "31114")

SERVICE_SCRIPT = Path(__file__).with_name("persistent-rag-runtime-service.py")
runpy.run_path(str(SERVICE_SCRIPT), run_name="__main__")
