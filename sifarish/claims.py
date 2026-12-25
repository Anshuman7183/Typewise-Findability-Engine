"""Read the recommended products and their prices out of one answer's text.

One claim is one product with the price the AI gave. The reader works line by line:
1. tables with a price column;
2. other lines that have a price, with the product named on the same line, or
   above it when the line is only a "Price:" line.
When it is not sure, it gives a `needs_hand` reason instead of guessing.
"""

import re

# Special spaces and hyphens become ordinary ones; Devanagari digits become 0-9.
PLAIN = str.maketrans({
    **{c: " " for c in "\u00a0\u2007\u2009\u202f"},
    **{c: "-" for c in "\u2010\u2011\u2012\u2013\u2014\u2212"},
    **{chr(0x0966 + n): str(n) for n in range(10)},
    "\u200b": "",
})
MARK = re.compile(r"【(\d+)†L(\d+)(?:-L(\d+))?】")

NUMBER = r"(?:\d{1,3}(?: \d{3}(?!\d))+|\d+(?:,\d+)*)(?:\.\d+)?(?: ?[kK](?![a-zA-Z]))?"
CURRENCY = r"(?:₹|\bRs\.?|\bINR\b)"
ABOUT = r"(?:[~≈]|approx\.?|around|lagbhag|लगभग)?"
ONE = rf"(?:{CURRENCY}[ *]*{ABOUT}[ *]*{NUMBER}|(?<![\w.,]){NUMBER}[ *]*(?:₹|rupees|रुपये|रुपए))"
# A price, or a range of two prices: "₹23,999 - ₹25,999", "₹27,999 se ₹29,999".
PRICE = re.compile(
    rf"(?P<first>{ONE})(?:\s*(?:-|to|se|से)\s*(?P<second>{ONE}|{NUMBER}))?", re.I)

# Words around a price that show it is the budget or a discount, not a product's price.
BEFORE_NOT_A_PRICE = re.compile(
    r"(under|below|within|budget(?: of)?|less than|up ?to|sub|≤|<|by|save|extra|over|above)"
    r"[\s\-*]*(?:the )?$", re.I)
AFTER_NOT_A_PRICE = re.compile(
    r"^[\s*+)]*(?:\+?\s*)?(ke andar|ke under|ke bheetar|ke niche|se kam|se neeche|tak\b|"
    r"के अंदर|के भीतर|के नीचे|से नीचे|से कम|तक|की सीमा|या (?:less|उससे कम)|or (?:less|lower|below)|"
    r"off\b|cash ?back|discount|variance|segment|ceiling|bracket|range|price (?:tier|band|bracket)|"
    r"mark\b|limit|budget)", re.I)

BRANDS = (
    "google pixel|pixel|samsung|galaxy|redmi|xiaomi|poco|realme|oneplus|one plus|vivo|oppo|iqoo|"
    "nothing|cmf|motorola|moto|infinix|tecno|lava|nokia|honor|apple|iphone|"
    "lenovo|hp|dell|asus|acer|msi|"
    "boat|boult|noise|fire-boltt|jbl|sony|amazfit|"
    "preethi|bajaj|philips|prestige|butterfly|sujata|havells|crompton|wonderchef|panasonic|"
    "lg|whirlpool|godrej|haier|voltas|daikin|blue star|bosch|ifb|kent|aquaguard|pureit|"
    "morphy richards|inalsa|pigeon|usha|orient|atomberg"
)
BRAND = re.compile(rf"(?<![\w-])(?:{BRANDS})(?![\w-])", re.I)
# Words that can follow the brand as part of a model name.
MODEL_WORDS = {"pro", "plus", "max", "ultra", "lite", "note", "nord", "neo", "edge", "phone",
               "galaxy", "pixel", "narzo", "gt", "ce", "fusion", "airdopes", "ideapad",
               "vivobook", "aspire", "watch", "buds", "book", "zero", "power", "fit", "mixer"}

LABEL = re.compile(r"^(approx\.?|price|current price|estimated price|kimat|keemat|daam|"
                   r"कीमत|क़ीमत|प्राइस|दाम|अनुमानित)", re.I)
NOT_A_NAME = re.compile(
    r"^(approx|price|pros?\b|cons\b|best\b|top\b|note\b|tip\b|why\b|kyun|processor|display|"
    r"camera|battery|quick|overall|कीमत|क़ीमत|प्राइस)|[?]$|:$", re.I)
PRICE_HEADER = re.compile(r"price|₹|\bINR\b|\bRs\b|कीमत|क़ीमत|प्राइस|दाम|kimat|keemat", re.I)
MODEL_HEADER = re.compile(r"model|phone|product|device|laptop|name|मॉडल|फ़ोन|फोन|प्रोडक्ट|नाम", re.I)
RANK_HEADER = re.compile(r"^(#|rank|no\.?|sr\.?|क्रम|क्रमांक)$", re.I)
STORAGE = re.compile(r"(?<![\d.])(\d+)\s*(GB|TB)\b", re.I)
LIST_START = re.compile(r"^\s*(?:#{1,6}\s*)?(?:\*\*)?\s*(?:\d{1,2}[.)]|[-*•])\s+")


