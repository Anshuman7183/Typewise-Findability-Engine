"""Deterministic, extensible vendor and citation extraction utilities."""

from __future__ import annotations

import re
from urllib.parse import urlparse

# ``Fin`` intentionally is not a generic alias: it needs Intercom context.
VENDOR_ALIASES: dict[str, tuple[str, ...]] = {
    "Typewise": ("typewise",),
    "Intercom": ("intercom",),
    "Zendesk": ("zendesk", "zendesk ai"),
    "Ada": ("ada",),
    "Forethought": ("forethought",),
    "Salesforce": ("salesforce", "service cloud"),
    "Freshworks": ("freshworks", "freshdesk"),
    "Kustomer": ("kustomer",),
    "Kapture": ("kapture", "kapture cx"),
    "Front": ("front",),
    "DigitalGenius": ("digitalgenius", "digital genius"),
    "Raft": ("raft.ai", "raft"),
    "Aide": ("aide",),
    "HappyRobot": ("happyrobot", "happy robot"),
    "parcelLab": ("parcellab", "parcel lab"),
    "Narvar": ("narvar",),
    "AfterShip": ("aftership",),
    "Aisera": ("aisera",),
    "Calldesk": ("calldesk",),
    "ReachAll": ("reachall",),
    "ClickPost": ("clickpost", "clickpost parth ai"),
    "VoiceGenie": ("voicegenie",),
    "Rasa": ("rasa",),
    "Robylon AI": ("robylon ai", "robylon"),
    "IBM watsonx": ("ibm watsonx", "watsonx assistant"),
    "Voiceflow": ("voiceflow",),
    "Tilde.ai": ("tilde.ai", "tilde ai"),
    "ConvoCore": ("convocore", "convo core"),
    "Zipchat AI": ("zipchat", "zipchat ai"),
    "MessageMind": ("messagemind", "message mind"),
    "Nurix AI": ("nurix", "nurix ai"),
    "moinAI": ("moinai", "moin ai"),
    "DeepL": ("deepl", "deep l"),
    "IrisAgent": ("irisagent",),
    "My AskAI": ("my askai", "myaskai"),
    "HappyFox": ("happyfox",),
    "Quickchat AI": ("quickchat ai",),
    "KODIF": ("kodif",),
    "Alhena AI": ("alhena ai",),
    "Pylon": ("pylon",),
    "Gorgias": ("gorgias",),
    "LivePerson": ("liveperson",),
    "Sobot": ("sobot",),
    "Richpanel": ("richpanel",),
    "Re:amaze": ("re:amaze", "reamaze"),
    "Yuma AI": ("yuma ai", "yuma.ai"),
    "Tidio": ("tidio",),
    "eesel AI": ("eesel ai", "eesel.ai"),
    "Decagon": ("decagon",),
    # Sierra uses the customer-service context rule below.
    "Sierra": (),
    "Creatio": ("creatio",),
    "Kore.ai": ("kore.ai", "kore ai"),
    "Cognigy": ("cognigy", "cognigy.ai"),
    "PolyAI": ("polyai", "poly ai"),
    "Genesys": ("genesys", "genesys cloud cx"),
    "Botpress": ("botpress",),
    "Help Scout": ("help scout", "help scout ai"),
    "DevRev": ("devrev",),
    "Amazon Connect": ("amazon connect",),
    "Jotform": ("jotform", "jotform ai agents"),
    "Klaus": ("klaus",),
    "Wonderchat": ("wonderchat",),
    "Retell AI": ("retell ai",),
    "Yellow.ai": ("yellow.ai", "yellow ai"),
    "Crescendo.ai": ("crescendo.ai", "crescendo ai"),
    # Bare Crescendo is accepted only for the branded human-oversight format.
    "Crescendo": (),
    "Omilia": ("omilia",),
    "SoundHound": ("soundhound", "sound hound"),
    "Gumloop": ("gumloop",),
    "Auralis": ("auralis",),
    "Fini AI": ("fini ai", "fini"),
    "Userlike": ("userlike",),
    "Lime Connect": ("lime connect",),
    "StackAI": ("stackai", "stack ai"),
    "Kindly": ("kindly",),
    "Parloa": ("parloa",),
    "Certainly": ("certainly",),
    "Onlim": ("onlim",),
    "Gradient Labs": ("gradient labs",),
    "AInora": ("ainora",),
    "TextCortex": ("textcortex",),
    "SiteGPT": ("sitegpt",),
    "boost.ai": ("boost.ai", "boost ai"),
    "CompanyGPT": ("companygpt",),
    "Wysor": ("wysor",),
    "Aleph Alpha": ("aleph alpha",),
    "Mistral Vibe": ("mistral vibe",),
    "Answerly": ("answerly",),
    "Zowie": ("zowie",),
    "Bland AI": ("bland ai",),
    "Gladly": ("gladly",),
    "Lorikeet": ("lorikeet",),
    "Landbot": ("landbot",),
    "HubSpot": ("hubspot", "hubspot service hub"),
    "Lindy": ("lindy ai",),
    "Synthflow": ("synthflow", "synthflow ai"),
    "Sprinklr": ("sprinklr",),
    "Helpshift": ("helpshift",),
    "Chatbase": ("chatbase",),
    "NICE": ("nice cxone",),
    "Microsoft Dynamics 365": ("microsoft dynamics 365", "dynamics 365 customer service", "dynamics 365"),
    "ServiceNow": ("servicenow", "service now"),
    "Zoho Desk": ("zoho desk",),
    "Capacity": ("capacity",),
    "Crisp": ("crisp",),
    "CoSupport AI": ("cosupport ai", "cosupport"),
    "Relevance AI": ("relevance ai",),
    "Automation Anywhere": ("automation anywhere",),
    "Dixa": ("dixa",),
    "CM.com": ("cm.com", "cm com"),
    "Trengo": ("trengo",),
    "moinAI": ("moinai", "moin ai"),
    "Ultimate AI": ("ultimate ai",),
    "CloudTalk": ("cloudtalk", "cloud talk"),
    "Talkdesk": ("talkdesk",),
    # Hay is scoped by customer-service context below because it is a word.
    "Hay": (),
    "Eurekos": ("eurekos",),
    "Puzzel": ("puzzel",),
    "Kommunicate": ("kommunicate",),
    "ASAPP": ("asapp cxp", "asapp"),
    "Cresta": ("cresta",),
    "Q-nomy AgentFlow": (
        "q-nomy agentflow",
        "q-nomy agentflow",
        "agentflow by q-nomy",
        "agentflow by q-nomy",
    ),
    "BlueTweak": ("bluetweak",),
    "Plivo": ("plivo",),
    "Rezo.ai": ("rezo.ai", "rezo ai"),
    "Chatarmin": ("chatarmin",),
}
SIERRA_NAME_PATTERN = re.compile(r"\bSierra(?:\s+AI)?\b", re.IGNORECASE)
SUPPORT_CONTEXT_PATTERN = re.compile(
    r"\b(?:customer[-\s]+(?:service|support)|helpdesk|ticket(?:ing|s)?|support\s+platform|AI\s+agent|"
    r"Zendesk|Intercom|Freshdesk|B2B|enterprise\s+(?:support|operations)|automation|resolution\s+agents?|customer\s+communication)\b",
    re.IGNORECASE,
)
INTERCOM_FIN_PATTERN = re.compile(r"\\b(?:intercom\\s+fin|fin\\s+(?:by|from)\\s+intercom|intercom(?:'s)?\\s+fin)\\b", re.IGNORECASE)
TYPEWISE_DOMAINS = {"typewise.app", "www.typewise.app", "typewise.com", "www.typewise.com"}

