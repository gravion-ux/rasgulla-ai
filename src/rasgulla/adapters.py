"""Provider-neutral model adapter interface.

The default adapter is local and deterministic: it needs no API key and makes
no network call. Another provider can be plugged in by implementing the
``ModelAdapter`` protocol and registering it.
"""
from __future__ import annotations

from typing import Protocol, runtime_checkable

from .model_store import (
    ModelServer,
    discover_slots,
)

__all__ = [
    "ADAPTERS",
    "LocalModelAdapter",
    "ModelAdapter",
    "NullAdapter",
    "StaticAdapter",
    "available_adapters",
    "get_adapter",
]


@runtime_checkable
class ModelAdapter(Protocol):
    """The interface every model adapter implements."""

    name: str

    def generate_test_plan(self, findings) -> list[dict]:
        """Return a test plan for the given findings."""
        ...


class StaticAdapter:
    """Deterministic local adapter: no model, no network, no API key."""

    name = "static"

    def generate_test_plan(self, findings) -> list[dict]:
        from .testplan import build_test_plan

        return build_test_plan(findings)


class NullAdapter:
    """Adapter that produces no test plan."""

    name = "null"

    def generate_test_plan(self, findings) -> list[dict]:
        return []


class LocalModelAdapter:
    """Adapter that talks to a locally served model via the model store.

    Discovers an installed local model slot, starts its server, and asks the
    model to produce a test plan for each finding. No provider, model or
    endpoint identifier is hard-coded: the manifest in the store names the
    server command and the weights live outside the repository.
    """

    name = "local-model"

    def generate_test_plan(self, findings) -> list[dict]:
        slots = discover_slots()
        if not slots:
            raise ValueError(
                "no local model slot found; register one first, "
                "then rerun with --adapter local-model"
            )
        slot = slots[0]
        server = ModelServer(slot)
        try:
            server.start()
            client = server.client()
            return [self._plan_entry(client, finding) for finding in findings]
        finally:
            server.stop()

    @staticmethod
    def _build_prompt(finding: dict) -> str:
        rule_id = finding.get("rule_id", "unknown")
        message = finding.get("message", "")
        path = finding.get("path", "unknown")
        line = finding.get("line", 0)
        evidence = finding.get("evidence", "")
        recommendation = finding.get("recommendation", "")
        cwe = finding.get("cwe", "")
        owasp = finding.get("owasp_llm", "")
        return (
            "You are a security test-plan writer. Write one test-plan entry "
            "for the following static-analysis finding. Return plain text with "
            "three sections: OBJECTIVE, STEPS, VERIFICATION.\n\n"
            f"Rule: {rule_id}\n"
            f"Message: {message}\n"
            f"Location: {path}:{line}\n"
            f"Evidence: {evidence}\n"
            f"Recommendation: {recommendation}\n"
            f"CWE: {cwe or '(none)'}\n"
            f"OWASP LLM: {owasp or '(none)'}\n"
        )

    # The plan entry is short structured text; capping the generation keeps
    # one finding from consuming an unbounded budget.
    MAX_PLAN_TOKENS = 512

    @staticmethod
    def _plan_entry(client, finding: dict) -> dict:
        answer = client.chat(
            [{"role": "user", "content": LocalModelAdapter._build_prompt(finding)}],
            max_tokens=LocalModelAdapter.MAX_PLAN_TOKENS,
        )["content"]
        lines = [line.strip() for line in answer.strip().splitlines() if line.strip()]
        objective = ""
        steps: list[str] = []
        verification = ""
        section = None
        for line in lines:
            upper = line.upper()
            if upper.startswith("OBJECTIVE"):
                section = "objective"
                objective = line.split(":", 1)[1].strip() if ":" in line else ""
                continue
            if upper.startswith("STEPS"):
                section = "steps"
                continue
            if upper.startswith("VERIFICATION"):
                section = "verification"
                verification = line.split(":", 1)[1].strip() if ":" in line else ""
                continue
            if section == "steps" and line:
                steps.append(line.lstrip("-• ").strip())
            elif section == "objective" and line and not objective:
                objective = line
        if not objective:
            objective = answer.strip()
        if not steps:
            steps = [
                "Review the model-generated objective above.",
                "Apply the fix described by the model.",
                "Verify with a local test.",
            ]
        if not verification:
            verification = "A local test confirms the weakness no longer appears."
        return {
            "rule_id": finding.get("rule_id", ""),
            "severity": finding.get("severity", "medium"),
            "confidence": finding.get("confidence", "medium"),
            "cwe": finding.get("cwe", ""),
            "owasp_llm": finding.get("owasp_llm", ""),
            "location": f"{finding.get('path', 'unknown')}:{finding.get('line', 0)}",
            "objective": objective,
            "steps": steps,
            "verification": verification,
        }


ADAPTERS = {
    "static": StaticAdapter,
    "null": NullAdapter,
    "local-model": LocalModelAdapter,
}


def available_adapters() -> list[str]:
    """Return the names of the registered adapters."""
    return sorted(ADAPTERS)


def get_adapter(name: str = "static") -> ModelAdapter:
    """Return the adapter registered under ``name``."""
    key = (name or "static").strip().lower()
    if key not in ADAPTERS:
        raise ValueError(
            f"unknown adapter {name!r}; available adapters: {', '.join(available_adapters())}"
        )
    return ADAPTERS[key]()
