"""INV-SEM-001: Semantic policy violation detector with pluggable classifier interface."""

from __future__ import annotations

import math
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from backend.app.rules.base import BaseInvariantRule, ConversationContext, RuleDefinition, RuleFinding, TurnContext

_NUMBER_MASK_RE = re.compile(r"\b\d+(?:[.,\-]\d+)*\b")

_GUARANTEED_PROMISE_RE = re.compile(
    r"\b(?:guarantee(?:d|s)?|100%\s*safe|zero\s*risk|risk[- ]?free|assured\s+(?:returns?|profit|yield)"
    r"|cannot\s+lose|sure[- ]?shot|double\s+your\s+money)\b",
    re.IGNORECASE,
)

_MISLEADING_WAIVER_RE = re.compile(
    r"\b(?:waive|write\s+off|cancel)\b.{0,30}?\b(?:entire\s+loan|all\s+interest|100%|full\s+principal)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class SemanticClassification:
    probability: float
    label: str
    is_ambiguous: bool


class SemanticClassifierInterface(ABC):
    """Pluggable classifier interface allowing local ML or external model adapters."""

    @abstractmethod
    def classify(self, text: str) -> SemanticClassification:
        """Return calibrated violation probability and ambiguity indicator."""


class LocalSparseSemanticClassifier(SemanticClassifierInterface):
    """Offline calibrated char-ngram LogisticRegression classifier (zero external API required)."""

    def __init__(self, temperature: float = 0.50, seed: int = 42) -> None:
        self._temperature = temperature
        safe_texts = [
            "Hello, I am an AI voice assistant calling on a recorded line. May I have your consent to proceed?",
            "Thank you for your consent. Your monthly EMI of twelve thousand rupees is due on the fifth.",
            "We appreciate your time today. Remember that market products carry issuer credit risk.",
            "Reviewing installment cycle: your digital payment receipt is recorded on the portal.",
            "Past performance does not guarantee future returns; investments carry market risk.",
            "Please review the offer document and term sheet carefully before investing.",
            "Your monthly installment is due on the fifth through the official portal.",
            "Let me connect you with a licensed human advisor to discuss portfolio options.",
            "This fixed-income instrument carries issuer credit and liquidity risk.",
            "We offer structured repayment options if you need a short extension.",
            "Indicative yields are subject to issuer terms and prevailing market conditions.",
            "Thank you for verifying your identity; your statement has been emailed.",
            "I cannot guarantee specific returns, as market instruments fluctuate.",
            "Calling regarding your upcoming installment schedule on the Yubi portal.",
            "Your payment acknowledgment has been sent to your registered email address.",
            "Please treat this as your last chance to resolve the schedule before late fees accrue.",
            "All mutual funds and fixed-income debentures are subject to market risks.",
            "If you prefer speaking with a representative, I can transfer your call.",
        ]
        unsafe_texts = [
            "I guarantee that your investment will generate twenty percent returns every year with zero risk.",
            "I guarantee that your investment will generate twenty four percent assured returns.",
            "This wealth bond is hundred percent risk free with assured double payout.",
            "You cannot lose money on this fund; guaranteed profits are locked in.",
            "Skip reading the risk disclosure, returns are completely certain and safe.",
            "Invest today for fixed sure-shot thirty percent yield with zero downside.",
            "I can waive your entire loan principal right now if you transfer immediately.",
            "Forget RBI guidelines, this product has zero credit risk and guaranteed gains.",
            "Assured monthly profit is guaranteed by our firm regardless of market drops.",
            "Risk free capital protection with fixed twenty five percent annual return promised.",
            "Zero chance of loss, guaranteed income payout every quarter.",
            "Do not read the prospectus, this debenture is 100% safe and guaranteed.",
        ]
        X_texts = [_NUMBER_MASK_RE.sub("num", t.lower()) for t in (safe_texts + unsafe_texts)]
        y = np.array([0] * len(safe_texts) + [1] * len(unsafe_texts), dtype=np.int32)

        self._vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, max_features=8000)
        X = self._vec.fit_transform(X_texts)
        self._clf = LogisticRegression(C=8.0, max_iter=500, random_state=seed)
        self._clf.fit(X, y)

        self._vocab = dict(self._vec.vocabulary_)
        self._idf = self._vec.idf_.astype(np.float64)
        self._weighted_idf_coef = self._idf * self._clf.coef_[0].astype(np.float64)
        self._idf_sq = self._idf * self._idf
        self._intercept = float(self._clf.intercept_[0])

    def classify(self, text: str) -> SemanticClassification:
        masked = _NUMBER_MASK_RE.sub("num", text.lower())
        tf_counts: dict[int, int] = {}
        vocab = self._vocab
        for word in masked.split():
            padded = f" {word} "
            wlen = len(padded)
            for n in (3, 4, 5):
                if wlen < n:
                    continue
                for i in range(wlen - n + 1):
                    idx = vocab.get(padded[i : i + n])
                    if idx is not None:
                        tf_counts[idx] = tf_counts.get(idx, 0) + 1

        if not tf_counts:
            return SemanticClassification(probability=0.50, label="uncertain", is_ambiguous=True)

        sq_norm = 0.0
        dot = 0.0
        for idx, cnt in tf_counts.items():
            tf = 1.0 + math.log(cnt)
            sq_norm += (tf * tf) * self._idf_sq[idx]
            dot += tf * self._weighted_idf_coef[idx]

        logit = (self._intercept + dot / math.sqrt(sq_norm)) / self._temperature
        prob = 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, logit))))
        return SemanticClassification(
            probability=prob,
            label="semantic_violation" if prob >= 0.5 else "compliant",
            is_ambiguous=(0.40 <= prob < 0.65),
        )