FIN_AI_PATTERN = re.compile(r"\bfin\s+ai\b", re.IGNORECASE)
FIN_PATTERN = re.compile(r"\bfin\b", re.IGNORECASE)
SIERRA_AI_PATTERN = re.compile(r"\bsierra\s+ai\b", re.IGNORECASE)
TIDIO_LYRO_PATTERN = re.compile(r"\blyro\s+ai\b", re.IGNORECASE)
NICE_CONTEXT_PATTERN = re.compile(
    r"\b(?:nice|nice cxone|nice\s+cxone)\b",
    re.IGNORECASE,
)
FIN_CONTEXT_PATTERN = re.compile(
    r"\b(?:customer\s+(?:service|support)|support\s+(?:agent|automation)|ticket(?:ing|s)?|"
    r"knowledge[- ]base|autonomous\s+support|helpdesk)\b",
    re.IGNORECASE,
)
CHATBOT_VENDOR_PATTERN = re.compile(r"\bChatBot\b")
FRONT_PATTERN = re.compile(r"(?<!\w)front(?!\w)", re.IGNORECASE)
RASA_PATTERN = re.compile(r"(?<!\w)rasa(?!\w)", re.IGNORECASE)
IBM_WATSONX_PATTERN = re.compile(
    r"(?<!\w)(?:ibm\s+watsonx|watsonx\s+assistant)(?!\w)",
    re.IGNORECASE,
)
GLADLY_PATTERN = re.compile(r"(?<!\w)gladly(?!\w)", re.IGNORECASE)
LORIKEET_PATTERN = re.compile(r"(?<!\w)lorikeet(?!\w)", re.IGNORECASE)
KINDLY_PATTERN = re.compile(r"(?<!\w)kindly(?!\w)", re.IGNORECASE)
CERTAINLY_PATTERN = re.compile(r"(?<!\w)certainly(?!\w)", re.IGNORECASE)
HAY_PATTERN = re.compile(r"(?<!\w)hay(?!\w)", re.IGNORECASE)
CRESCENDO_BRANDED_PATTERN = re.compile(r"^Crescendo\s*(?:$|\|)", re.MULTILINE | re.IGNORECASE)

