import re
from typing import Dict, List, Any

# Regular expression patterns for dimension detection
LOCATION_PATTERN = re.compile(
    r"\b(hostel|hall|block|wing|tower|room|floor|lab|laboratory|classroom|"
    r"lecture\s+hall|canteen|mess|cafeteria|library|auditorium|audi|ground|"
    r"gym|sports|gate|parking|corridor|pathway|walkway|washroom|toilet|"
    r"restroom|bathroom|shuttle|bus|academic\s+block|campus|building|"
    r"department|reception|clinic|medical\s+centre)\b|\b(room\s*\d+|block\s*[a-z0-9]+)\b",
    re.IGNORECASE
)

PROBLEM_PATTERN = re.compile(
    r"\b(wi-?fi|wifi|internet|network|router|connection|speed|lan|signal|"
    r"projector|screen|display|speaker|audio|mic|microphone|sound|"
    r"fan|ac|air\s*condition(?:er|ing)?|cooling|heating|ventilation|"
    r"light|bulb|tube\s*light|switch|socket|plug|power|electricity|circuit|"
    r"wire|wiring|cable|spark|sparking|short\s*circuit|"
    r"water|tap|pipe|plumbing|leak|leaking|flooding|drain|drainage|flush|"
    r"drinking\s*water|purifier|cooler|hot\s*water|geyser|"
    r"food|meal|hygiene|stale|undercooked|taste|insect|cockroach|pest|"
    r"lift|elevator|door|window|lock|key|handle|staircase|railing|handrail|"
    r"chair|desk|table|bench|furniture|bookshelf|blackboard|whiteboard|"
    r"computer|pc|desktop|monitor|mouse|keyboard|printer|scanner|"
    r"portal|website|login|registration|fee|receipt|marks|attendance|"
    r"bus|shuttle|seat|brake|vehicle|driver|transport|fare|"
    r"cctv|camera|security|guard|gate|boundary|fence|theft|fight|altercation|"
    r"gas|chemical|smoke|fire|smell|odour|trash|dustbin|garbage|waste|mosquito)\b",
    re.IGNORECASE
)

TIMELINE_PATTERN = re.compile(
    r"\b(since|yesterday|today|tonight|this\s+morning|last\s+night|past\s+\d+|"
    r"for\s+(?:the\s+)?(?:past\s+)?\d+\s+(?:hours?|days?|weeks?|months?)|"
    r"\d+\s+(?:hours?|days?|weeks?)\s+ago|recently|always|continuously|"
    r"repeatedly|intermittent(?:ly)?|ongoing|frequently|often|every\s+day|"
    r"started|began|from\s+\w+day|current(?:ly)?)\b",
    re.IGNORECASE
)

IMPACT_PATTERN = re.compile(
    r"\b(all|multiple|several|entire|whole|batch|everyone|students?|"
    r"class|group|residents?|roommates?|devices?|laptops?|phones?|"
    r"urgent|emergency|hazard|dangerous?|safety|injury|fall|"
    r"unable\s+to|prevent(?:ing)?|disrupt(?:ing)?|cannot|can't\s+study|"
    r"exam|submission|deadline)\b",
    re.IGNORECASE
)

# Extremely generic short phrases that denote very vague complaints
GENERIC_VAGUE_PATTERNS = [
    r"^(?:it\s+is\s+|it\'?s\s+)?not\s+working\.?$",
    r"^(?:please\s+)?fix\s+it\.?$",
    r"^(?:there\s+is\s+a\s+)?problem\.?$",
    r"^broken\.?$",
    r"^help\.?$",
    r"^issue\.?$",
    r"^bad\.?$"
]


def check_complaint_clarity(text: str) -> Dict[str, Any]:
    """
    Analyses complaint text for clarity and completeness.
    Returns:
      - clarity_status: 'Clear' | 'Needs more details' | 'Too vague'
      - score: integer from 0 to 100
      - suggestions: List of actionable suggestions
      - detected_dimensions: breakdown of presence of location, problem, timeline, impact
    """
    cleaned = (text or "").strip()
    length = len(cleaned)
    words = cleaned.split()
    word_count = len(words)

    if word_count == 0:
        return {
            "clarity_status": "Too vague",
            "score": 0,
            "suggestions": [
                "Please describe what issue you are experiencing.",
                "Mention the location or building where the issue is occurring."
            ],
            "detected_dimensions": {
                "has_location": false,
                "has_problem": false,
                "has_timeline": false,
                "has_impact": false
            }
        }

    # Check for hyper-generic vague phrases
    is_generic = any(re.match(pat, cleaned, re.IGNORECASE) for pat in GENERIC_VAGUE_PATTERNS)

    has_location = bool(LOCATION_PATTERN.search(cleaned))
    has_problem = bool(PROBLEM_PATTERN.search(cleaned))
    has_timeline = bool(TIMELINE_PATTERN.search(cleaned))
    has_impact = bool(IMPACT_PATTERN.search(cleaned))

    dimensions_count = sum([has_location, has_problem, has_timeline, has_impact])

    suggestions: List[str] = []

    if not has_location:
        suggestions.append("Mention your location, hostel block, room number, or classroom (e.g. 'Hostel Block B, Room 204').")
    if not has_problem:
        suggestions.append("Specify which equipment, fixture, or service is not functioning properly.")
    if not has_timeline:
        suggestions.append("Explain when the problem started (e.g. 'since this morning', 'for the past 2 days').")
    if not has_impact and dimensions_count < 3:
        suggestions.append("Mention whether the problem affects all devices/students or causes safety/study disruption.")

    # Calculate score
    base_score = 15
    if word_count >= 6:
        base_score += 15
    if word_count >= 15:
        base_score += 10
    if length >= 60:
        base_score += 10

    dimension_score = dimensions_count * 15
    score = min(100, base_score + dimension_score)

    if is_generic or length < 25 or (dimensions_count <= 1 and length < 40):
        clarity_status = "Too vague"
        score = min(score, 35)
    elif dimensions_count >= 3 or (has_location and has_problem and length >= 60):
        clarity_status = "Clear"
        score = max(score, 75)
    else:
        clarity_status = "Needs more details"
        score = max(40, min(score, 70))

    # If status is clear, limit suggestions to a helpful tip or none
    if clarity_status == "Clear" and len(suggestions) > 1:
        suggestions = suggestions[:1]

    return {
        "clarity_status": clarity_status,
        "score": score,
        "clarity_score": score,
        "suggestions": suggestions,
        "detected_dimensions": {
            "has_location": has_location,
            "has_problem": has_problem,
            "has_timeline": has_timeline,
            "has_impact": has_impact
        }
    }
