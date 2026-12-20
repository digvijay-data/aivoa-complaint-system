"""Rule-based extraction and risk assessment.

Used on its own when no GROQ_API_KEY is set (offline mode), and always as a safety net
after the LLM: if the text mentions an adverse reaction or contamination, the complaint is
never classified below High severity, whatever the LLM said.
"""

import re

MONTHS = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*"
DATE = (
    r"(?:\d{4}-\d{2}-\d{2}"
    r"|\d{1,2}[/\-.]\d{1,2}[/\-.]\d{2,4}"
    rf"|\d{{1,2}}(?:st|nd|rd|th)?\s+{MONTHS},?\s+\d{{4}}"
    rf"|{MONTHS}\s+\d{{1,2}}(?:st|nd|rd|th)?,?\s+\d{{4}}"
    rf"|{MONTHS}[\s\-/]+\d{{4}}"
    r"|\d{1,2}[/\-]\d{4})"
)
# a date never sits inside a code like "DL650-0912" or "VD3-6000-21"
DATE = rf"(?<![\w\-/]){DATE}(?![\w\-/])"
STRENGTH = r"\d+(?:\.\d+)?\s?(?i:mg|mcg|µg|g|ml|iu|%)(?:\s?/\s?\d*\s?(?i:ml|g))?(?![\w])"
FORMS = r"(?:tablets?|tabs?|capsules?|caps?|syrup|suspension|injection|vials?|ampoules?|cream|ointment|drops|inhaler|sachets?)"
UNITS = r"(?:strips?|box(?:es)?|bottles?|tablets?|capsules?|vials?|packs?|units?|sachets?|blisters?|cartons?|tubes?|ampoules?)"
NOT_PRODUCTS = {"the", "my", "a", "an", "of", "and", "took", "taking", "bought", "purchased", "ordered", "these",
                "this", "his", "her", "our", "your", "batch", "lot", "dose", "each", "per", "about", "after"}

RULES = {
    # category: [(pattern, red-flag label)]
    "Adverse Event": [
        (r"\brash(es)?\b|\bhives\b|\bitch(ing|y)\b", "skin reaction"),
        (r"\bswell(ing|ed)\b", "swelling"),
        (r"\ballerg(y|ic)\b|\banaphyla", "allergic reaction"),
        # "hospital" alone is not enough: "our hospital pharmacy" is a reporter, not a patient visit
        (r"\bhospitali[sz]|\b(admitted|taken|took|went|rushed|visit\w*)\b[^.]{0,30}\bhospital\b|\bemergency\b|\bicu\b",
         "hospital visit"),
        (r"(difficulty|trouble|short(ness)?( of)?) breath|\bbreathless|\bwheez", "breathing difficulty"),
        (r"\bvomit|\bnausea|\bdiarrh", "GI reaction"),
        (r"\bseizure|\bfaint(ed|ing)?\b|\bunconscious|\bcollapse", "neurological event"),
        (r"\bdied\b|\bdeath\b|\bfatal", "death"),
        (r"\bside[- ]effects?\b|\badverse (reaction|event)|\breaction\b", "reported side effect"),
        (r"\bdizz(y|iness)|\bchest pain|\bpalpitation|\bbleeding", "systemic symptom"),
    ],
    "Critical Quality": [
        (r"foreign (particle|body|matter|object)s?|\bparticles?\b", "foreign particles"),
        (r"\bcontaminat|\bmou?ld\b|\bfung(us|al)\b|\binsects?\b|\bhair\b|\bglass\b|\bmetal\b", "contamination"),
        (r"wrong (drug|tablet|medicine|strength|product|label)|mix[- ]?up|mislabel|different (tablet|medicine|drug)"
         r"|(strips|tablets|capsules) inside (are|is|were)",
         "product mix-up"),
        (r"\bcounterfeit|\bfake\b|\bspurious", "suspected counterfeit"),
    ],
    "Product Quality": [
        (r"discolou?r|change[ds]? colou?r|\bspots?\b", "discolouration"),
        (r"\bcrumbl|\bbroken tablets?|\bchipped|\bcracked|\bpowder(y|ed)\b", "physical defect"),
        (r"\bsmell|\bodou?r\b|\bbad taste|\btaste[sd]? (bad|bitter|strange)", "odour/taste"),
        (r"not (working|effective)|\bineffective|no effect|didn'?t work", "lack of effect"),
        (r"\bcloudy|\bprecipitat|\bsediment|\bsticky|\bmelted|\bclump", "physical change"),
        (r"\bexpired\b|past (its |the )?expiry", "expired product supplied"),
        (r"\bunder[- ]?fill|\bless quantity|\bfewer (tablets|capsules)|missing (tablets|capsules)"
         r"|(tablets|capsules) (were |are )?missing", "short fill"),
    ],
    "Packaging": [
        (r"\bseal\b.*\b(broken|open|missing)|\b(broken|open|missing)\b.*\bseal\b|tamper", "broken seal / tampering"),
        (r"\bblister\b|\bfoil\b", "blister issue"),
        (r"\bpackag|\bcarton\b|\bbox (was )?(damaged|crushed|torn)|\btorn\b|\bdented\b", "damaged packaging"),
        (r"\bleak(ing|ed|age)?\b|\bcap\b", "leakage / closure"),
        (r"\blabel\b.*\b(missing|smudged|unreadable|wrong)|\b(missing|smudged|unreadable)\b.*\blabel",
         "labelling defect"),
    ],
    "Delivery": [
        (r"\bdeliver(y|ed)\b.*\b(late|delay)|\bdelay(ed)?\b|\blate\b", "late delivery"),
        (r"\bcourier\b|\bshipment\b|\bdispatch", "courier / shipment"),
        (r"\bnot (received|delivered)|\bmissing (item|order|parcel)|\bwrong address", "order not received"),
    ],
}


