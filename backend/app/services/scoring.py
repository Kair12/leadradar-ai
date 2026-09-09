from app.core.config import settings
from app.schemas.analysis import AnalysisOutput

INTENT_POINTS = {
    "BUYING_INTENT": 40,
    "SERVICE_SEARCH": 35,
    "PRODUCT_SEARCH": 35,
    "RECOMMENDATION_REQUEST": 30,
    "PRICE_INQUIRY": 20,
    "GENERAL_INTEREST": 10,
}


def lead_score(analysis: AnalysisOutput) -> int:
    if analysis.is_spam or not analysis.is_relevant:
        return 0
    score = INTENT_POINTS.get(analysis.intent, 0)
    score += 20 if analysis.signals.service_match else 0
    score += 15 if analysis.signals.location_match else 0
    score += 15 if analysis.urgency == "HIGH" else 8 if analysis.urgency == "MEDIUM" else 0
    score += 10 if analysis.signals.budget_signal else 0
    if analysis.intent == "COMPLAINT" and not analysis.signals.commercial_intent:
        score -= 20
    return max(0, min(100, score))


def temperature(score: int) -> str:
    return (
        "HOT"
        if score >= settings.hot_threshold
        else "WARM"
        if score >= settings.warm_threshold
        else "COLD"
    )
