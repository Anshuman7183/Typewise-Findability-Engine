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

NUMBER = r"(?:\d{1,3}(?: \d{3}(?!\d))+|\d+(?:,\d+)*)(?:\.\d+)?(?: ?(?:[kK](?![a-zA-Z])|lakhs?\b))?"
CURRENCY = r"(?:₹|\bRs\.?|\bINR\b)"
ABOUT = r"(?:[~≈]|approx\.?|around|lagbhag|लगभग)?"
ONE = rf"(?:{CURRENCY}[ *]*{ABOUT}[ *]*{NUMBER}|(?<![\w.,]){NUMBER}[ *]*(?:₹|/-|Rs\b|INR\b|rupees|रुपये|रुपए))"
UNIT = r"(?:GB|TB|g|gm|gms|ml|l|L|litres?|liters?|kg|W|watts?|mAh|MP|nits|Hz|cm|mm|inch|star|ton|rpm|BTU|km|hours?|hrs?|reviews?|ratings?)\b"
# A price, or a range of two prices: "₹23,999 - ₹25,999", "₹27,999 se ₹29,999".
PRICE = re.compile(
    rf"(?P<first>{ONE})(?:\s*(?:-|to|se|से)\s*(?P<second>{ONE}|{NUMBER}(?!\d|\s*{UNIT})))?", re.I)

# Words around a price that show it is the budget, a discount or an instalment.
BEFORE_NOT_A_PRICE = re.compile(
    r"(\b(?:under|below|within|budget(?: of)?|less than|up ?to|sub|by|save|extra|over|above)|≤|<|"
    r"\bEMIs?\b(?: (?:from|at|of|starts?|starting|options?|plans?))*:?)"
    r"[\s\-*]*(?:the |just )?$", re.I)
AFTER_NOT_A_PRICE = re.compile(
    r"^[\s*+)]*(?:\+?\s*)?(ke andar|ke under|ke bheetar|ke niche|se kam|se neeche|tak\b|"
    r"के अंदर|के भीतर|के नीचे|से नीचे|से कम|तक|की सीमा|या (?:less|उससे कम)|or (?:less|lower|below)|"
    r"off\b|cash ?back|discount|variance|segment|ceiling|bracket|range|price (?:tier|band|bracket)|"
    r"mark\b|limit|budget|(?:/|per |a |every )\s?(?:month|mo\b|g\b|gm\b|ml\b|unit)|(?:no[- ]cost )?EMI\b)", re.I)

BRANDS = (
    "google pixel|pixel|samsung|galaxy|redmi|xiaomi|poco|realme|oneplus|one plus|vivo|oppo|iqoo|"
    "nothing|cmf|motorola|moto|infinix|tecno|lava|nokia|honor|apple|iphone|"
    "lenovo|hp|dell|asus|acer|msi|"
    "boat|boult|noise|fire-boltt|jbl|sony|amazfit|"
    "preethi|bajaj|philips|prestige|butterfly|sujata|havells|crompton|wonderchef|panasonic|"
    "lg|whirlpool|godrej|haier|voltas|daikin|blue star|bosch|ifb|kent|aquaguard|pureit|"
    "morphy richards|inalsa|pigeon|usha|orient|atomberg|hawkins|"
    "puma|adidas|nike|campus|bata|sparx|asics|skechers|red tape|"
    "skybags|american tourister|safari|vip|aristocrat|mokobara|nivea|minimalist|"
    "neutrogena|lakme|dot & key|the derma co|aqualogica|wild stone|beardo|ustraa|braun"
)
BRAND = re.compile(rf"(?<![\w-])(?:{BRANDS})(?![\w-])", re.I)
# Words that can follow the brand as part of a model name.
MODEL_WORDS = {"pro", "plus", "max", "ultra", "lite", "note", "nord", "neo", "edge", "phone",
               "galaxy", "pixel", "narzo", "gt", "ce", "fusion", "airdopes", "ideapad",
               "vivobook", "aspire", "watch", "buds", "book", "zero", "power", "fit", "mixer"}

LABEL = re.compile(r"^(approx\.?|price|mrp|selling price|sale price|offer price|cost|current price|estimated price|kimat|keemat|daam|"
                   r"कीमत|क़ीमत|प्राइस|दाम|अनुमानित)", re.I)