def _search(pattern: str, text: str, flags=re.I) -> str:
    m = re.search(pattern, text, flags)
    return m.group(1).strip(" .,;:") if m else ""


def extract_fields(text: str) -> dict:
    """Pull structured fields out of free text with regular expressions."""
    t = " ".join(text.split())
    fields = {
        "customer_name": _search(
            r"(?i:my name is|i am|reported by|customer(?:\s+name)?\s*[:\-]|patient(?:\s+name)?\s*[:\-]|name\s*[:\-]"
            r"|from\s*[:\-]|regards,?|thanks,|thank you,)\s*((?:(?:Mr|Mrs|Ms|Dr)\.?\s+)?[A-Z][a-z]+(?:[ \t]+[A-Z][a-z]+){0,2})",
            text, 0)
        or _search(r"\b((?:Mr|Mrs|Ms|Dr)\.?\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)", t, 0),
        "batch_number": "",
        "product_name": "",
        "product_strength": "",
        "manufacturing_date": _search(rf"(?:mfg|mfd|manufactur\w*)\.?(?:\s+date)?\s*(?:on|:|-)?\s*({DATE})", t),
        "expiry_date": _search(rf"(?:exp|expiry|expires|expiration)\.?(?:\s+date)?\s*(?:on|:|-)?\s*({DATE})", t),
        "quantity_affected": "",
        "complaint_date": "",
        "complaint_description": text.strip()[:2000],
    }
    batch = re.search(r"\b(?:batch|lot|b\.?\s?no)\.?\s*(?:no\.?|number|#)?\s*[:\-]?\s*([A-Z0-9][A-Z0-9\-/]{2,})", t, re.I)
    if batch and re.search(r"\d", batch.group(1)):
        fields["batch_number"] = batch.group(1).upper()

    for m in re.finditer(rf"\b([A-Z][A-Za-z\-]+(?:\s+[A-Z][A-Za-z0-9\-]*)?)\s+({STRENGTH})", t):
        words = m.group(1).split()
        while words and words[0].lower() in NOT_PRODUCTS:
            words = words[1:]
        if words:
            fields["product_name"] = " ".join(words)
            fields["product_strength"] = m.group(2).replace(" ", " ").strip()
            break
    if not fields["product_name"]:
        m = re.search(rf"\b([A-Z][a-z]{{3,}})\s+{FORMS}\b", t)
        if m and m.group(1).lower() not in NOT_PRODUCTS:
            fields["product_name"] = m.group(1)

    qty = re.search(rf"\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+(?!(?:mg|mcg|ml|g|iu)\b)(?:\w+\s+)?({UNITS})\b", t, re.I)
    if qty:
        fields["quantity_affected"] = f"{qty.group(1)} {qty.group(2)}"

    # complaint date: an explicit label first, otherwise the first date that is not mfg/exp
    labelled = _search(rf"(?:complaint date|date of complaint|dated?)\s*[:\-]?\s*({DATE})", t)
    if labelled:
        fields["complaint_date"] = labelled
    else:
        taken = {fields["manufacturing_date"], fields["expiry_date"]}
        for m in re.finditer(DATE, t, re.I):
            if m.group(0).strip(" .,") not in taken:
                fields["complaint_date"] = m.group(0).strip(" .,")
                break
    return fields