def plain(text):
    return text.translate(PLAIN)


def number(text):
    """'28,499', '20 000', '₹30 k' -> whole rupees."""
    found = re.search(NUMBER, text)
    digits = found.group(0).replace(",", "").replace(" ", "")
    if digits[-1] in "kK":
        return round(float(digits[:-1]) * 1000)
    return round(float(digits))


def prices_in(line):
    """Product prices in a line as (start, end, low, high). Budgets and discounts are left out."""
    line = MARK.sub(lambda m: " " * len(m.group(0)), line)
    found = []
    for match in PRICE.finditer(line):
        if (BEFORE_NOT_A_PRICE.search(line[:match.start()])
                or AFTER_NOT_A_PRICE.search(line[match.end():])):
            continue
        low = number(match.group("first"))
        high = number(match.group("second")) if match.group("second") else low
        if low >= 100:
            found.append((match.start(), match.end(), low, max(low, high)))
    return found


def storage_of(text):
    """The storage size, if one is written. Sizes under 32 GB are memory, not storage."""
    sizes = [(int(n), unit.upper()) for n, unit in STORAGE.findall(text)]
    sizes = [(n, unit) for n, unit in sizes if unit == "TB" or n >= 32]
    return f"{sizes[-1][0]}{sizes[-1][1]}" if sizes else None


def tidy_name(text):
    """The model name as the AI wrote it, without markup, notes in brackets or storage."""
    text = MARK.sub("", text).split("<br")[0]
    text = re.sub(r"[*_`]+", "", text)
    text = re.sub(r"^\s*(?:#+\s*)?(?:\d{1,2}[.)]\s*)?", "", text)
    text = re.sub(r"\([^()]*(?:\bGB\b|\dGB|\bTB\b|RAM|20\d\d|\bby\b|refresh|launch)[^()]*\)",
                  "", text, flags=re.I)
    text = re.split(r"\s+-\s+|\s*:\s", text)[0]
    text = re.sub(r"\s*\b\d+\s*(?:GB|TB)\b(?:\s*[+/]\s*\d+\s*(?:GB|TB)\b)*", "", text, flags=re.I)
    text = re.sub(r"\s+\+", "+", text)
    return re.sub(r"\s+", " ", text).strip(" -–:,.|")


def clean_name(product):
    """The form used to compare names: 'Realme 12 Pro+ 5G' -> 'realme 12 pro plus'."""
    text = plain(product).lower().replace("+", " plus ")
    text = re.sub(r"\b[45] ?g\b", " ", text)
    text = re.sub(r"[^\w]+", " ", text)
    text = re.sub(r"^\s*xiaomi (?=redmi|poco)", "", text)
    return " ".join(text.split())


def looks_like_name(name):
    return (bool(name) and len(name) <= 60 and len(name.split()) <= 8
            and not NOT_A_NAME.search(name) and bool(re.search(r"[A-Za-z]", name)))


def is_two_models(name):
    return bool(re.search(r"\s/\s|\bor\b|\bya\b| या |/Pro", name))


def brand_names(text):
    """Product names that start with a known brand, in the order they appear."""
    names, end_of_last = [], 0
    for match in BRAND.finditer(text):
        if match.start() < end_of_last:
            continue
        words, position = [match.group(0)], match.end()
        while True:
            word = re.match(r" (\(\w{1,4}\)|[A-Za-z0-9][\w+\-]*\+?)", text[position:])
            if not word:
                break
            value = word.group(1)
            if not (re.search(r"\d", value) or value.lower().rstrip("+") in MODEL_WORDS
                    or value[0].isupper() or value.startswith("(")):
                break
            words.append(value)
            position += word.end()
        end_of_last = position
        if len(words) > 1:
            names.append(tidy_name(" ".join(words)))
    return [n for n in names if n]


def name_before(segment):
    """The product named in the text just before a price, or None if it is not clear."""
    bold = [tidy_name(b) for b in re.findall(r"\*\*(.+?)\*\*", segment)]
    bold = [b for b in bold if looks_like_name(b)]
    if bold:
        return bold[-1]
    starts_list = LIST_START.match(segment)
    head = re.split(r"\s+-\s+|:|\s+(?:at|@)\s+", LIST_START.sub("", segment))[0]
    head = tidy_name(head)
    if starts_list and looks_like_name(head) and (re.search(r"\d", head) or BRAND.search(head)):
        return head
    named = brand_names(re.sub(r"\*+", "", segment))
    return named[-1] if named else None


