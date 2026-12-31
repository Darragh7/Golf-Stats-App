"""Handicap differential helpers used by the round-entry routes and tests."""

COURSE_RATINGS = {
    "Blarney": 71,
    "Lee Valley": 70,
    "Cork": 72,
    "Kinsale": 70,
    "Douglas": 71,
    "Mahon": 70,
    "Muskerry": 71,
    "Monkestown": 71,
    "Raffeen Creek": 68,
    "Fota Island Resort": 71,
}

SLOPE_RATINGS = {
    "Blarney": 100,
    "Lee Valley": 99,
    "Cork": 109,
    "Kinsale": 95,
    "Douglas": 97,
    "Mahon": 95,
    "Muskerry": 102,
    "Monkestown": 94,
    "Raffeen Creek": 90,
    "Fota Island Resort": 93,
}


def handicap_differential(score, course_name):
    """Return (score − course rating) × 113 / slope rating, rounded to 1 d.p."""
    course_rating = COURSE_RATINGS.get(course_name)
    slope_rating = SLOPE_RATINGS.get(course_name)
    if not course_rating or not slope_rating:
        return None
    return round((score - course_rating) * (113.0 / slope_rating), 1)
