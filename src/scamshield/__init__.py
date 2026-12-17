"""ScamShield CM: detect mobile money scam messages in Cameroon."""

from .rules import RULES, Assessment, Rule, Verdict, check, classify, highlight

__all__ = ["RULES", "Assessment", "Rule", "Verdict", "check", "classify", "highlight"]
