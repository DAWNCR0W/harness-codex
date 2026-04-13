"""Simple eval data models reused by tests and docs."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class EvalCase:
    """A single evaluation prompt plus expectations."""

    eval_id: int
    eval_name: str
    prompt: str
    assertions: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, object]:
        return {
            "eval_id": self.eval_id,
            "eval_name": self.eval_name,
            "prompt": self.prompt,
            "assertions": self.assertions,
        }


@dataclass
class EvalExpectation:
    """A single grading result."""

    text: str
    passed: bool
    evidence: str

    def to_dict(self) -> Dict[str, object]:
        return {
            "text": self.text,
            "passed": self.passed,
            "evidence": self.evidence,
        }


@dataclass
class EvalResult:
    """Assertion-based grading output."""

    expectations: List[EvalExpectation] = field(default_factory=list)

    def to_dict(self) -> Dict[str, object]:
        passed = sum(1 for expectation in self.expectations if expectation.passed)
        total = len(self.expectations)
        failed = total - passed
        return {
            "expectations": [item.to_dict() for item in self.expectations],
            "summary": {
                "passed": passed,
                "failed": failed,
                "total": total,
                "pass_rate": 0.0 if total == 0 else round(passed / total, 2),
            },
        }


@dataclass
class TimingRecord:
    """Timing and token metrics captured for an eval run."""

    total_tokens: int
    duration_ms: int

    def to_dict(self) -> Dict[str, object]:
        return {
            "total_tokens": self.total_tokens,
            "duration_ms": self.duration_ms,
            "total_duration_seconds": round(self.duration_ms / 1000.0, 1),
        }

