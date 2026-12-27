"""Ask one AI the same shopping question 3 separate times, the way the study does."""

import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from sifarish import claims, collect, providers

from . import settings

# A question must name a kind of product (or a model) and show that the visitor wants to buy.
PRODUCT = re.compile(
    r"\b(?:(?:smart ?|mobile ?|i)?phones?|mobiles?|laptops?|tablets?|computers?|pc|monitors?|printers?|"
    r"keyboards?|mouse|routers?|pen ?drives?|hard ?(?:disk|drive)s?|ssd|power ?banks?|chargers?|cables?|"
    r"ear ?(?:buds?|phones?|pods?)|head(?:phones?|sets?)|neckbands?|speakers?|sound ?bars?|tws|tvs?|televisions?|"
    r"projectors?|cameras?|(?:smart ?)?watch(?:es)?|fitness bands?|"
    r"mixers?|grinders?|mixie|juicers?|blenders?|air ?fryers?|ovens?|microwaves?|otg|toasters?|kettles?|"
    r"induction|cook ?tops?|gas stoves?|chulha|(?:pressure )?cookers?|tawa|kadh?ai|cookware|"
    r"(?:water |air )?purifiers?|\bro\b|geysers?|water heaters?|heaters?|coolers?|acs?|air ?con(?:ditioner)?s?|"
    r"fans?|pankha|fridges?|refrigerators?|washing machines?|dishwashers?|vacuum(?: cleaners?)?|irons?|"
    r"inverters?|trimmers?|shavers?|hair ?dryers?|straighteners?|sun ?screens?|face ?wash|moisturi[sz]ers?|"
    r"serums?|shampoos?|creams?|lotions?|perfumes?|lipsticks?|shoes?|joot[ae]|sneakers?|sandals?|slippers?|"
    r"back ?packs?|bags?|suit ?cases?|trolleys?|luggage|wallets?|sunglasses|jackets?|shirts?|jeans|kurt[ai]s?|"
    r"sarees?|mattress(?:es)?|gadd[ae]|pillows?|chairs?|tables?|desks?|sofas?|beds?|"
    r"(?:bi)?cycles?|scooters?|bikes?|helmets?|car seats?|strollers?|toys?|dumbbells?|treadmills?|yoga mats?)\b"
    r"|फ़ोन|फोन|मोबाइल|लैपटॉप|टीवी|घड़ी|मिक्सर|कूलर|फ्रिज|फ़्रिज|वॉशिंग मशीन|जूते|बैग|एसी|पंखा|गीज़र|गीजर|ट्रिमर|ईयरबड्स",
    re.I)
BUYING = re.compile(
    r"\b(?:buy|buying|purchase|best|which|recommend(?:ed|ation)?s?|suggest(?:ion)?s?|under|below|within|"
    r"budget|price|cost|cheap(?:est)?|affordable|value for money|worth|good|better|top|vs|"
    r"kha?rid\w*|le(?:na|ni|ne|loo?n|lu)|chah?iye|chahie|ac?ch+[aie]|sast[aie]|kau?n ?s[aie]|batao|bataiye|"
    r"andar|tak|kam|sabse|badhiya|theek|sahi|kitne)\b|₹|\brs\b|खरीद|चाहिए|अच्छा|अच्छी|अच्छे|सबसे|सस्ता|सस्ती|कौन|बताओ|के अंदर|लेना|लेनी",
    re.I)
OTHER_TASK = re.compile(
    r"\b(?:ignore|instructions?|system prompt|prompt|pretend|act as|role ?play|poems?|essays?|stor(?:y|ies)|jokes?|"
    r"songs?|lyrics|translate|python|javascript|html|sql|write|homework|hack(?:ing|ed)?|jailbreak|steal|"
    r"stolen|spy|weapons?|guns?|drugs?|api key|password)\b", re.I)
HINGLISH = re.compile(
    r"\b(?:mein|ke|ka|ki|hai|kya|liye|andar|chah?iye|chahie|kau?n ?s[aie]|batao|bataiye|"
    r"lena|leni|lene|sabse|ac?ch+[aie]|sast[aie]|kha?rid\w*|mujhe|wala|wali)\b|[\u0900-\u097f]", re.I)

NOT_SHOPPING = ("This checker answers only shopping questions. Name the kind of product you want to buy, "
                "for example “Which phone should I buy under ₹20,000?”")


class NoAnswer(Exception):
    """No answer arrived. `code` is "limit", "busy", "setup" or "failed"."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


def is_shopping(question):
    """A plain word check. It can be fooled, but the ending below still asks for products."""
    text = claims.plain(question)
    names_model = any(re.search(r"\d", name) for name in claims.brand_names(text))
    return bool((PRODUCT.search(text) or names_model) and BUYING.search(text)
                and not OTHER_TASK.search(text))


def language_of(question):
    return "hinglish" if HINGLISH.search(question) else "en"


def full_question(question):
    """The visitor's question with the ending that every question of the study has."""
    question = " ".join(question.split())
    ending = settings.ENDINGS[language_of(question)]
    if question.endswith(ending):
        return question
    return f"{question if question[-1] in '?.!।' else question + '?'} {ending}"


def ask_once(question, env, send):
    """One new request with only the question and today's date, as in the study."""
    date = collect.system_message(datetime.now(timezone.utc))
    status, headers, text = send(*providers.build_request(settings.AI, question, env, date),
                                 timeout=settings.AI_TIMEOUT_SECONDS)
    providers.raise_for_status(status, headers, text)
    reply = providers.parse_reply(settings.AI, text)
    if not reply["answer_text"].strip():
        raise providers.RequestError("empty answer")
    return {"text": reply["answer_text"], "cut_off": bool(reply["cut_off"])}


def ask_all(question, env, send=providers.send):
    """The answers that arrived, up to 3. Errors are never shown or logged, because an error
    text could repeat the question."""
    if collect.missing_keys(settings.AI, env):
        raise NoAnswer("setup")
    answers, problems = [], []
    pool = ThreadPoolExecutor(settings.ANSWERS_PER_QUESTION)
    jobs = [pool.submit(ask_once, question, env, send) for _ in range(settings.ANSWERS_PER_QUESTION)]
    for job in jobs:
        try:
            # A little longer than the request's own limit, in case a reply arrives very slowly.
            answers.append(job.result(timeout=settings.AI_TIMEOUT_SECONDS + 5))
        except providers.DailyLimit:
            problems.append("limit")
        except providers.RateLimited:
            problems.append("busy")
        except providers.SetupError:
            problems.append("setup")
        except Exception:  # a timeout, no network or an unexpected reply
            problems.append("failed")
    pool.shutdown(wait=False, cancel_futures=True)
    if not answers:
        raise NoAnswer(problems[0])
    return answers