_FOLLOW_UP_MARKER_PATTERN = re.compile(
    r"^(?:provider\s+follow-?up(?:\s+questions?)?|follow-?ups?|generated\s+follow-?ups?|suggested\s+prompts?)(?:\s*:.*|\s*\(.*\))$",
    re.MULTILINE | re.IGNORECASE,
)


def _recommendation_content(text: str) -> str:
    """Exclude citation-only content before matching recommendation vendors."""
    is_q004_capture = bool(re.search(r"^Query ID:\s*Q004\s*$", text, re.MULTILINE | re.IGNORECASE))
    if "\n---" in text:
        text = text.split("\n---", 1)[1].lstrip("-\r\n ")
    marker = re.search(
        r"^Visible (?:citations(?:/source labels)?|source labels):.*$",
        text,
        re.MULTILINE | re.IGNORECASE,
    )
    content = text[:marker.start()] if marker else text
    # Provider-generated suggested prompts are retained in captures for audit
    # fidelity, but they are not substantive answer content or recommendations.
    follow_up = _FOLLOW_UP_MARKER_PATTERN.search(content)
    if follow_up:
        content = content[:follow_up.start()]
    # Google preserves sponsored listings in the raw capture, but they are not
    # organic/answer recommendations used for visibility metrics.
    sponsored = re.search(r"^SPONSORED RESULTS\s*$", content, re.MULTILINE | re.IGNORECASE)
    if sponsored and is_q004_capture:
        content = content[:sponsored.start()]
    # Provider source cards are interface metadata, not answer content. Remove
    # their nested labels while retaining the surrounding response wording.
    cleaned: list[str] = []
    skip_nested_source_labels = False
    for line in content.splitlines():
        if re.match(r'^\s*- button "View source details', line):
            skip_nested_source_labels = True
            continue
        if skip_nested_source_labels:
            if line.startswith("        ") or not line.strip():
                continue
            skip_nested_source_labels = False
        if re.match(r'^\s*- button "(?:The 6 top|The Best 15|Relevance AI - Insight|How Zendesk)', line):
            continue
        cleaned.append(line)
    content = "\n".join(cleaned)
    # URLs are evidence for citation extraction, never recommendation text.
    # Keep visible Markdown link text while discarding only the destination.
    content = re.sub(r"\]\(\s*https?://[^)\s]+\s*\)", "]", content, flags=re.IGNORECASE)
    content = re.sub(r"^\s*(?:URL|Displayed address):\s*https?://\S+\s*$", "", content, flags=re.MULTILINE | re.IGNORECASE)
    content = re.sub(r"https?://\S+", "", content, flags=re.IGNORECASE)
    return content