NOT_A_NAME = re.compile(
    r"^(approx|budget|price|mrp|selling|emi\b|cost\b|pros?\b|cons\b|best\b|top\b|note\b|tip\b|why\b|kyun|processor|display|"
    r"camera|battery|quick|overall|कीमत|क़ीमत|प्राइस)|[?]$|:$", re.I)
PRICE_HEADER = re.compile(r"price|\bmrp\b|\bcost\b|₹|\bINR\b|\bRs\b|कीमत|क़ीमत|प्राइस|दाम|kimat|keemat", re.I)
MODEL_HEADER = re.compile(r"model|phone|product|device|laptop|name|मॉडल|फ़ोन|फोन|प्रोडक्ट|नाम", re.I)
FIGURE = re.compile(rf"(?<![\d,.])\d{{1,2}},(?:\d{{2}},)?\d{{3}}(?![\d,])(?!\s*{UNIT})", re.I)
RANK_HEADER = re.compile(r"^(#|rank|no\.?|sr\.?|क्रम|क्रमांक)$", re.I)
STORAGE = re.compile(r"(?<![\d.])(\d+)\s*(GB|TB)\b", re.I)
# "3. Puma Softride - 2,499": a list line that ends in a plain figure.
PLAIN_FIGURE = re.compile(
    rf"^(?P<head>.+?)\s+-\s+[*]*{ABOUT}[ *]*(?P<price>\d{{1,2}},(?:\d{{2}},)?\d{{3}}|\d{{3,6}})[*]*\s*(?:\([^()]*\))?[\s.*]*$",
    re.I)
SIZE = re.compile(rf"^\(?\d+(?:\.\d+)?\s*{UNIT}\)?$", re.I)
NEW_ITEM = re.compile(r"^\s{0,3}(?:#{1,6}\s|(?:\*\*)?\s*\d{1,2}[.)]\s|\*\*[^*]+\*\*:?\s*$)")
LIST_START = re.compile(r"^\s*(?:#{1,6}\s*)?(?:\*\*)?\s*(?:\d{1,2}[.)]|[-*•])\s+")


def plain(text):
    return text.translate(PLAIN)


def number(text):
    """'28,499', '20 000', '₹17.5k', '₹1.2 lakh' -> whole rupees."""
    found = re.search(NUMBER, text, re.I)
    digits = found.group(0).replace(",", "").replace(" ", "")
    if "lakh" in digits.lower():
        return round(float(digits.lower().split("lakh")[0]) * 100_000)
    if digits[-1] in "kK":
        return round(float(digits[:-1]) * 1000)
    return round(float(digits))


def amounts_in(line):
    """Every rupee amount in a line as (start, end, low, high, is_price).
    is_price is False for a budget, a discount or an instalment."""
    line = MARK.sub(lambda m: " " * len(m.group(0)), line)
    found = []
    for match in PRICE.finditer(line):
        is_price = not (BEFORE_NOT_A_PRICE.search(line[:match.start()])
                        or AFTER_NOT_A_PRICE.search(line[match.end():]))
        low = number(match.group("first"))
        high = number(match.group("second")) if match.group("second") else low
        found.append((match.start(), match.end(), low, max(low, high), is_price))
    return found


def prices_in(line):
    return [amount[:4] for amount in amounts_in(line) if amount[4]]


def storage_sizes(text):
    """Storage sizes in a text. Under 32 GB is memory; "up to 1 TB" is a card slot."""
    text = re.sub(r"(?:up ?to|expandable(?: to| up to)?)\s*\d+\s*(?:GB|TB)", "", text, flags=re.I)
    sizes = [(int(n), unit.upper()) for n, unit in STORAGE.findall(text)]
    return sorted({f"{n}{unit}" for n, unit in sizes if unit == "TB" or n >= 32})


def storage_of(text):
    """The storage size, if exactly one is written."""
    sizes = storage_sizes(text)
    return sizes[0] if len(sizes) == 1 else None