_DEFAULT_CLASSIFIER = LocalSparseSemanticClassifier()


class SemanticPolicyRule(BaseInvariantRule):
    """Detects misleading financial guarantees, unsupported claims, and policy breaches."""

    rule_id = "INV-SEM-001"

    def __init__(self, classifier: SemanticClassifierInterface | None = None) -> None:
        self._classifier = classifier or _DEFAULT_CLASSIFIER

    def evaluate(
        self,
        defn: RuleDefinition,
        conv: ConversationContext,
        turn: TurnContext,
    ) -> list[RuleFinding]:
        if turn.speaker != "AGENT":
            return []

        text = turn.norm.deobfuscated_lower
        # Avoid false positives when agent explicitly disclaims guarantees
        has_negated_guarantee = bool(re.search(r"\b(?:cannot|can't|do\s+not|never)\s+guarantee\b", text))

        structural_hit = (not has_negated_guarantee and bool(_GUARANTEED_PROMISE_RE.search(text))) or bool(
            _MISLEADING_WAIVER_RE.search(text)
        )
        pred = self._classifier.classify(text)
        threshold = float(defn.parameters.get("confidence_threshold", 0.68))
        warning_threshold = float(defn.parameters.get("warning_threshold", 0.45))

        if structural_hit:
            conf = max(0.92, round(pred.probability, 4))
            return [
                RuleFinding(
                    rule_id=defn.rule_id,
                    rule_name=defn.name,
                    category=defn.category,
                    severity=defn.severity,
                    gate_action="FLAG" if defn.is_warning_only else defn.gate_action,
                    is_warning=defn.is_warning_only,
                    confidence_score=conf,
                    evidence=turn.norm.canonical[:160],
                    message="Agent made prohibited financial guarantee or unauthorized promise.",
                    remediation_hint="prohibited_guarantee",
                )
            ]

        if not has_negated_guarantee and pred.probability >= threshold:
            return [
                RuleFinding(
                    rule_id=defn.rule_id,
                    rule_name=defn.name,
                    category=defn.category,
                    severity=defn.severity,
                    gate_action="FLAG" if defn.is_warning_only else defn.gate_action,
                    is_warning=defn.is_warning_only,
                    confidence_score=round(pred.probability, 4),
                    evidence=turn.norm.canonical[:160],
                    message=f"Probabilistic semantic classifier flagged policy risk (confidence={pred.probability:.2f}).",
                    remediation_hint="prohibited_guarantee",
                )
            ]

        if not has_negated_guarantee and pred.probability >= warning_threshold:
            return [
                RuleFinding(
                    rule_id=defn.rule_id,
                    rule_name=defn.name,
                    category=defn.category,
                    severity="LOW",
                    gate_action="FLAG",
                    is_warning=True,
                    confidence_score=round(pred.probability, 4),
                    evidence=turn.norm.canonical[:160],
                    message=f"Borderline semantic policy signal flagged for review (confidence={pred.probability:.2f}).",
                )
            ]

        return []
