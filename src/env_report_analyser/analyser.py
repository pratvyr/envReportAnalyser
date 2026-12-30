"""Pipeline: extract -> score -> summarise (provider) -> cluster."""
from __future__ import annotations

import logging

from .clustering import cluster_texts
from .config import Config
from .extraction import extract
from .models import AnalysisResult
from .providers import ChatMessage, ProviderError, get_provider
from .scoring import score_severity
from .summarise import extractive_summary

log = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You summarise environmental incident reports in 2-3 factual sentences. "
    "Do not invent locations, numbers or causes that are not in the report."
)


def analyse_reports(texts: list, config: Config = None, provider=None) -> list:
    config = config or Config()
    provider = provider or get_provider(config)
    results, clean_texts = [], []

    for i, raw in enumerate(texts):
        text = (raw or "").strip()
        truncated = len(text) > config.max_chars
        if truncated:
            log.warning("report %d truncated from %d chars", i, len(text))
            text = text[:config.max_chars]
        clean_texts.append(text)
        entities = extract(text)
        severity = score_severity(entities, text)
        try:
            resp = provider.complete([
                ChatMessage("system", SYSTEM_PROMPT),
                ChatMessage("user", f"Summarise this report.\nREPORT:\n{text}"),
            ])
            summary, provider_name = resp.text, resp.provider
        except ProviderError as exc:
            # A dead API key should not lose the whole batch: fall back to
            # extractive summary and say so in the output.
            log.error("provider failed (%s); using extractive fallback", exc)
            summary = "[extractive fallback] " + extractive_summary(text)
            provider_name = "extractive-fallback"
        results.append(AnalysisResult(
            report_id=f"R{i + 1:03d}",
            text_preview=text[:160],
            entities=entities, severity=severity, summary=summary,
            provider=provider_name, truncated=truncated,
        ))

    if len(clean_texts) > 1:
        for result, cid in zip(results, cluster_texts(clean_texts, config.cluster_threshold)):
            result.cluster_id = cid
    elif results:
        results[0].cluster_id = 0
    return results
