"""
chatbot.py — symptom analysis engine for the conversational symptom checker.

Design:
- SYMPTOMS: a dictionary of canonical symptoms, each with phrasing variants
  (for free-text matching), a department, a base urgency, and a category
  (used to build the checklist UI).
- extract_symptoms(): matches free text against phrases (substring) AND
  tolerates typos on single-word symptoms via fuzzy matching.
- compute_result(): combines matched symptoms + patient-reported duration
  and severity into a final department recommendation and urgency level.
"""

import difflib
import re

SYMPTOMS = {
    # ---------------- Cardiology ----------------
    "chest_pain": {
        "label": "Chest pain / tightness",
        "phrases": ["chest pain", "chest tightness", "chest pressure", "pain in chest", "tight chest"],
        "department": "Cardiology", "urgency": "High", "category": "Heart & Circulation",
    },
    "shortness_of_breath": {
        "label": "Shortness of breath",
        "phrases": ["shortness of breath", "difficulty breathing", "trouble breathing",
                    "breathless", "cant breathe", "can't breathe", "hard to breathe", "gasping for air"],
        "department": "Cardiology", "urgency": "High", "category": "Heart & Circulation",
    },
    "palpitations": {
        "label": "Heart palpitations / racing heart",
        "phrases": ["palpitations", "irregular heartbeat", "racing heart", "heart racing", "heart pounding"],
        "department": "Cardiology", "urgency": "Medium", "category": "Heart & Circulation",
    },
    "high_bp": {
        "label": "High blood pressure",
        "phrases": ["high blood pressure", "hypertension", "elevated bp"],
        "department": "Cardiology", "urgency": "Medium", "category": "Heart & Circulation",
    },
    "leg_swelling": {
        "label": "Swelling in legs / ankles",
        "phrases": ["swelling in legs", "swollen ankles", "swollen legs", "leg swelling"],
        "department": "Cardiology", "urgency": "Medium", "category": "Heart & Circulation",
    },

    # ---------------- Neurology ----------------
    "stroke_signs": {
        "label": "Sudden numbness/weakness or slurred speech",
        "phrases": ["sudden numbness", "sudden weakness", "slurred speech", "face drooping", "one sided weakness"],
        "department": "Neurology", "urgency": "High", "category": "Brain & Nerves",
    },
    "seizure": {
        "label": "Seizure or loss of consciousness",
        "phrases": ["seizure", "convulsion", "loss of consciousness", "fainting", "blacked out", "passed out"],
        "department": "Neurology", "urgency": "High", "category": "Brain & Nerves",
    },
    "severe_headache": {
        "label": "Severe/worst-ever headache",
        "phrases": ["severe headache", "worst headache", "thunderclap headache"],
        "department": "Neurology", "urgency": "High", "category": "Brain & Nerves",
    },
    "headache": {
        "label": "Headache / migraine",
        "phrases": ["headache", "migraine", "head pain"],
        "department": "Neurology", "urgency": "Medium", "category": "Brain & Nerves",
    },
    "dizziness": {
        "label": "Dizziness / vertigo",
        "phrases": ["dizziness", "dizzy", "vertigo", "lightheaded", "light headed"],
        "department": "Neurology", "urgency": "Medium", "category": "Brain & Nerves",
    },
    "numbness": {
        "label": "Numbness / tingling",
        "phrases": ["numbness", "tingling", "pins and needles"],
        "department": "Neurology", "urgency": "Medium", "category": "Brain & Nerves",
    },
    "memory_confusion": {
        "label": "Memory loss / confusion / tremor",
        "phrases": ["memory loss", "confusion", "tremor", "shaking hands", "blurred vision", "forgetfulness"],
        "department": "Neurology", "urgency": "Medium", "category": "Brain & Nerves",
    },

    # ---------------- Orthopedics ----------------
    "fracture": {
        "label": "Suspected fracture / can't move joint",
        "phrases": ["broken bone", "fracture", "unable to move joint", "deformed limb", "cant move my arm", "cant move my leg"],
        "department": "Orthopedics", "urgency": "High", "category": "Bones, Joints & Muscles",
    },
    "joint_back_pain": {
        "label": "Joint / back / knee / shoulder pain",
        "phrases": ["joint pain", "back pain", "knee pain", "shoulder pain", "hip pain", "neck pain"],
        "department": "Orthopedics", "urgency": "Medium", "category": "Bones, Joints & Muscles",
    },
    "sprain_stiffness": {
        "label": "Sprain / muscle pain / stiffness",
        "phrases": ["sprain", "muscle pain", "swelling in joint", "stiffness", "muscle cramp", "pulled muscle"],
        "department": "Orthopedics", "urgency": "Low", "category": "Bones, Joints & Muscles",
    },

    # ---------------- Dermatology ----------------
    "changing_mole": {
        "label": "Rapidly changing or bleeding mole",
        "phrases": ["rapidly growing mole", "bleeding mole", "changing mole", "mole changed color", "new mole"],
        "department": "Dermatology", "urgency": "Medium", "category": "Skin & Hair",
    },
    "rash": {
        "label": "Rash / itching / hives",
        "phrases": ["rash", "itching", "itchy skin", "skin lesion", "hives", "red spots on skin"],
        "department": "Dermatology", "urgency": "Low", "category": "Skin & Hair",
    },
    "skin_general": {
        "label": "Acne / hair loss / dry or discolored skin",
        "phrases": ["acne", "hair loss", "skin discoloration", "dry skin", "pimples", "balding"],
        "department": "Dermatology", "urgency": "Low", "category": "Skin & Hair",
    },

    # ---------------- Oncology ----------------
    "cancer_warning_signs": {
        "label": "Unexplained weight loss / persistent lump / unusual bleeding",
        "phrases": ["unexplained weight loss", "persistent lump", "unusual bleeding", "night sweats", "blood in stool"],
        "department": "Oncology", "urgency": "Medium", "category": "General & Whole-Body",
    },
    "lump_fatigue": {
        "label": "Lump / persistent fatigue",
        "phrases": ["lump", "persistent fatigue", "swollen lymph node"],
        "department": "Oncology", "urgency": "Low", "category": "General & Whole-Body",
    },

    # ---------------- General Medicine ----------------
    "severe_general": {
        "label": "Severe abdominal pain / vomiting blood / high fever",
        "phrases": ["severe abdominal pain", "vomiting blood", "high fever", "cant keep food down"],
        "department": "General Medicine", "urgency": "High", "category": "General & Whole-Body",
    },
    "fever_cold": {
        "label": "Fever / cough / cold / sore throat",
        "phrases": ["fever", "cough", "sore throat", "cold", "flu", "runny nose", "congestion"],
        "department": "General Medicine", "urgency": "Low", "category": "General & Whole-Body",
    },
    "stomach_general": {
        "label": "Nausea / vomiting / diarrhea / body ache",
        "phrases": ["nausea", "vomiting", "diarrhea", "stomach ache", "body ache", "fatigue", "tired all the time"],
        "department": "General Medicine", "urgency": "Low", "category": "General & Whole-Body",
    },
}

