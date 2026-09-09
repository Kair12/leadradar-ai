import re
from .base import AIProvider


class MockAIProvider(AIProvider):
    model_name = "mock-rules-v1"

    async def analyze_comment(self, context):
        text = context["comment_text"].lower()
        services = context.get("services", [])
        words = [
            w.lower()
            for s in services
            for k in [s["name"], *s.get("keywords", [])]
            for w in re.findall(r"\w+", k)
            if len(w) > 3
        ]
        match = any(w[:5] in text for w in words)
        spam = any(w in text for w in ["заработок без", "переходи по ссылке", "реклама!"])
        intent = "NO_INTENT"
        if any(w in text for w in ["готовы заказать", "хочу заказать", "куплю"]):
            intent = "BUYING_INTENT"
        elif any(w in text for w in ["ищу", "нужна бригада", "кто занимается"]):
            intent = "SERVICE_SEARCH"
        elif "посоветуйте" in text:
            intent = "RECOMMENDATION_REQUEST"
        elif any(w in text for w in ["сколько", "цену", "стоимость"]):
            intent = "PRICE_INQUIRY"
        elif "ужасн" in text:
            intent = "COMPLAINT"
        elif any(w in text for w in ["красиво", "спасибо"]):
            intent = "GENERAL_INTEREST"
        urgent = any(w in text for w in ["срочно", "этом месяце"])
        target = context.get("location", "")
        # Demo classifier: conservative textual match, no invented entities.
        location = target if target and target.lower()[:5] in text else None
        budget = re.search(r"(?:бюджет)\s+[^.!?]+", context["comment_text"], re.I)
        commercial = intent in (
            "BUYING_INTENT",
            "SERVICE_SEARCH",
            "RECOMMENDATION_REQUEST",
            "PRICE_INQUIRY",
        )
        product = next(
            (
                s["name"]
                for s in services
                if any(w[:5] in text for w in re.findall(r"\w+", s["name"].lower()) if len(w) > 3)
            ),
            None,
        )
        return {
            "language": "ru",
            "is_spam": spam,
            "is_relevant": match,
            "is_lead": commercial and match and not spam,
            "intent": intent,
            "intent_confidence": 0.9 if commercial else 0.75,
            "urgency": "HIGH" if urgent else "UNKNOWN",
            "product": product,
            "location": location,
            "budget_text": budget.group() if budget else None,
            "sentiment": "NEGATIVE" if intent == "COMPLAINT" else "NEUTRAL",
            "reason": "Пользователь явно интересуется услугой компании."
            if commercial and match
            else "Нет подтверждённого коммерческого интереса к услугам компании.",
            "signals": {
                "commercial_intent": commercial,
                "service_match": match,
                "location_match": bool(location),
                "urgency_signal": urgent,
                "budget_signal": bool(budget),
            },
        }
