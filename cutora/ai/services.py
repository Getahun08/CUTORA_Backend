from cutora.catalog.models import Hairstyle

from .models import AIRecommendation, AISession


FACE_SHAPE_TEMPLATES = {
    "OVAL": {
        "good": "complements the balanced proportions of an oval face",
        "neutral": "works with most face shapes, including oval",
    },
    "ROUND": {
        "good": "adds height on top, which balances a wider face",
        "neutral": "can work with round faces depending on personal preference",
    },
    "SQUARE": {
        "good": "softens angular features with layered or textured styling",
        "neutral": "can work with square faces depending on length",
    },
    "OBLONG": {
        "good": "adds width at the sides, which balances a longer face",
        "neutral": "suits longer face shapes when kept at moderate length",
    },
    "HEART": {
        "good": "adds volume near the jaw, balancing a wider forehead",
        "neutral": "works with heart-shaped faces with proper layering",
    },
    "DIAMOND": {
        "good": "balances prominent cheekbones with added volume at the forehead or jaw",
        "neutral": "can complement diamond faces with the right length",
    },
}

MAINTENANCE_TEMPLATES = {
    "LOW": "minimal daily styling needed",
    "MEDIUM": "needs some daily attention to look its best",
    "HIGH": "needs a trim every 3 weeks and daily styling",
}


def score_hairstyles(session: AISession, shop_id):
    face_shape = session.face_shape
    questionnaire = session.questionnaire or {}

    customer_hair_type = questionnaire.get("hair_type", "")
    desired_length = questionnaire.get("desired_length", "")
    max_maintenance = questionnaire.get("max_maintenance", "")

    styles = Hairstyle.objects.filter(
        shop_id=shop_id, is_active=True
    ).prefetch_related("images")

    scored = []
    for style in styles:
        if customer_hair_type and customer_hair_type not in style.hair_types and style.hair_types:
            continue

        score = 0.0
        reasons = []
        considerations = []

        face_fit = style.face_fit or {}
        fit_rating = face_fit.get(face_shape, "neutral")

        if fit_rating == "good":
            score += 40.0
            template = FACE_SHAPE_TEMPLATES.get(face_shape, {}).get("good", "")
            if template:
                reasons.append(template)
        elif fit_rating == "neutral":
            score += 20.0
        elif fit_rating == "avoid":
            continue

        if desired_length and style.length == desired_length:
            score += 15.0
        elif desired_length:
            score += 5.0

        maint_map = {"LOW": 1, "MEDIUM": 2, "HIGH": 3}
        if max_maintenance:
            style_level = maint_map.get(style.maintenance, 2)
            pref_level = maint_map.get(max_maintenance, 3)
            if style_level <= pref_level:
                score += 15.0
            else:
                score += 5.0
                considerations.append(MAINTENANCE_TEMPLATES.get(style.maintenance, ""))

        if customer_hair_type in style.hair_types:
            score += 10.0
            reasons.append(f"designed for {customer_hair_type.lower()} hair")

        scored.append({
            "hairstyle": style,
            "score": score,
            "reasons": reasons,
            "considerations": considerations,
        })

    scored.sort(key=lambda x: x["score"], reverse=True)
    top = scored[:5]

    recommendations = []
    for rank, item in enumerate(top, start=1):
        rec = AIRecommendation.objects.create(
            session=session,
            hairstyle=item["hairstyle"],
            rank=rank,
            score=item["score"],
            reasons=item["reasons"],
            considerations=item["considerations"],
        )
        recommendations.append(rec)

    return recommendations