URGENCY_ORDER = {"High": 3, "Medium": 2, "Low": 1}
URGENCY_LABEL = {3: "High", 2: "Medium", 1: "Low"}

DURATION_OPTIONS = ["Just started (today)", "A few days", "More than a week"]
SEVERITY_OPTIONS = ["Mild", "Moderate", "Severe"]

EMERGENCY_MESSAGE = (
    "⚠️ Some of the symptoms you described can be signs of a medical emergency. "
    "If this is a real emergency, please call your local emergency number or go to "
    "the nearest emergency room immediately — do not wait for an appointment."
)

DISCLAIMER = (
    "This tool gives a general suggestion based on the symptoms you describe. "
    "It is **not a medical diagnosis**. Always consult a qualified doctor for "
    "an accurate assessment."
)

_SINGLE_WORD_VOCAB = {}
for _sid, _data in SYMPTOMS.items():
    for _phrase in _data["phrases"]:
        if " " not in _phrase:
            _SINGLE_WORD_VOCAB[_phrase] = _sid


def get_categories():
    """Returns {category_name: [symptom_id, ...]} for building the checklist UI."""
    categories = {}
    for sid, data in SYMPTOMS.items():
        categories.setdefault(data["category"], []).append(sid)
    return categories


def extract_symptoms(text: str) -> set:
    """
    Returns a set of matched symptom_ids from free text.
    Step 1: exact substring match against all known phrases (handles multi-word phrases).
    Step 2: fuzzy match individual words against the single-word vocabulary,
            to tolerate typos like 'feaver' -> 'fever' or 'coff' -> 'cough'.
    """
    text_lower = text.lower()
    matched = set()

    for sid, data in SYMPTOMS.items():
        for phrase in data["phrases"]:
            if phrase in text_lower:
                matched.add(sid)
                break

    words = re.findall(r"[a-z]+", text_lower)
    vocab_words = list(_SINGLE_WORD_VOCAB.keys())
    for word in words:
        if len(word) < 4:
            continue
        close = difflib.get_close_matches(word, vocab_words, n=1, cutoff=0.82)
        if close:
            matched.add(_SINGLE_WORD_VOCAB[close[0]])

    return matched


def compute_result(symptom_ids: set, duration: str = None, severity: str = None):
    """
    Combines matched symptoms with patient-reported duration/severity into
    a final recommendation. Returns None if symptom_ids is empty.
    """
    if not symptom_ids:
        return None

    dept_scores = {}
    matched_details = []
    base_urgency_level = 1

    for sid in symptom_ids:
        data = SYMPTOMS[sid]
        weight = URGENCY_ORDER[data["urgency"]]
        dept_scores[data["department"]] = dept_scores.get(data["department"], 0) + weight
        base_urgency_level = max(base_urgency_level, weight)
        matched_details.append({
            "label": data["label"], "department": data["department"], "urgency": data["urgency"],
        })

    recommended_department = max(dept_scores, key=dept_scores.get)

    adjusted_level = base_urgency_level
    if severity == "Severe":
        adjusted_level = min(adjusted_level + 1, 3)
    if duration == "More than a week" and adjusted_level < 3:
        adjusted_level = min(adjusted_level + 1, 3)

    overall_urgency = URGENCY_LABEL[adjusted_level]

    return {
        "matched": matched_details,
        "recommended_department": recommended_department,
        "overall_urgency": overall_urgency,
        "is_emergency": overall_urgency == "High",
    }