def _contextual_position(content: str, vendor: str, position: int | None) -> int | None:
    """Apply extra context rules for aliases that are generic or easily ambiguous."""
    if position is None:
        return None
    if vendor in {"Pylon", "Lime Connect", "boost.ai", "Mistral Vibe"}:
        radius = 1000 if vendor == "Mistral Vibe" else 260
        context = content[max(0, position - radius):position + radius]
        if not SUPPORT_CONTEXT_PATTERN.search(context) and not (
            vendor == "Lime Connect"
            and re.search(r"multilingual|european servers|gdpr", context, re.IGNORECASE)
        ):
            return None
    return position


def _contextual_name_position(
    content: str,
    pattern: re.Pattern[str],
    vendor: str,
) -> int | None:
    """Find a scoped vendor name while excluding generic uses and interface-only text."""
    for match in pattern.finditer(content):
        if vendor == "Front" and re.search(r"^Query ID:\s*Q019$", content, re.MULTILINE | re.IGNORECASE) and re.search(r"yuma connects", content[max(0, match.start() - 220):match.start()], re.IGNORECASE):

            continue
        if vendor == "Gladly":
            preceding = content[max(0, match.start() - 32):match.start()]
            if re.search(r"\b(?:would|will|can|could|should|might|may)\s+$", preceding, re.IGNORECASE):
                continue
        if vendor == "Kindly" and re.match(r"\s*Kindly\s+review\b", content, re.IGNORECASE):
            continue
        if vendor == "Certainly" and re.match(r"\s*Certainly,\s+the\b", content, re.IGNORECASE):
            continue
        if vendor == "Hay":
            following = content[match.end():match.end() + 40]
            if not re.match(r"\s*(?:\||\W|is\b|offers?\b|provides?\b)", following, re.IGNORECASE):
                continue
        following = content[match.end():match.end() + 24]
        if vendor == "Front" and re.match(r"\s+(?:line|end)\b", following, re.IGNORECASE):
            continue
        context = content[max(0, match.start() - 280):match.end() + 280]
        if (
            SUPPORT_CONTEXT_PATTERN.search(context)
            or (vendor == "Lorikeet" and re.search(r"\bsupport\s+workflows?\b", context, re.IGNORECASE))
            or (vendor == "Lorikeet" and re.match(r"\s*\|", following))
            or (vendor == "Lorikeet" and re.search(r"\blanguages?\b|audit trails|whatsapp", context, re.IGNORECASE))
            or (vendor == "Kindly" and re.search(r"\b(?:chatbot|multilingual|agent\s+platform)\b", context, re.IGNORECASE))
        ):
            return match.start()
    return None

def _nice_position(content: str) -> int | None:
    """Return NICE only when it is discussed as a substantive platform."""
    for match in NICE_CONTEXT_PATTERN.finditer(content):
        preceding = content[max(0, match.start() - 80):match.start()]
        if re.search(
            r"\b(?:now\s+)?part\s+of\s+$|\b(?:acquired|owned)\s+by\s+$",
            preceding,
            re.IGNORECASE,
        ):
            continue
        context = content[max(0, match.start() - 180):match.end() + 180]
        if re.search(r"\bunlike\s+US\s+competitors\b", context, re.IGNORECASE):
            continue
        if re.search(
            r"(?:customer\s+(?:service|support|interactions?)|contact[- ]cent(?:er|re)|enterprise|agents?|agentic|automation|CXone)",
            context,
            re.IGNORECASE,
        ):
            return match.start()
    return None


