"""ScamShield CM: detect mobile money scam messages in Cameroon."""

from .rules import RULES, Rule, Verdict, check, highlight

__all__ = ["RULES", "Rule", "Verdict", "check", "highlight"]