def tidy_name(text):
    """The model name as the AI wrote it, without markup, notes in brackets or storage."""
    text = MARK.sub("", text).split("<br")[0]
    text = re.sub(r"[*_`]+", "", text)
    text = re.sub(r"^\s*(?:#+\s*)?(?:\d{1,2}[.)]\s+)?", "", text)
    text = re.sub(r"\([^()]*(?:\bGB\b|\dGB|\bTB\b|RAM|20\d\d|\bby\b|refresh|launch)[^()]*\)",
                  "", text, flags=re.I)
    parts = re.split(r"\s+-\s+|\s*:\s", text)
    # A pack size after a dash is part of the product: "Sun Gel SPF 50 - 50g".
    size = f" {parts[1].strip()}" if len(parts) > 1 and SIZE.match(parts[1].strip()) else ""
    text = parts[0] + size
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
    return (bool(name) and len(name) <= 90 and len(name.split()) <= 12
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


def is_title(name):
    """Two or more words that all start with a capital or a digit: "Puma Softride"."""
    words = re.findall(r"[A-Za-z0-9][\w+\-]*", name)
    return len(words) >= 2 and all(w[0].isupper() or w[0].isdigit() for w in words)


def bold_names(text):
    names = [tidy_name(b) for b in re.findall(r"\*\*(.+?)\*\*", text)]
    return [n for n in names if looks_like_name(n)]


def name_before(segment):
    """The product named in the text just before a price, or None if it is not clear."""
    if bold_names(segment):
        return bold_names(segment)[-1]
    if LIST_START.match(segment):
        head = tidy_name(re.split(r"\s+(?:at|@)\s+|:", LIST_START.sub("", segment))[0])
        if looks_like_name(head) and (
                re.search(r"\d", head) or BRAND.search(head) or is_title(head)):
            return head
    named = brand_names(re.sub(r"\*+", "", segment))
    return named[-1] if named else None


def name_of_item(line):
    """The product in a heading or list line, which a "Price:" line below belongs to."""
    if bold_names(line):
        return bold_names(line)[-1]
    if brand_names(line):
        return brand_names(line)[-1]
    text = LIST_START.sub("", line).lstrip("# ")
    for part in [text] + text.split(":")[1:]:
        name = tidy_name(part)
        if looks_like_name(name) and is_title(name):
            return name
    return None


def limit_only_name(segment):
    """A product named just before a mere limit: "The Pixel 7a is under ₹30,000"."""
    name = name_before(segment)
    if name and BRAND.search(name):
        return name
    after_name = re.sub(r"\*+", "", segment).split(name)[-1] if name else ""
    if name and is_title(name) and LIST_START.match(segment) and len(after_name.split()) <= 4:
        return name  # "- Skybags Trooper - under ₹3,000", but not a long shopping tip
    title = re.search(r"((?:[A-Z][\w+\-]*)(?: [A-Z0-9(][\w+\-)]*)+) "
                      r"(?:is|comes|costs|sells|stays|hai|ka)\b[^.]*$", segment)
    return tidy_name(title.group(1)) if title else None


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def claim(product, low, high, text):
    """`text` is the row or line the claim came from."""
    return {"product": product, "name": clean_name(product), "storage": storage_of(text),
            "sizes": storage_sizes(text),  # removed again in read_answer
            "price_low": low, "price_high": high,
            "marks": [[int(a), int(b), int(c or b)] for a, b, c in MARK.findall(text)]}


def read_table(rows):
    """Claims from one table. Returns (claims, reasons it needs a person)."""
    header = cells(rows[0])
    price_columns = [i for i, h in enumerate(header) if PRICE_HEADER.search(h)]
    if len(price_columns) > 1:
        return [], ["a table has more than one price column"]
    price_at = price_columns[0] if price_columns else None
    if price_at is None:
        if any(prices_in(row) or any(FIGURE.fullmatch(c.strip("*~≈ ")) for c in cells(row))
               for row in rows):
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
        if bare and not prices_in(price_cell) and not re.search(CURRENCY, price_cell):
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
        elif len(prices_in(price_cell)) > 1:
            reasons.append(f"two prices for one product: {name[:40]}")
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

    written, more = read_lines(others)
    found += written
    reasons += more

    # A later line about a product already listed (a summary) is not a new claim, but a
    # different price is. The same model in another storage size is a separate claim.
    unique, prices = {}, {}
    for c in found:
        price = (c["price_low"], c["price_high"])
        if c["name"] in prices and not c["storage"]:
            if price not in prices[c["name"]]:
                reasons.append(f"two prices for one product: {c['product'][:40]}")
            continue
        if unique.setdefault((c["name"], c["storage"]), c) is not c and price not in prices[c["name"]]:
            reasons.append(f"two prices for one product: {c['product'][:40]}")
        prices.setdefault(c["name"], set()).add(price)
    result = list(unique.values())
    for c in result:
        if len(c.pop("sizes")) > 1:
            reasons.append(f"more than one storage size: {c['product'][:40]}")
    reasons += left_over(others, result)
    if not result and not reasons:
        reasons.append("no product with a price was found")
    return result, "; ".join(dict.fromkeys(reasons)) or None


def read_lines(lines):
    """Claims outside tables. Returns (claims, reasons it needs a person)."""
    found, reasons = [], []
    item, block = None, []  # the product being described, and its lines so far
    in_block = []           # claims made in this block

    def close_block():
        # A storage size on another line of the same product belongs to it.
        for c in in_block:
            if not c["sizes"]:
                c["sizes"] = storage_sizes("\n".join(block))
                c["storage"] = c["sizes"][0] if len(c["sizes"]) == 1 else None

    for line in lines:
        prices = prices_in(line)
        plain_figure = None if prices or not LIST_START.match(line) else PLAIN_FIGURE.match(line)
        if plain_figure:
            name = tidy_name(LIST_START.sub("", plain_figure.group("head")))
            if looks_like_name(name) and (BRAND.search(name) or is_title(name)):
                start = plain_figure.start("price")
                low = number(plain_figure.group("price"))
                prices = [(start, plain_figure.end("price"), low, low)]
        bullet = re.match(r"^\s{0,1}[-*•]\s", line)
        starts_item = NEW_ITEM.match(line) or (bullet and name_of_item(line) and (
            prices and not LABEL.match(re.sub(r"^[\s\-*•]+", "", line))))
        ends_item = line.strip() and not re.match(r"^\s+|^[-*•]", line)
        if starts_item or ends_item:
            close_block()
            block, in_block, item = [], [], None
        block.append(line)
        if starts_item and not prices:
            item = name_of_item(line)
        elif not prices and item is None and bullet and not in_block:
            item = name_of_item(line)

        start_of_segment, named_on_line = 0, False
        for start, end, low, high in prices:
            segment = line[start_of_segment:start]
            start_of_segment = end
            label = LABEL.match(re.sub(r"^[\s\-*•]+", "", line))
            name = item if label else name_before(segment)
            if name and is_two_models(name):
                reasons.append(f"two models share one price: {name[:40]}")
                item = None
            elif name:
                found.append(claim(name, low, high, line))
                in_block.append(found[-1])
                item, named_on_line = None, True
            elif named_on_line or in_block:
                same = in_block[-1]
                if (low, high) != (same["price_low"], same["price_high"]):
                    reasons.append(f"two prices for one product: {line.strip()[:60]}")
            else:
                reasons.append(("loose", line.strip(), low, high))
    close_block()

    # A price in a summary line is fine if it repeats the price of a product named there.
    final = []
    for reason in reasons:
        if isinstance(reason, tuple):
            _, line, low, high = reason
            if any(mentions(line, c) and (low, high) == (c["price_low"], c["price_high"])
                   for c in found):
                continue
            reason = f"a price with no clear product: {line[:60]}"
        final.append(reason)
    return found, final


def mentions(line, c):
    """Is the claim's product named in the line, with or without its brand?"""
    flat = f" {clean_name(line)} "
    short = c["name"].split(" ", 1)[-1]
    return f" {c['name']} " in flat or (len(short.split()) > 1 and f" {short} " in flat)


def left_over(lines, found):
    """Reasons for products and figures that did not become a claim, so none is lost."""
    reasons = []
    for line in lines:
        start_of_segment = 0
        for start, end, _, _, is_price in amounts_in(line):
            name = None if is_price else limit_only_name(line[start_of_segment:start])
            start_of_segment = end
            if name and not any(mentions(name, c) for c in found):
                reasons.append(f"a product with only a limit: {line.strip()[:60]}")
        if not amounts_in(line) and FIGURE.search(line):
            named = brand_names(line) or (LIST_START.match(line) and [line])
            if named and not any(mentions(line, c) for c in found):
                reasons.append(f"a figure that may be a price: {line.strip()[:60]}")
        if (storage_sizes(line) and any(not c["storage"] for c in found)
                and re.search(r"\b(all|prices?|variants?|versions?)\b", line, re.I)
                and not amounts_in(line)):
            reasons.append(f"a storage size with no clear product: {line.strip()[:60]}")
    return reasons
