"""The one list of shops and the page rules of our code check (sifarish.gate).

What kind of page is this? Decided from its address alone, so that anyone can repeat it.
A page counts only if the site is on the list and the address has the shape of one product's
page there. Everything else is stopped, also when we simply do not know the site.
Written on 29 December 2026 for the 13 questions of the fix test. Not to be changed after
that test starts.
"""

import re
from urllib.parse import urlsplit

USUAL = r"/products?/[^/]+"  # the shape most brands' own shops use

# Site: the shape of one product's address on it. Only shops in India and brands' India sites.
SHOPS = {
    # Indian shops that sell many brands
    "amazon.in": r"/(?:dp|gp/product)/[a-z0-9]{10}",
    "flipkart.com": r"/p/itm",
    "croma.com": r"/p/\d",
    "reliancedigital.in": r"/product/[^/]+|/p/\d",
    "vijaysales.com": r"/p/[^/]+",
    "jiomart.com": r"/p/[^/]+",
    "tatacliq.com": r"/p-mp\d",
    "snapdeal.com": USUAL,
    "meesho.com": r"/p/[^/]+",
    "bigbasket.com": r"/pd/\d",
    "blinkit.com": r"/prid/\d",
    "zepto.com": r"/pvid/",
    "zeptonow.com": r"/pvid/",
    "poorvika.com": r"/p/?$",
    "jamesandco.in": USUAL,
    "myntra.com": r"/\d+/buy",
    "ajio.com": r"/p/\d",
    "nykaa.com": r"/p/\d",
    "purplle.com": USUAL,
    "tirabeauty.com": USUAL,
    "decathlon.in": r"/p/\d",
    # Phones and laptops
    "samsung.com": r"^/in/.+[-/](?:sm-)?[a-z]{1,2}\d{2}[a-z0-9]{5,}(?:-[a-z0-9]+)?/?(?:buy/?)?$",
    "mi.com": r"^/in/(?:buy/)?product/[^/]+",
    "buy.realme.com": r"^/in/goods/\d",
    "shop.vivo.com": r"^/in/product/\d",
    "shop.iqoo.com": r"^/in/product/\d",
    "oppo.com": r"^/in/product/[^/]+",
    "oneplus.in": r"^/buy[-/]oneplus",
    "in.nothing.tech": USUAL,
    "motorola.in": r"/p/?$",
    "lenovo.com": r"^/in/en/p/",
    "hp.com": r"^/in-en/shop/(?:products/.+|[^/]*\d[^/]*\.html$)",
    "dell.com": r"^/en-in/shop/.*/spd/",
    "in.store.asus.com": r"^/[^/]*\d[^/]*\.html$",
    # Earbuds
    "boat-lifestyle.com": USUAL,
    "gonoise.com": USUAL,
    "boultaudio.com": USUAL,
    "goboult.com": USUAL,
    "mivi.in": USUAL,
    "truke.in": USUAL,
    "zebronics.com": USUAL,
    # Kitchen, home and water
    "domesticappliances.philips.co.in": USUAL,
    "shop.bajajelectricals.com": USUAL,
    "shop.ttkprestige.com": r"^/prestige-[^/]+\.html$",
    "shop.preethi.in": USUAL,
    "butterflyindia.com": USUAL,
    "crompton.co.in": USUAL,
    "havells.com": USUAL,
    "wonderchef.com": USUAL,
    "agarolifestyle.com": USUAL,
    "kent.co.in": USUAL,
    "livpure.com": USUAL,
    "pureitwater.com": USUAL,
    "aosmithindia.com": USUAL,
    "lg.com": r"^/in/(?:[^/]+/)+[a-z]{1,3}-?[a-z]{0,2}\d{1,3}[a-z0-9]{3,}[^/]*/?$",
    "whirlpoolindia.com": r"/p/?$",
    "voltas.com": USUAL,
    # Sunscreen and trimmers
    "lakmeindia.com": USUAL,
    "dotandkey.com": USUAL,
    "thedermaco.com": USUAL,
    "beminimalist.co": USUAL,
    "mamaearth.in": USUAL,
    "aqualogica.in": USUAL,
    "drsheths.com": USUAL,
    "foxtale.in": USUAL,
    "reequil.com": USUAL,
    "plumgoodness.com": USUAL,
    "syska.co.in": USUAL,
    "beardo.in": USUAL,
    # Shoes
    "in.puma.com": r"/pd/[^/]+",
    "adidas.co.in": r"/[a-z0-9]{6}\.html$",
    "nike.com": r"^/in/t/[^/]+",
    "skechers.in": r"/\d{5,6}[a-z0-9-]*\.html$",
    "asics.com": r"^/in/en-in/.+/p/",
    "campusactivewear.com": USUAL,
    "redtape.com": USUAL,
}

# Sites that show or compare other shops' prices.
PRICE_TRACKERS = {
    "smartprix.com", "91mobiles.com", "mysmartprice.com", "pricehistory.app", "pricehistoryapp.com",
    "pricebefore.com", "buyhatke.com", "cheapestinindia.com", "pricepe.in", "comparos.in", "giznext.com",
    "fridgetracker.in", "washingmachinetracker.in", "indiafreestuff.in", "detectadeal.com", "compareraja.in",
}

ARTICLE_WORDS = re.compile(
    r"/(?:blogs?|news|articles?|unboxed|(?:web-)?stories|features|guides?|journal|[^/]*reviews?)(?:/|$)"
    r"|(?:^|[/-])(?:best|top-\d+)-", re.I)
LIST_WORDS = re.compile(
    r"/(?:s|q|c|search|collections?|category|campaign|product-list|listings?|sale|offers?)(?:/|\?|$)"
    r"|[?&](?:q|k|query|search)=|price-?list|(?:under|below)[-_]", re.I)

PRODUCT, TRACKER, ARTICLE, LIST, UNKNOWN_SITE, UNCLEAR = (
    "a product page of a shop", "a price tracker or comparison site", "an article, a review or a best-of list",
    "a list or search page", "on a site that is not in our shop list", "of a kind we cannot tell from its address")


def page_type(url):
    """One of the six kinds above."""
    address = urlsplit(url)
    site = re.sub(r"^(?:www|m)\.", "", address.netloc.lower())
    if site in PRICE_TRACKERS:
        return TRACKER
    if site in SHOPS and re.search(SHOPS[site], address.path, re.I):
        return PRODUCT
    if ARTICLE_WORDS.search(address.path):
        return ARTICLE
    if LIST_WORDS.search(f"{address.path}?{address.query}"):
        return LIST
    return UNCLEAR if site in SHOPS else UNKNOWN_SITE


OUT_OF_STOCK = re.compile(
    r"out[ -]?of[ -]?stock|sold out|no longer available|discontinued|notify me when|"
    r"\b(?:currently|temporarily|product|item|model)(?: is| are)?(?: currently| temporarily)? (?:unavailable|not available)",
    re.I)
# Many shop pages carry this hidden label next to every size, also when all are in stock.
HIDDEN_LABEL = re.compile(r"variant sold out or unavailable", re.I)


def says_out_of_stock(text):
    """Strict: one such notice anywhere on the page is enough, even if it is about another size."""
    return bool(OUT_OF_STOCK.search(HIDDEN_LABEL.sub("", " ".join(text.split()))))