def find_red_flags(text: str) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for group, rules in RULES.items():
        for pattern, label in rules:
            if re.search(pattern, text, re.I) and label not in found.get(group, []):
                found.setdefault(group, []).append(label)
    return found


def assess(text: str, quantity: str = "") -> dict:
    """Category, severity, priority and a plain-English rationale."""
    flags = find_red_flags(text)
    adverse = "Adverse Event" in flags
    if adverse:
        category, severity = "Adverse Event", "High"
    elif "Critical Quality" in flags:
        category, severity = "Product Quality", "High"
    elif "Product Quality" in flags:
        category, severity = "Product Quality", "Medium"
    elif "Packaging" in flags:
        category = "Packaging"
        severity = "Medium" if "broken seal / tampering" in flags["Packaging"] else "Low"
    elif "Delivery" in flags:
        category, severity = "Delivery", "Low"
    else:
        category, severity = "Other", "Low"

    n = re.match(r"(\d+)", quantity or "")
    large = bool(n and int(n.group(1)) >= 10)
    priority = "High" if severity == "High" else "Medium" if (severity == "Medium" or large) else "Low"

    red_flags = [label for labels in flags.values() for label in labels]
    reasons = {
        "Adverse Event": "the patient reports a possible adverse drug reaction; this must be assessed for "
                         "pharmacovigilance reporting",
        "Critical Quality": "possible contamination, mix-up or counterfeit, which is a patient-safety risk",
        "Product Quality": "a product quality defect is reported",
        "Packaging": "a packaging or labelling problem is reported",
        "Delivery": "the issue concerns delivery, not the product itself",
    }
    main = "Adverse Event" if adverse else "Critical Quality" if "Critical Quality" in flags else category
    rationale = (f"{severity} severity: {reasons.get(main, 'no specific risk signal was found')}."
                 + (f" Signals: {', '.join(red_flags)}." if red_flags else ""))
    if large and severity != "High":
        rationale += f" Priority raised because {quantity} are affected."
    return {
        "category": category,
        "severity": severity,
        "priority": priority,
        "adverse_event": adverse,
        "red_flags": red_flags,
        "rationale": rationale,
    }


MONTH_NUM = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}


def normalize_date(value: str) -> str:
    """ISO form of a date as written in Indian complaints (day first): '12/2026' -> '2026-12',
    '03/04/2026' -> '2026-04-03', '2 June 2026' -> '2026-06-02'. '' if it can't be read."""
    v = (value or "").strip().lower().replace(",", " ")
    if m := re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", v):
        y, mo, d = map(int, m.groups())
    elif m := re.fullmatch(r"(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{2,4})", v):
        d, mo, y = map(int, m.groups())
    elif m := re.fullmatch(r"(\d{1,2})[/\-](\d{4})", v):
        mo, y, d = int(m.group(1)), int(m.group(2)), None
    elif m := re.fullmatch(r"(\d{1,2})(?:st|nd|rd|th)?\s+([a-z]+)\s+(\d{4})", v):
        d, mo, y = int(m.group(1)), MONTH_NUM.get(m.group(2)[:3]), int(m.group(3))
    elif m := re.fullmatch(r"([a-z]+)\s+(\d{1,2})(?:st|nd|rd|th)?\s+(\d{4})", v):
        mo, d, y = MONTH_NUM.get(m.group(1)[:3]), int(m.group(2)), int(m.group(3))
    elif m := re.fullmatch(r"([a-z]+)[\s\-/]+(\d{4})", v):
        mo, y, d = MONTH_NUM.get(m.group(1)[:3]), int(m.group(2)), None
    else:
        return ""
    if y < 100:
        y += 2000
    if not mo or not 1 <= mo <= 12 or (d is not None and not 1 <= d <= 31):
        return ""
    return f"{y:04d}-{mo:02d}" + (f"-{d:02d}" if d else "")