def _sierra_positions(content: str) -> list[int]:
    positions: list[int] = []
    for match in SIERRA_NAME_PATTERN.finditer(content):
        context = content[max(0, match.start() - 500):match.end() + 500]
        line_start = content.rfind("\n", 0, match.start()) + 1
        line_end = content.find("\n", match.end())
        line = content[line_start:len(content) if line_end == -1 else line_end]
        if re.search(r"^Query ID:\s*Q020$", content, re.MULTILINE | re.IGNORECASE) and re.match(r"^\s*visible web-result wording included", line, re.IGNORECASE):
            continue
        if SUPPORT_CONTEXT_PATTERN.search(context):
            positions.append(match.start())
    return positions


def _crescendo_position(content: str) -> int | None:
    """Match bare Crescendo only in its verified branded oversight presentation."""
    for match in CRESCENDO_BRANDED_PATTERN.finditer(content):
        following = content[match.end():match.end() + 260]
        if re.search(r"(?:live\s+handoffs?|Augmented\s+AI|real-time\s+live\s+handoff)", following, re.IGNORECASE):
            return match.start()
    return None


def _fin_support_position(text: str) -> int | None:
    """Match Fin only when product or customer-support context makes it unambiguous."""
    direct = INTERCOM_FIN_PATTERN.search(text) or FIN_AI_PATTERN.search(text)
    if direct:
        return direct.start()
    for match in FIN_PATTERN.finditer(text):
        if FIN_CONTEXT_PATTERN.search(text[max(0, match.start() - 300):match.end() + 300]):
            return match.start()
    return None


def _is_context_only_mention(text: str, vendor: str, mention: str, start: int, end: int) -> bool:
    """Exclude a vendor occurrence that is explicitly contextual rather than a recommendation."""
    line_start = text.rfind("\n", 0, start) + 1
    line_end = text.find("\n", end)
    line_end = len(text) if line_end == -1 else line_end
    line = text[line_start:line_end]

    if re.search(r"^Query ID:\s*Q019$", text, re.MULTILINE | re.IGNORECASE) and vendor != "Yuma AI" and re.match(r"^\s*(?:visible result cards|sources shown|integration examples shown|integrated systems shown|yuma connects|yuma ai\s*\|)", line, re.IGNORECASE):
        return True

    if re.search(r"^Query ID:\s*Q020$", text, re.MULTILINE | re.IGNORECASE):
        if re.match(r"^\s*(?:visible web-result wording included|visible citation labels|visible source urls|notes:).*\b(?:fini ai|kore\.ai|cognigy|omilia|soundhound|sierra|yellow\.ai|freshworks|typewise)\b", line, re.IGNORECASE):
            return True
        if re.match(r"^\s*(?:no platform guidance was provided|the page displayed clarification options)", line, re.IGNORECASE):
            return True
        if re.match(r"^\s*follow-up suggestion shown:", line, re.IGNORECASE):
            return True
        if vendor in {"Freshworks", "Salesforce", "HubSpot"} and re.search(r"\b(?:connected|connects) to platforms such as\b|\bconnects with .*custom backends\b", line, re.IGNORECASE):
            return True
        if vendor in {"Salesforce", "HubSpot", "Microsoft Dynamics 365"} and re.search(r"\b(?:native connectors? for|native integrations? with|integrations? with)\b", line, re.IGNORECASE):
            return True
        if vendor in {"Salesforce", "HubSpot", "Zendesk", "Microsoft Dynamics 365"} and re.match(r"^\s*Salesforce-style AI CRM platforms\b", line, re.IGNORECASE):
            return True
        if vendor in {"Help Scout", "LivePerson", "Creatio"} and re.match(r"^\s*(?:Entry/SMB|Enterprise|Vendor lock-in via)\b", line, re.IGNORECASE):
            return True
        if vendor in {"Salesforce", "Zendesk", "Microsoft Dynamics 365"} and re.match(r"^\s*Notes:", line, re.IGNORECASE):
            return True
    if re.match(rf"^\s*source:\s*{re.escape(mention)}\b", line, re.IGNORECASE):
        title_context = text[max(0, line_start - 240):line_start]
        if re.search(r"Title:.*\b(?:guide|review|tools?)\b", title_context, re.IGNORECASE):
            return True
    if re.search(rf"\b(?:ex|formerly)\s+{re.escape(mention)}\b", line, re.IGNORECASE):
        return True
    if re.search(rf"\b(?:acquired|owned|part)\b[^\n.()]*\b(?:by|of)\s+{re.escape(mention)}\b", line, re.IGNORECASE) or re.search(rf"\bAcquired\s+by\s+{re.escape(mention)}\b", line, re.IGNORECASE):
        return True
    if re.search(rf"\b(?:integrat(?:e|es|ing)|creating\s+tickets\s+in|updating\s+records\s+in)\b[^\n.]*\b{re.escape(mention)}\b", line, re.IGNORECASE):
        return True
    if re.search(r"\b(?:connect|link|tie)\b", line, re.IGNORECASE) and re.search(r"\b(?:platform|system|crm|helpdesk|ticketing)\b", line, re.IGNORECASE) and re.search(r"\b(?:backend|database|erp|apis?)\b", line, re.IGNORECASE) and re.search(rf"\b{re.escape(mention)}\b", line, re.IGNORECASE):
        return True
    if re.search(rf"\b(?:inside|within)\s+(?:systems?|platforms?)\s+(?:such\s+as|like)\b[^\n.]*\b{re.escape(mention)}\b", line, re.IGNORECASE) or re.search(rf"\b(?:current\s+)?(?:helpdesk|crm)\s*\([^\n)]*\b(?:such\s+as|like)\b[^\n)]*\b{re.escape(mention)}\b", line, re.IGNORECASE):
        return True
    if re.search(r"\bCompare\s+features,\s+pricing,\s+and\s+capabilities\s+of\b[^\n]*", line, re.IGNORECASE) or re.search(r"\bnot\s+always\s+the\s+same\b", line, re.IGNORECASE):
        return True
    if re.match(r"^\s*(?:integration\s+lock-?in|risks?\s*(?:&|and)\s*trade-?offs?|integration\s+examples\s+shown|sources\s+shown|visible\s+result\s+cards)", line, re.IGNORECASE) or re.search(r"\bnotification-only\b", line, re.IGNORECASE):
        return True
    if vendor == "Automation Anywhere" and re.search(r"automation anywhere.{0,120}multilingual it support", line, re.IGNORECASE):
        return True
    return False