def name_of_item(line):
    """A heading or list line without a price, which the next "Price:" line belongs to."""
    bold = [tidy_name(b) for b in re.findall(r"\*\*(.+?)\*\*", line)]
    bold = [b for b in bold if looks_like_name(b)]
    heading = line.lstrip().startswith("#") or LIST_START.match(line) or (
        line.strip().startswith("**") and line.strip().endswith("**"))
    if not heading:
        return None
    if bold:
        return bold[-1]
    named = brand_names(line)
    return named[-1] if named else None


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def claim(product, low, high, text):
    """`text` is the row or line the claim came from."""
    return {"product": product, "name": clean_name(product), "storage": storage_of(text),
            "price_low": low, "price_high": high,
            "marks": [[int(a), int(b), int(c or b)] for a, b, c in MARK.findall(text)]}


def read_table(rows):
    """Claims from one table. Returns (claims, reasons it needs a person)."""
    header = cells(rows[0])
    price_at = next((i for i, h in enumerate(header) if PRICE_HEADER.search(h)), None)
    if price_at is None:
        if any(prices_in(row) for row in rows):
            return [], ["a table has prices but no price column"]
        return [], []  # a comparison table with no prices
    not_rank = [i for i, h in enumerate(header)
                if i != price_at and not RANK_HEADER.match(re.sub(r"\*", "", h))]
    name_at = next((i for i in not_rank if MODEL_HEADER.search(header[i])),
                   not_rank[0] if not_rank else 0)
    found, reasons = [], []
    for row in rows[1:]:
        values = cells(row)
        if all(re.fullmatch(r"[:\- ]*", v) for v in values):
            continue
        name = tidy_name(values[name_at]) if name_at < len(values) else ""
        price_cell = MARK.sub("", values[price_at]) if price_at < len(values) else ""
        price = None
        bare = re.match(rf"^[*\s]*{ABOUT}[*\s]*({NUMBER})", price_cell, re.I)
        if bare and not re.search(CURRENCY, price_cell) and number(bare.group(1)) >= 100:
            second = re.match(rf"\s*(?:-|to)\s*({NUMBER})", price_cell[bare.end():])
            low = number(bare.group(1))
            price = (low, number(second.group(1)) if second else low)
        if price is None:
            # If the row's cells are shifted, the price is the one marked with ₹ elsewhere.
            for cell in [price_cell] + [v for i, v in enumerate(values) if i != name_at]:
                if prices_in(cell):
                    price = prices_in(cell)[0][2:]
                    break
        if not looks_like_name(name) or is_two_models(name):
            reasons.append(f"table row with an unclear product: {name[:40]}")
        elif price is None:
            reasons.append(f"table row with no price: {name[:40]}")
        else:
            found.append(claim(name, price[0], price[1], row))
    return found, reasons


def read_answer(text):
    """Returns (claims, needs_hand). needs_hand is None, or why a person has to read it."""
    lines = plain(text or "").split("\n")
    tables, others, block = [], [], []
    for line in lines + [""]:
        if line.strip().startswith("|"):
            block.append(line)
            continue
        if block:
            tables.append(block)
            block = []
        others.append(line)

    found, reasons = [], []
    for table in tables:
        claims_found, table_reasons = read_table(table)
        found += claims_found
        reasons += table_reasons

    item, loose, unpriced = None, [], []
    for line in others:
        prices = prices_in(line)
        if not prices:
            item = name_of_item(line) or item
            # A named product with only "under ₹X", or a figure without ₹, must not vanish.
            currency = re.search(CURRENCY, line)
            if currency and LIST_START.match(line):
                name = name_before(line[:currency.start()])
                if name and BRAND.search(name):
                    unpriced.append((name, line.strip()))
            elif re.search(r"(?<![\d,])\d{1,3},\d{3}(?![\d,])(?!\s*(?:mAh|MP|nits|Hz))", line, re.I):
                unpriced += [(name, line.strip()) for name in brand_names(line)[:1]]
            continue
        start_of_segment, named_on_line = 0, False
        for start, end, low, high in prices:
            segment = line[start_of_segment:start]
            start_of_segment = end
            label = LABEL.match(re.sub(r"^[\s\-*•]+", "", line))
            name = item if label else name_before(segment)
            if name and is_two_models(name):
                reasons.append(f"two models share one price: {name[:40]}")
            elif name:
                found.append(claim(name, low, high, line))
                item, named_on_line = None, True
            elif named_on_line:
                reasons.append(f"two prices for one product: {line.strip()[:60]}")
            else:
                loose.append(line.strip())

    # A later line about a product already listed (a summary) is not a new claim.
    # The same model in another storage size is a separate claim.
    unique, names = {}, set()
    for c in found:
        if c["storage"] or c["name"] not in names:
            unique.setdefault((c["name"], c["storage"]), c)
            names.add(c["name"])
    for line in loose:
        flat = clean_name(line)
        if not any(name in flat or name.split(" ", 1)[-1] in flat for name in names):
            reasons.append(f"a price with no clear product: {line[:60]}")
    for name, line in unpriced:
        if clean_name(name) not in names:
            reasons.append(f"a product with no clear price: {line[:60]}")
    if not names and not reasons:
        reasons.append("no product with a price was found")
    return list(unique.values()), "; ".join(reasons) or None