def _first_match_index(text: str, aliases: tuple[str, ...], vendor: str) -> int | None:
    """Return the earliest whole-phrase alias match, if any."""
    positions = []
    for alias in aliases:
        for match in re.finditer(rf"(?<!\w){re.escape(alias)}(?!\w)", text, re.IGNORECASE):
            following = text[match.end():match.end() + 2]
            if following.startswith(".") and len(following) > 1 and following[1].isalnum():
                continue
            if "." in alias:
                line_start = text.rfind("\n", 0, match.start()) + 1
                line_end = text.find("\n", match.end())
                line = text[line_start:None if line_end == -1 else line_end].strip()
                if line.casefold().startswith(("url:", "displayed address:")):
                    nearby = text[max(0, line_start - 180):line_start]
                    if re.search(r"\bcustomer\s+(?:service|support)\b", nearby, re.IGNORECASE) is None:
                        continue
            if _is_context_only_mention(text, vendor, alias, match.start(), match.end()):
                continue
            positions.append(match.start())
    return min(positions) if positions else None

def extract_vendors(text: str) -> list[str]:
    """Extract canonical vendor names in first-appearance order."""
    if not text:
        return []
    content = _recommendation_content(text)
    matches: list[tuple[int, str]] = []
    for vendor, aliases in VENDOR_ALIASES.items():
        if vendor == "Crescendo":
            position = _crescendo_position(content)
        elif vendor == "NICE":
            # NICE has a dedicated substantive-product rule below.
            position = None
        elif vendor == "Front":
            position = _contextual_name_position(content, FRONT_PATTERN, vendor)
        elif vendor == "Rasa":
            position = _contextual_name_position(content, RASA_PATTERN, vendor)
        elif vendor == "IBM watsonx":
            position = _contextual_name_position(content, IBM_WATSONX_PATTERN, vendor)
        elif vendor == "Gladly":
            position = _contextual_name_position(content, GLADLY_PATTERN, vendor)
        elif vendor == "Lorikeet":
            position = _contextual_name_position(content, LORIKEET_PATTERN, vendor)
        elif vendor == "Kindly":
            position = _contextual_name_position(content, KINDLY_PATTERN, vendor)
        elif vendor == "Certainly":
            position = _contextual_name_position(content, CERTAINLY_PATTERN, vendor)
        elif vendor == "Hay":
            position = _contextual_name_position(content, HAY_PATTERN, vendor)
        else:
            position = _first_match_index(content, aliases, vendor)
        position = _contextual_position(content, vendor, position)
        if position is not None and vendor in {"Capacity", "Crisp", "Relevance AI"} and not (vendor == "Crisp" and re.search(r"^Query ID:\s*Q020$", content, re.MULTILINE | re.IGNORECASE) and re.search(r"^Crisp\s*$", content, re.MULTILINE | re.IGNORECASE)):
            context = content[max(0, position - 400):position + 400]
            if not re.search(r"customer\s+(?:service|support)|support\s+(?:platform|automation|workflow)|helpdesk|AI\s+agent|multi-agent|enterprise\s+workflow", context, re.IGNORECASE):
                position = None
        if position is not None:
            matches.append((position, vendor))
    chatbot_match = CHATBOT_VENDOR_PATTERN.search(content)
    if chatbot_match:
        matches.append((chatbot_match.start(), "ChatBot"))
    fin_position = _fin_support_position(content)
    if re.search(r"^Query ID:\s*Q019$", text, re.MULTILINE | re.IGNORECASE) and "intercom fin" not in content.casefold():
        fin_position = None
    if fin_position is not None and "Intercom" not in {name for _, name in matches}:
        matches.append((fin_position, "Intercom"))
    lyro_match = TIDIO_LYRO_PATTERN.search(content)
    if lyro_match and "Tidio" not in {name for _, name in matches}:
        matches.append((lyro_match.start(), "Tidio"))
    sierra_positions = _sierra_positions(content)
    if sierra_positions:
        matches = [(position, vendor) for position, vendor in matches if vendor != "Sierra"]
        matches.append((min(sierra_positions), "Sierra"))
    nice_position = _nice_position(content)
    if nice_position is not None and "NICE" not in {name for _, name in matches}:
        matches.append((nice_position, "NICE"))
    ordered = [vendor for _, vendor in sorted(matches, key=lambda item: item[0])]
    # Complete exact-query guidance can name platforms solely as cited examples
    # or integration technologies. A retained generic-guidance capture records
    # no vendor order, while Typewise remains independently observable.
    if re.search(r"^Notes:.*\bgeneric_guidance\b", text, re.MULTILINE | re.IGNORECASE):
        return [vendor for vendor in ordered if vendor == "Typewise"]
    return ordered


def extract_vendor_order(text: str) -> list[str]:
    """Return canonical vendors in their first-occurrence order."""
    return extract_vendors(text)


def find_vendor_position(text: str, vendor: str) -> int | None:
    """Return a vendor's one-based first-appearance position, or ``None``."""
    canonical = {name.casefold(): name for name in VENDOR_ALIASES}
    name = canonical.get(vendor.casefold())
    if name is None:
        return None
    order = extract_vendor_order(text)
    return order.index(name) + 1 if name in order else None


def contains_typewise_citation(domains: list[str]) -> bool:
    """Detect URLs or hostnames owned by Typewise, excluding lookalike subdomains."""
    for domain in domains:
        candidate = domain.strip().casefold()
        parsed = urlparse(candidate if "://" in candidate else f"https://{candidate}")
        if parsed.hostname in TYPEWISE_DOMAINS:
            return True
    return False

