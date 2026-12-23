"""Regression tests for the deal logic. Run: python -m pytest tests -q  (or python tests/test_scoring.py)"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import brands as BR  # noqa: E402
import scoring  # noqa: E402
import shopify  # noqa: E402
from models import Item  # noqa: E402


def mk(title, summary="", **kw):
    it = Item(title=title, link="https://example.com/" + title[:10], source=kw.pop("source", "Test"), kind="deal",
              summary=summary, **kw)
    it.sources = [it.source]
    scoring.classify(it)
    scoring.extract_pricing(it)
    scoring.score_deal(it)
    return it


def test_stacked_discount_compounds():
    it = mk("Old Navy 50% Off Early Black Friday + Extra 30% Off From $1.47")
    assert it.pct_off == 65


def test_up_to_is_discounted():
    it = mk("Nordstrom Rack Up to 70% Off")
    assert it.pct_off == 56


def test_reg_price_math_and_savings():
    it = mk("Men's Wool Overcoat $120 (reg. $400)")
    assert it.pct_off == 70 and it.saved == 280 and it.is_clothing


def test_dealnews_down_from():
    it = mk("Banana Republic Sale", "The men's Signature Suit Jacket is $150, down from $450.")
    assert it.orig_price == 450 and it.pct_off >= 66


def test_price_history_evidence():
    it = mk("Nike Jordan Session Shoes $45", "It's the best price we could find by $15.")
    assert "price_history" in it.flags
    assert any("Best price" in r for r in it.reasons)


def test_brand_baseline_rewards_rare_discounts():
    pata = mk("Patagonia Nano Puff Jacket 40% off")
    navy = mk("Old Navy Puffer Jacket 40% off")
    assert pata.score > navy.score


def test_catches_penalize():
    clean = mk("Levi's 501 Jeans $30 (reg $70)")
    instore = mk("Levi's 501 Jeans $30 (reg $70) in-store only YMMV")
    assert instore.score < clean.score and "In-store only / YMMV" in instore.warnings


def test_not_clothing_false_positives():
    for t in ["Givenchy Eau De Parfum 3.3oz $60", "Insulated Stainless Steel Water Bottle $8",
              "Eddie Bauer Soft King Size Blanket $36", "Bath & Body Works Candles 40% off"]:
        assert not mk(t).is_clothing, t


def test_summary_extras_do_not_overstack():
    it = mk("Old Navy 50% Off Early Black Friday + Extra 30% Off",
            "Old Navy takes 50% off, plus an extra 30% off, and cardmembers get an extra 20% off.")
    assert it.pct_off == 65


def test_final_price_not_stacked_with_codes():
    it = mk("Banana Republic Sale: Up to 40% off + extra 20% off",
            "The men's Signature Suit Jacket is $150, down from $450.")
    assert it.pct_off == 67


def test_camel_drop_parsing():
    it = mk("BOSS VE-500 Vocal Performer - down 9.93% ($41.73) to $378.49 from $420.22",
            source="camelcamelcamel Top Drops")
    assert it.price == 378.49 and it.pct_off == 10 and it.saved == 41.73 and not it.is_clothing


def test_unknown_brand_penalty():
    known = mk("Levi's Trucker Jacket $40 (reg $98)")
    generic = mk("Zorvexa Trucker Jacket $40 (reg $98)")
    assert generic.score < known.score and "Lesser-known brand" in generic.warnings


def test_giveaway_dropped():
    raw = [Item(title="Target Black Friday Giveaway: win a gift card", link="https://x", source="T", kind="deal")]
    assert scoring.process(raw) == []


def test_handle_ranking():
    assert shopify._handle_score("black-friday-sale", 2026) > shopify._handle_score("bfcm-accessories", 2026)
    assert shopify._handle_score("2024-holiday-sale", 2026) < 20
    assert shopify._handle_score("wholesale", 2026) < 0


def test_promo_filters():
    assert shopify.PROMO_BAD.search("Get 20% off your first order when you sign up")
    assert shopify.PROMO_BAD.search("Shop by Markdown 30% off 40% off 50% off")
    assert not shopify.PROMO_BAD.search("BLACK FRIDAY: 40% Off Everything")


def test_history_new_and_price_drop():
    import datetime
    import history
    from models import NOW
    h = {"items": {}, "rakuten": {}, "promos": {}, "runs": []}
    a = Item(title="A", link="https://a", source="s", kind="deal", price=10)
    history.apply(h, [a])
    assert not a.is_new  # the baseline run never marks NEW
    old = (NOW - datetime.timedelta(hours=3)).isoformat()
    h["runs"] = [old]
    h["items"]["https://a"]["first"] = old
    a2 = Item(title="A", link="https://a", source="s", kind="deal", price=8)
    b = Item(title="B", link="https://b", source="s", kind="deal", price=5)
    history.apply(h, [a2, b])
    assert not a2.is_new and "price_drop" in a2.flags and b.is_new


def test_gender_detection():
    import gender as G
    assert G.detect("Women’s Birkenstock Sandals $42") == ["Women's"]          # curly apostrophe
    assert G.detect("Alo Yoga: Unisex Throwback Sock") == ["Everyone"]
    assert G.detect("Men's & Women's Fleece Jackets 40% off") == ["Everyone"]
    assert G.detect("The Silky Flutter Sleeve Dress", brands=["Summersalt"]) == ["Women's"]
    assert G.detect("Cashmere Turtleneck", brands=["Todd Snyder"]) == ["Men's"]
    assert G.detect("Girls' Puffer Jacket $20") == ["Kids"]
    assert G.detect("Eddie Bauer Black Friday Deals: 50% off", has_garment=False) == ["Everyone"]
    assert G.detect("Oxford Shirt", tags="Mens Tops") == ["Men's"]
    assert G.detect("Oxford Shirt") == []
    # structured retailer tags win; "color-family:BLUE" is not "family" = unisex (Faherty, 2026-11-18)
    assert G.detect("Coastline Knit Shirt", brands=["Faherty"],
                    tags="Men's Button Ups color family BLUE division Mens gender Men") == ["Men's"]
    assert G.detect("Tee", tags="color family BLUE") == []
    assert G.detect("Tee", tags="gender Men gender Women") == ["Everyone"]
    assert G.detect("Tee", tags="department Unisex") == ["Everyone"]


def test_promo_tidy():
    assert shopify._tidy("Shop All Black Friday Sale NEW Shop Represent Black Friday Sale Now Live - Up to 70% Off") \
        .startswith("Black Friday Sale")
    assert shopify._tidy("BLACK FRIDAY: 40% Off Everything* BLACK FRIDAY: 40% Off Everything* Shop Women") == \
        "BLACK FRIDAY: 40% Off Everything"


def test_gender_on_scored_items():
    assert mk("Women’s Snow Boots Only $31.84 (Regularly $90)").gender == ["Women's"]
    assert "Men's" in mk("Adidas men's hyperboost shoes - $59.50 (reg $170)").gender


def test_promo_codes():
    import codes
    assert codes.extract('At Nike, use promo code "EARLYBF" to get these') == ["EARLYBF"]
    assert codes.extract('Apply coupon code "Fluxbigsale" at checkout') == ["Fluxbigsale"]
    assert codes.extract("35% Off Everything Code: EARLY Copied!") == ["EARLY"]
    assert codes.extract("w/ code BFCM26 + free shipping") == ["BFCM26"]
    for prose in ["no code needed", "zip code 90210", "Promo code required at checkout", "CODE NEEDED"]:
        assert codes.extract(prose) == [], prose
    assert mk('Nike Jordan Session Shoes $45', 'use promo code "EARLYBF" to get them').codes == ["EARLYBF"]


def test_banner_code_belongs_to_its_promo():
    untuckit = ('<div class="bar"><div class="slide"><p>Black Friday Early Access | 35% Off Everything</p>'
                '<span>Code: <b>EARLY</b> Copied!</span></div></div>')
    assert shopify.promo_from_html(untuckit)[3] == "EARLY"
    madden = ('<div class="bar"><div class="slide"><p>50% off Black Friday Specials: New drops every day.</p></div>'
              '<div class="slide"><p>Black Friday Preview: 40% off select styles with code EARLY.</p></div></div>')
    snippet, pct, _, code = shopify.promo_from_html(madden)
    assert pct == 50 and code == ""  # the code belongs to the 40% slide, not the 50% one


def test_fake_sale_detector():
    import datetime
    import history
    from models import NOW
    old = (NOW - datetime.timedelta(days=3)).isoformat()
    h = {"items": {"shop.com:jacket": {"first": old, "last": old, "price": 60.0, "min": 60.0, "pct": 40,
                                       "orig": 100.0, "series": [[old, 60.0]]}},
         "promos": {}, "runs": [old]}
    it = Item(title="Brand: Jacket", link="https://shop.com/products/jacket", source="Brand store: X", kind="deal",
              price=72.0, orig_price=180.0, pct_off=60, history_key="shop.com:jacket")
    it.flags.append("retailer_verified")
    history.apply(h, [it])
    assert "orig_raised" in it.flags and "was_cheaper" in it.flags
    assert any("Original price raised $100 → $180" in w for w in it.warnings)
    assert it.price_note.startswith("Tracked since")
    # the same price movement on a deal-site headline (not retailer data) is not judged
    h2 = {"items": {"sd:1": dict(h["items"]["shop.com:jacket"])}, "promos": {}, "runs": [old]}
    feed = Item(title="Jacket $72", link="https://slickdeals.net/f/1-x", source="Slickdeals", kind="deal",
                price=72.0, orig_price=180.0, thread_id="1")
    history.apply(h2, [feed])
    assert "orig_raised" not in feed.flags and "was_cheaper" not in feed.flags
    # a pack-size switch is not inflation: Swiftwick's Pursuit Crew read $22 one run and $110 (multi-pack) the next
    h3 = {"items": {"swiftwick.com:pursuit": {"first": old, "last": old, "price": 13.2, "min": 13.2, "pct": 40,
                                              "orig": 22.0, "series": [[old, 13.2]]}}, "promos": {}, "runs": [old]}
    sw = Item(title="Swiftwick: Pursuit Crew", link="https://swiftwick.com/products/pursuit", source="Brand store: Swiftwick",
              kind="deal", price=66.0, orig_price=110.0, pct_off=40, history_key="swiftwick.com:pursuit")
    sw.flags.append("retailer_verified")
    history.apply(h3, [sw])
    assert "orig_raised" not in sw.flags and "was_cheaper" not in sw.flags


def test_fake_sale_lowers_score():
    a = mk("Brand: Wool Coat $72 (reg $180)")
    b = mk("Brand: Wool Coat $72 (reg $180)")
    b.flags += ["orig_raised", "was_cheaper"]
    b.reasons, b.warnings = [], []
    scoring.score_deal(b)
    assert b.score < a.score


def test_stack_matching():
    import stacks
    st = {"macys": {"name": "Macy's", "cash": [{"portal": "Rakuten", "rate": "10%", "pct": 10.0}]},
          "saksfifthavenue": {"name": "Saks"},
          "saksoff5th": {"name": "Saks OFF 5TH"}, "nordstrom": {"name": "Nordstrom", "offers": [{"label": "Amex Offer"}]}}
    assert stacks.match(st, ["Macy's"]) == "macys"
    assert stacks.match(st, ["Nordstrom"]) == "nordstrom"
    assert stacks.match(st, ["Saks"]) == ""          # ambiguous between two Saks stores: no badge
    assert stacks.match(st, ["Amazon"]) == ""
    it = Item(title="Macy's: Coat 50% off", link="x", source="T", kind="deal", store="Macy's")
    stacks.apply(st, [it], [])
    assert it.stack == "macys" and it.stack_pts > 0
    assert "Stacks with Rakuten 10% cash back" in it.reasons


def test_stack_cash_back_from_both_portals():
    # Card Scout's cards.json portals[]: one row per store with each portal's rate; the best rate leads
    import json
    import stacks
    rk = lambda rate, pct, slug: {"rate": rate, "pct": pct, "url": f"https://www.rakuten.com/shop/{slug}", "elevated": False}
    bf = lambda rate, pct, slug: {"rate": rate, "pct": pct, "url": f"https://www.befrugal.com/store/{slug}/", "elevated": pct > 10}
    cards = {"portals": [
        {"store": "Old Navy", "query": "Old Navy", "rakuten": rk("2%", 2.0, "oldnavy"), "befrugal": bf("12%", 12.0, "oldnavy")},
        {"store": "Macy's", "query": "Macy's", "rakuten": rk("6%", 6.0, "macys"), "befrugal": bf("6%", 6.0, "macys")},
        {"store": "Gap", "query": "Gap", "befrugal": bf("8%", 8.0, "gap")},                  # only one portal has it
        {"store": "adidas", "query": "adidas", "rakuten": rk("Up to 10%", 10.0, "adidas"), "befrugal": bf("10%", 10.0, "adidas")},
        {"store": "Zara", "query": "Zara", "rakuten": rk("None", 0.0, "zara"), "befrugal": bf("None", 0.0, "zara")},
    ], "rakuten": [{"store": "Old Navy", "rate": "2%", "pct": 2.0, "url": "u"}], "news": []}
    real = stacks.fetch
    try:
        stacks.fetch = lambda url, retries=0: json.dumps(cards).encode()
        st, status = stacks.load("https://example.com/card-scout/")
        assert status["ok"] and "zara" not in st  # no cash back anywhere: no entry
        assert [(c["portal"], c["rate"], c["elev"]) for c in st["oldnavy"]["cash"]] == [("BeFrugal", "12%", True), ("Rakuten", "2%", False)]
        assert [c["portal"] for c in st["macys"]["cash"]] == ["Rakuten", "BeFrugal"]  # a tie keeps Rakuten first
        assert [c["portal"] for c in st["gap"]["cash"]] == ["BeFrugal"]
        assert [c["portal"] for c in st["adidas"]["cash"]] == ["BeFrugal", "Rakuten"]  # flat 10% beats "Up to 10%"
        it = Item(title="Old Navy: Puffer $25", link="x", source="T", kind="deal", store="Old Navy")
        stacks.apply(st, [it], [])
        assert it.stack_pts == 4.0 and "Stacks with BeFrugal 12% cash back" in it.reasons
        # an older cards.json without portals[] still gives the Rakuten rate
        stacks.fetch = lambda url, retries=0: json.dumps({"rakuten": cards["rakuten"], "news": []}).encode()
        st, _ = stacks.load("https://example.com/card-scout/")
        assert st["oldnavy"]["cash"] == [{"portal": "Rakuten", "rate": "2%", "pct": 2.0, "url": "u", "elev": False}]
    finally:
        stacks.fetch = real


def test_strip_tracking():
    import deal_scout
    assert deal_scout.strip_tracking("https://slickdeals.net/f/1-x?utm_source=rss&utm_medium=RSS2") == "https://slickdeals.net/f/1-x"
    assert deal_scout.strip_tracking("https://www.dealnews.com/x.html?iref=rss-c206") == "https://www.dealnews.com/x.html"
    assert deal_scout.strip_tracking("https://shop.com/p?color=red&utm_x=1") == "https://shop.com/p?color=red"


def test_ambiguous_store_names_not_matched_in_headlines():
    # "price cuts" is not the brand Cuts, a bed frame isn't FRAME denim, Mother's Day isn't MOTHER
    for t in ['Price cuts on 65" TVs $299', "Wooden bed frame queen $150", "Mother's Day jewelry gift $20",
              "Soul at Scale: Noah on automation"]:
        it = mk(t)
        assert not it.is_clothing and not it.brands, t
    assert mk("TOMS Alpargata Shoes $25").is_clothing  # case-sensitive TOMS still counts


def test_home_goods_from_apparel_brands_are_not_clothing():
    def store_item(title, store):
        it = Item(title=f"{store}: {title}", link="x/" + title, source=f"Brand store: {store}", kind="deal")
        it.brands = [store]
        scoring.classify(it)
        return it
    assert store_item("The Ellie Nap Dress", "Hill House Home").is_clothing
    assert not store_item("Linen Duvet Cover", "Hill House Home").is_clothing
    assert not store_item("CozyChic Throw", "Barefoot Dreams").is_clothing


def test_kids_brand_audience():
    import gender as G
    assert G.detect("Baby Zip Footie", brands=["Primary"]) == ["Kids"]
    assert G.detect("The Emma Flat", brands=["Sarah Flint"]) == ["Women's"]
    # a kids' brand's dress or romper is a child's, not a woman's (Tea Collection, Little Sleepies, 2026-11-23)
    assert G.detect("Ruffle Shoulder Ballet Dress", brands=["Tea Collection"], tags="Girls Dresses") == ["Kids"]
    assert G.detect("Pointelle Leggings", brands=["Tea Collection"], tags="Baby") == ["Kids"]
    assert G.detect("Disney Simba's Safari Bubble Romper", brands=["Little Sleepies"]) == ["Kids"]
    # ...but their adult pieces are not
    assert G.detect("Pink Twinkling Trees Women's Pajama Pants", brands=["Little Sleepies"]) == ["Women's"]
    assert G.detect("Wildwood Floral Sleep Shirt", brands=["Little Sleepies"],
                    tags="Women's Sleep Shirt age adult ss gender Women") == ["Women's"]
    assert G.detect("Adult Pajama Top", brands=["Tea Collection"], tags="Adult Sleep") == ["Everyone"]
    # a roundup naming a kids' brand and a women's brand is not forced to Kids
    assert G.detect("Carter's and Summersalt dresses 40% off", brands=["Carter's", "Summersalt"]) == ["Women's"]
    it = Item(title="Tea Collection: Print Mix Twirl Dress", link="x/twirl", source="Brand store: Tea Collection",
              kind="deal", store="Tea Collection")
    it.brands = ["Tea Collection"]
    scoring.classify(it)
    assert it.gender == ["Kids"] and it.is_clothing


def store_item(title, store):
    it = Item(title=f"{store}: {title}", link="x/" + title, source=f"Brand store: {store}", kind="deal", store=store)
    it.brands = [store]
    scoring.classify(it)
    return it


def test_false_positive_words_are_whole_words():
    # "cruise", "paint", "quilt", "flight" hid real clothing from brand stores (2026-11-23)
    for title, store in [("Women's Canvas Cruiser Slip On - Blizzard", "Allbirds"),
                         ("Mackinaw Wool Caped Cruiser Jacket - Brick Plaid", "Filson"),
                         ("The Men's Cruiser Loafer - Husk", "Rothy's"),
                         ("The All Dressed Up Mock Neck Dress - Painted Floral in Slate", "Summersalt"),
                         ("Terrace Skirt Set in Magenta Painterly Gingham", "Lake Pajamas"),
                         ("Corbet Quilted Hoodie", "Marine Layer"),
                         ("Voltage Quilted Vest - Vetiver", "Howler Brothers"),
                         ("Chrome Flight Hoodie - Stained Black", "Represent")]:
        it = store_item(title, store)
        assert it.is_clothing and it.category == "Clothing & Shoes", title
    for t in ["Cat & Jack Kids' Fleece Pajama Sets $8", "Old Navy 40% Off Your Entire Purchase: Sweaters & Jeans",
              "Women's Holiday Party Attire: Dresses from $15"]:
        assert mk(t).is_clothing, t
    # the words still catch what they were for
    for title, store in [("Linen Quilt - Natural", "Hill House Home"), ("Flightweight Packing Cube Set", "Ministry of Supply"),
                         ("Desk Chic Phone Stand - Silver", "Fashion Nova")]:
        assert not store_item(title, store).is_clothing, title
    for t in ["AOKOWN Waterproof Dog Hoodie Raincoat w/ Leash Hole $5.59", "Carnival Cruise Deals: Hoodie Included"]:
        assert not mk(t).is_clothing, t


def test_garment_tag_fallback():
    # items with no garment tag vanished when the page filtered by garment type (417 on 2026-11-23)
    cases = [("The Way-High Skinny Jean | Ash", "Everlane", "Bottoms"),
             ("The ’90s Cheeky® Jean | Vintage Blue", "Everlane", "Bottoms"),
             ("Didion Drape Top - Printed Washable Silk", "M.M.LaFleur", "Tops"),
             ("CloudKnit Short Sleeve", "Outdoor Voices", "Tops"),
             ("ASTER SHORT", "Robert Graham", "Bottoms"),
             ("Lime Icing Summer Bikini Top", "Montce", "Swimwear"),
             ("Malika One Piece Floral Doodle Noir", "Solid & Striped", "Swimwear"),
             ("Stretch Swim Trunk (Clearance)", "Bearbottom", "Swimwear"),
             ("Apollo Trunk 4\"", "Tommy John", "Basics & Underwear"),
             ("Women's Slip On | Black", "Thousand Fell", "Footwear"),
             ("The Belle Bow - Lime Gingham", "Hill House Home", "Accessories"),
             ("The Draper Pleated Pant in Buttersmooth", "Everlane", "Bottoms"),
             ("Heavyweight Crew Sock 6-Pack", "Duckworth", "Basics & Underwear"),
             ("Global Tek Crew - Short Sleeve", "Topo Designs", "Tops"),  # "Topo" is the store, not a top
             ("The Essential Long Sleeve Coverall", "Wildfang", "Dresses & Sets"),
             ("Men's London - Naval Academy/Harbor Mist", "Kizik", "Footwear"),  # one-garment store, model name
             ("SHELTER WOMENS CREW", "Stance", "Basics & Underwear")]
    for title, store, tag in cases:
        assert store_item(title, store).clothing_tags == [tag], (title, store_item(title, store).clothing_tags)
    # ambiguous words never make something clothing, and storewide sales stay untagged
    for t in ["Top 10 Black Friday TV Deals", "Samsung Short Throw Projector $499", "Fish Tank Starter Kit $40"]:
        it = mk(t)
        assert not it.is_clothing and not it.clothing_tags, t
    for store, promo in [("Hill House Home", "Up to 75% Off Everything"),
                         ("Sarah Flint", "Happening Now: The Black Friday Sale, up to 80% off sitewide"),
                         ("Montce", "BLACK FRIDAY: Up to 80% off swim, tops and bottoms")]:
        it = Item(title=f"{store} sitewide: {promo}", link="x/" + store, source=f"Brand store: {store}", kind="deal",
                  store=store)  # the shape shopify.py gives storewide promos
        it.brands = [store]
        scoring.classify(it)
        assert it.is_clothing and it.clothing_tags == [], (store, it.clothing_tags)
    # a headline roundup is not a garment (local build, 2026-11-25)
    assert mk("Walmart Black Friday Top 100 Fashion Deals: Up to 80% off + free shipping w/ $35").clothing_tags == []
    assert mk("Top-Rated Women's Fashion Finds Under $20").clothing_tags == []
    assert mk("Nike Men's Lunar Force 1 Winterized Duckboots (2 Colors) $127.50").clothing_tags == ["Footwear"]
    # "bikini" alone is not clothing in a headline (a bikini trimmer is a razor)
    assert not mk("Panasonic Bikini Trimmer $15").is_clothing
    assert not mk("100-Piece RoseArt Kodak Premium Puppy Socks Jigsaw Puzzle $2.99").is_clothing
    assert store_item("PUZZLE CREAM", "Steve Madden").is_clothing  # a shoe named Puzzle
    assert mk("Cole Haan Men's Go-to Plain Toe Oxford (British Tan) $60").clothing_tags == ["Footwear"]
    assert store_item("The Jack in Burgundy Oxford", "Taylor Stitch").clothing_tags != ["Footwear"]  # a shirt


def test_not_on_sale_collection_rejected():
    assert shopify._handle_score("not-on-sale", 2026) < 0
    assert shopify._handle_score("black-friday-2026", 2026) > shopify._handle_score("bfcm-decor", 2026)


def test_off_season_collections_lose_to_black_friday():
    # Oliver Cabell's scan picked "july-sale" in November over "30-off-mens-bfcm" (2026-11-25)
    nov = {h: shopify._handle_score(h, 2026, 11) for h in
           ["30-off-mens-bfcm", "july-sale", "labor-day-sale-2026", "mens-memorial-sale-10-off", "summer-sale"]}
    assert nov["30-off-mens-bfcm"] > 20
    assert all(nov[h] < 20 for h in ["july-sale", "labor-day-sale-2026", "mens-memorial-sale-10-off", "summer-sale"]), nov
    assert shopify._handle_score("summer-sale", 2026, 7) > 20  # in season it's the sale
    # collections whose names say "not on sale" (Free Fly, Ridge Merino probe, 2026-11-25)
    for h in ["non-markdown-products-with-compare-at-price", "all-products-minus-sale-items"]:
        assert shopify._handle_score(h, 2026, 11) < 0, h


def test_store_name_is_not_the_product():
    # "Kickee Pants: Knot Headband" was tagged Bottoms, "Monday Swimwear: Cayman Necklace" Swimwear (2026-11-25)
    assert store_item("Knot Headband in Tamarin", "Kickee Pants").clothing_tags == ["Accessories"]
    assert store_item("Cayman Necklace - Silver", "Monday Swimwear").clothing_tags == ["Accessories"]
    assert store_item("Print Twist Nightgown in Navy Dragonfly", "Kickee Pants").clothing_tags != ["Bottoms"]
    it = Item(title="Kickee Pants sitewide: 30% off everything", link="x/kp", source="Brand store: Kickee Pants",
              kind="deal", store="Kickee Pants")
    scoring.classify(it)
    assert it.clothing_tags == []
    # a dress sock is a sock
    assert store_item("MENS ALL OVER BUNNY DRESS SOCK - MO2200022", "Psycho Bunny").clothing_tags == ["Basics & Underwear"]
    assert "Footwear" in mk("Cole Haan Men's Dress Shoes $60").clothing_tags
    assert mk("Cole Haan Men's Dress Shoes $60").clothing_tags == ["Footwear"]
    # ski bibs are pants, baby bibs aren't clothing; a blanket-stripe shirt is a shirt
    assert store_item("M Steibis Bib", "Obermeyer").clothing_tags == ["Bottoms"]
    assert not store_item("Magnetic Bib 3-Pack - re-loved", "Magnetic Me").is_clothing
    assert not store_item("Bamboo Swaddle - Moonlight", "Posh Peanut").is_clothing
    assert store_item("Leather Crib Shoes", "Posh Peanut").is_clothing
    assert store_item("Altered Threads Overshirt - Multi Blanket Stripe", "Brixton").is_clothing
    assert not store_item("Sherpa Throw Blanket", "Barefoot Dreams").is_clothing
    # model names at one-garment stores, hats, bags (2026-11-25)
    assert store_item("THE LUNA", "Joe's Jeans").clothing_tags == ["Bottoms"]
    assert store_item("MORRISON", "Clae").clothing_tags == ["Footwear"]
    assert store_item("Seager x WSL Trestles Pro Snapback Blue", "Seager").clothing_tags == ["Accessories"]
    assert store_item("Goldmine Boardshort Duck Camo", "Seager").clothing_tags == ["Swimwear"]
    assert store_item("Ion Weekender", "Mack Weldon").clothing_tags == ["Accessories"]
    assert not store_item("Large Leather Belted Duffle", "Fear of God").is_clothing
    assert store_item("Wool Duffle Coat - Camel", "Todd Snyder").is_clothing


def test_shopify_titles_lose_markup():
    p = {"title": "Hawaiian <span> Red Tiger </span>", "handle": "h", "product_type": "Shirts", "tags": [],
         "variants": [{"price": "50.00", "compare_at_price": "100.00", "available": True}]}
    assert shopify._product_item("Freenote Cloth", "freenotecloth.com", p).title == "Freenote Cloth: Hawaiian Red Tiger"


def test_end_dates_from_deal_text():
    import ends
    from datetime import datetime
    posted = datetime(2026, 11, 26, 17, 0, tzinfo=ends.ET)  # Thanksgiving afternoon

    def day(title, summary=""):
        d = ends.find_end(title, posted, summary)
        return d.astimezone(ends.ET).strftime("%m/%d") if d else None
    assert day("L.L.Bean 15% Off Cyber Deal Sale - Ends 12/1 $33.14") == "12/01"
    assert day("Gap 50% to 60% OFF Sitewide ends November 27 at 11:59 PM Pacific") == "11/27"
    assert day("Sale", "price is valid through December 20, 2026") == "12/20"
    assert day("Target Deals of the Day 11/22-11/27") == "11/27"
    assert day("Stio: Up To 30% Off | Holiday Sale 11/23 - 11/30") == "11/30"
    assert day("Church's Texas Chicken 8 pc for $4.99 11/30 Only") == "11/30"
    assert day("Fanatics Daily Deals", "Today only, Fanatics is taking 50% off") == "11/26"
    assert day("Laura Geller Sale", "Through 4:59 pm ET today, November 26th, head to Laura Geller") == "11/26"
    assert day("tentree: Cyber Monday Ends Dec 1: Up to 60% off Sitewide") == "12/01"
    assert day("Voormi: Black Friday / Ends Cyber Monday 50% Off Puffy Jackets") == "11/30"
    assert day("Nike sale ends Sunday") == "11/29"
    # a title's date beats the summary's (daily-deal threads list earlier deals and their dates)
    assert day("Target Deals of the Day 11/22-11/27", "40% Off Sweatshirts for All Expires Nov 22") == "11/27"
    # a stated date beats relative words ("free shipping ends today" in a Nov 29 sale)
    assert day("Under Armour Hoodies", "Through November 29th, score hoodies. Free shipping ends today") == "11/29"
    # not end dates
    for t in ["You don't need to wait until Black Friday to save 40%", "Up to 60% Off Hoodies + Last Day for FREE Shipping",
              "Order by 12/20 for Christmas delivery", "FS Live 11/26 1AM CT: Bissell vacuum", "Decor 3-5 piece set $20",
              "Nike 1/4 Zip Pullover $25", "Sizes 8-10 boys jeans", "Use by 1/31 for 20% off"]:
        assert day(t) is None, t


def test_ended_deals_are_removed_and_ends_kept():
    from datetime import timedelta
    from models import NOW
    old = Item(title="Today Only Ann Taylor 50% Off Everything", link="x/ann", source="Slickdeals: ann taylor",
               kind="deal", published=(NOW - timedelta(days=3)).isoformat(), age_days=3)
    live = Item(title="Women's Puffer Jacket $40 - ends in 2 days", link="x/puffer", source="Slickdeals: puffer",
                kind="deal", published=NOW.isoformat())
    dn = Item(title="Columbia Fleece Jacket $25", link="x/dn", source="DealNews Coats", kind="deal",
              published=NOW.isoformat(), expires=(NOW + timedelta(hours=20)).strftime("%a, %d %b %Y %H:%M:%S +0000"))
    filler = Item(title="Rubbermaid 44-Piece Food Storage Set $20", link="x/rb", source="DealNews", kind="deal",
                  published=NOW.isoformat(), expires=(NOW + timedelta(days=90)).isoformat())  # DealNews's default
    kept = scoring.process([old, live, dn, filler])
    assert old not in kept and live in kept and dn in kept
    assert filler in kept and filler.expires == ""
    assert live.expires and dn.expires.endswith("+00:00")  # stored as UTC ISO for the page
    scoring.score_all(kept)
    assert "ending" in dn.flags  # ends within 36 hours


def test_passed_dates_on_live_pages_and_signup_deadlines():
    # owner, 2026-12-10: "drop anything where the stated date has passed". Gym pages and brand banners are read now,
    # so a date that has passed must come back (it used to be ignored and the stale offer stayed up).
    import ends
    from datetime import datetime, timezone
    dec10 = datetime(2026, 12, 10, 15, tzinfo=timezone.utc)
    jan5 = datetime(2027, 1, 5, 15, tzinfo=timezone.utc)

    def seen(text, when):
        d = ends.find_end_seen(text, when)
        return d.astimezone(ends.ET).strftime("%Y-%m-%d") if d else None
    for when in (dec10, jan5):  # in January, November's banner is last year's
        assert seen("Join the JCC Health Club or Pool by November 30 and save $180", when) == "2026-11-30"
        assert seen("25% OFF YOUR FAVORITES CYBER MONDAY IS ENDING SOON", when) == "2026-11-30"
        assert seen("Holiday Sale ends 12/31", when) == "2026-12-31"
    assert seen("Holiday Sale ends 1/5", dec10) == "2027-01-05"  # still ahead
    assert seen("Black Friday Sale Ends Sunday", dec10) == "2026-12-13"  # a weekday counts forward
    assert seen("Black Friday Membership Deals: Up to 25% Off", dec10) is None  # no stated end
    # feed posts: a sign-up deadline is an end, a shipping cutoff is not; "is ending soon" is that day's end
    nov26 = datetime(2026, 11, 26, 17, tzinfo=ends.ET)
    day = lambda t, posted=nov26: (lambda d: d.astimezone(ends.ET).strftime("%m/%d") if d else None)(ends.find_end(t, posted))
    assert day("Priceline 40% Off Hotel + Flight - Book by December 2, 2026 or Until Sold Out") == "12/02"
    assert day("Order by 12/20 for Christmas delivery") is None
    assert day("Cyber Monday Ending Soon: 50% off", datetime(2026, 11, 30, 15, tzinfo=timezone.utc)) == "11/30"


def test_expired_titles_removed_and_false_alarms_kept():
    # Slickdeals' "(Expired)" titles (2026-12-10). The old catch also hit "Red Dead Redemption", "the Dead of Winter"
    # and "Until Sold Out" and sank them by 40 points.
    from models import NOW
    gone = Item(title="(Expired) Apple - 11-inch iPad Air M4 chip Wi-Fi 128GB - Starlight $599.00", link="x/ipad",
                source="Slickdeals: doorbuster", kind="deal", published=NOW.isoformat())
    game = Item(title="Red Dead Redemption PS5 $14.99", link="x/rdr", source="Slickdeals: ps5", kind="deal",
                published=NOW.isoformat())
    dropped = []
    kept = scoring.process([gone, game], dropped)
    assert kept == [game] and dropped == [(gone, "expired", "")]
    for t in ["[Dead] Nike Dunk Low $60", "Expired: Gap 50% off", "This deal has expired - Levi's 501 $30"]:
        assert scoring.EXPIRED.search(t), t
    for t in ["Red Dead Redemption PS5 $14.99", "Shell Jewelry in the Dead of Winter", "Deadpool Funko $5",
              "Expires 12/31: Uniqlo fleece $20"]:
        assert not scoring.EXPIRED.search(t), t
    assert "May be sold out" not in mk("Red Dead Redemption PS5 $14.99").warnings
    assert "May be sold out" not in mk("Priceline 40% Off Hotel Packages - Book by Dec 2 or Until Sold Out").warnings
    assert "May be sold out" in mk("Nike Dunk Low Panda $60 - Sold Out").warnings


def test_stale_brand_banner_is_not_a_live_promo():
    import shopify
    from datetime import datetime, timezone
    real = shopify.NOW
    try:
        shopify.NOW = datetime(2026, 12, 10, 3, 0, tzinfo=timezone.utc)
        promo, pct, up_to, code, ends_, ended = shopify.split_ended_promo(
            "25% OFF YOUR FAVORITES CYBER MONDAY IS ENDING SOON", 25, False, "CYBER25")
        assert (promo, pct, code, ends_) == ("", 0, "", "")
        assert ended == {"text": "25% OFF YOUR FAVORITES CYBER MONDAY IS ENDING SOON", "ends": "2026-12-01T04:59",
                         "pct": 25, "code": "CYBER25"}
        live = shopify.split_ended_promo("Holiday Sale 30% off ends 12/24", 30, False, "")
        assert live[0] == "Holiday Sale 30% off ends 12/24" and live[4] == "2026-12-25T04:59" and live[5] is None
        assert shopify.split_ended_promo("40% off everything", 40, True, "")[4:] == ("", None)  # no stated end
    finally:
        shopify.NOW = real


def _page_item(title, link, **kw):
    return {"title": title, "link": link, "kind": kw.pop("kind", "deal"), "store": kw.pop("store", "Gap"),
            "price": kw.pop("price", 20.0), "age_days": 0.5, "is_new": True, **kw}


def test_archive_records_each_deal_once_with_why_it_left():
    # owner, 2026-12-10: "We can archive the deals to use as benchmarks"
    import archive
    from history import key_for
    sd = lambda tid, title: Item(title=title, link=f"https://slickdeals.net/f/{tid}-x", source="Slickdeals Frontpage",
                                 kind="deal", thread_id=str(tid))
    stays, ended, offp = sd(1, "Gap Hoodie $20"), sd(2, "Today Only: J.Crew 50% off"), sd(3, "Old Navy Tee $5")
    prev = {"generated": "2026-12-10T03:00:00+00:00", "items": [
        _page_item("Gap Hoodie $20", stays.link, hk="sd:1"),
        _page_item("Today Only: J.Crew 50% off", ended.link, hk="sd:2", store="J.Crew"),
        _page_item("Old Navy Tee $5", offp.link, hk="sd:3", store="Old Navy"),
        _page_item("Levi's 501 $30", "https://slickdeals.net/f/4-x", hk="sd:4", store="Levi's",
                   expires="2026-12-09T04:59"),                                       # its end date passed
        _page_item("Patagonia Fleece $60", "https://slickdeals.net/f/5-x", hk="sd:5", store="Patagonia"),
        _page_item("Best coat sales right now", "https://example.com/roundup", kind="article"),
    ]}
    hist = {"items": {"sd:5": {"first": "2026-11-20T00:00:00+00:00", "last": "x", "price": 60.0, "min": 55.0,
                               "series": [["2026-11-20T00:00:00+00:00", 55.0], ["2026-12-01T00:00:00+00:00", 60.0]]}}}
    recs = archive.departures(prev, items=[stays, offp], keep=[stays], dropped=[(ended, "ended", "2026-12-10T04:59")],
                              hist=hist)
    by = {r["title"]: r for r in recs}
    assert set(by) == {"Today Only: J.Crew 50% off", "Old Navy Tee $5", "Levi's 501 $30", "Patagonia Fleece $60"}
    assert by["Today Only: J.Crew 50% off"]["reason"] == "ended" and by["Today Only: J.Crew 50% off"]["ended"] == "2026-12-10T04:59"
    assert by["Old Navy Tee $5"]["reason"] == "off_page"  # still listed, ranked off the page
    assert by["Levi's 501 $30"]["reason"] == "ended"
    pat = by["Patagonia Fleece $60"]
    assert pat["reason"] == "delisted" and pat["min_price"] == 55.0 and len(pat["price_series"]) == 2
    assert pat["last_seen"] == "2026-12-10T03:00" and pat["key"] == "sd:5" and pat["store"] == "Patagonia"
    assert "is_new" not in pat and "age_days" not in pat and "hk" not in pat
    # a page published before "hk" existed is matched by link
    old = {"generated": "2026-12-10T03:00:00+00:00", "items": [_page_item("Gap Hoodie $20", stays.link + "?utm_source=rss")]}
    assert archive.departures(old, [stays], [stays], [], {}) == []
    assert archive.departures(None, [stays], [stays], [], {}) == []  # previous page unreadable: nothing archived
    assert key_for(stays) == "sd:1"
    # on that older page, the price history is still found from the link (Slickdeals thread, brand-store product)
    old = {"generated": "2026-12-10T03:00:00+00:00", "items": [
        _page_item("Patagonia Fleece $60", "https://slickdeals.net/f/5-patagonia-fleece"),
        _page_item("Filson Mackinaw Cruiser", "https://filson.com/products/mackinaw-cruiser", source="Brand store: Filson")]}
    hist["items"]["filson.com:mackinaw-cruiser"] = {"min": 280.0, "series": []}
    recs = archive.departures(old, [], [], [], hist)
    assert [(r["key"], r["min_price"]) for r in recs] == [("sd:5", 55.0), ("filson.com:mackinaw-cruiser", 280.0)]
    # ...and a retitled Slickdeals thread (new slug, same id) still on the page is not archived
    retitled = {"generated": "2026-12-10T03:00:00+00:00",
                "items": [_page_item("Gap Hoodie (Size M) $20", "https://slickdeals.net/f/1-gap-hoodie-size-m")]}
    assert archive.departures(retitled, [stays], [stays], [], {}) == []


def test_archive_brand_promos_once():
    import archive
    import history
    hist = {"items": {}, "runs": ["2026-12-09T00:00:00+00:00"],
            "promos": {"a.com": {"text": "30% off sitewide", "first": "2026-11-20T00:00:00+00:00"},
                       "b.com": {"text": "Black Friday 40% off", "first": "2026-11-25T00:00:00+00:00"},
                       "c.com": {"text": "25% off", "first": "2026-11-26T00:00:00+00:00"}}}
    s = lambda dom, promo="", **kw: {"store": dom.split(".")[0].upper(), "domain": dom, "url": f"https://{dom}/",
                                     "promo": promo, "scanned": 40, **kw}
    run1 = [s("a.com", "Holiday 40% off"),                                                        # replaced
            s("b.com", promo_ended={"text": "Black Friday 40% off ends 11/30", "ends": "2026-12-01T04:59", "pct": 40}),
            s("c.com")]                                                                           # banner came down
    # the previous page showed a.com's promo; c.com's banner had already come down before it (first archive run)
    prev = {"generated": "2026-12-09T00:00:00+00:00", "items": [],
            "brand_sales": [{"domain": "a.com", "promo": "30% off sitewide"}, {"domain": "c.com", "promo": ""}]}
    recs = archive.promos(hist, run1, prev)
    history.apply_promos(hist, run1)
    got = {(r["domain"], r["reason"], r["text"]) for r in recs}
    assert got == {("a.com", "replaced", "30% off sitewide"), ("b.com", "replaced", "Black Friday 40% off"),
                   ("b.com", "ended", "Black Friday 40% off ends 11/30"), ("c.com", "removed", "25% off")}
    by = {(r["domain"], r["reason"]): r for r in recs}
    assert by[("a.com", "replaced")]["first_seen"] == "2026-11-20T00:00"
    assert by[("a.com", "replaced")]["last_seen"] == "2026-12-09T00:00"  # on the previous page
    assert "last_seen" not in by[("c.com", "removed")]  # not on it: when it came down is unknown
    # the next run sees the same pages: nothing new to archive
    hist["runs"].append("2026-12-10T00:00:00+00:00")
    run2 = [s("a.com", "Holiday 40% off"),
            s("b.com", promo_ended={"text": "Black Friday 40% off ends 11/30", "ends": "2026-12-01T04:59", "pct": 40}),
            s("c.com")]
    assert archive.promos(hist, run2) == []
    # c.com's banner comes back unchanged: not archived, and not NEW (it keeps its first-seen time)
    run3 = [s("c.com", "25% off")]
    assert archive.promos(hist, run3) == []
    history.apply_promos(hist, run3)
    assert hist["promos"]["c.com"]["first"] == "2026-11-26T00:00:00+00:00" and not run3[0]["promo_new"]


def test_first_seen_from_history():
    import history
    hist = {"items": {}, "promos": {}, "runs": ["2026-11-18T17:30:00+00:00"]}
    a = Item(title="Jacket", link="x/a", source="Brand store: Filson", kind="deal", history_key="filson.com:a")
    history.apply(hist, [a])
    assert a.first_seen and hist["items"]["filson.com:a"]["first"] == a.first_seen
    hist["items"]["filson.com:a"]["first"] = "2026-11-20T05:00:00+00:00"
    b = Item(title="Jacket", link="x/a", source="Brand store: Filson", kind="deal", history_key="filson.com:a")
    history.apply(hist, [b])
    assert b.first_seen == "2026-11-20T05:00:00+00:00"


def test_watching_list():
    # owner's picks (config.WATCH, 2026-11-26): Air Force 1s and Nintendo Switch (Switch 2 only until 2026-12-22)
    assert mk("Nike Men's Air Force 1 '07 Shoes (White) $75 + Free Shipping").watch == ["Air Force 1"]
    assert mk("Nike AF1 Low Women's Sneakers $68").watch == ["Air Force 1"]
    assert mk("Mario Kart World (Nintendo Switch 2) $60").watch == ["Nintendo Switch"]
    assert mk("Costco Members: 256GB Nintendo Switch 2 Console + Mario Kart World Bundle $400").watch == ["Nintendo Switch"]
    for t in ["Leviton Decora Light Switch 2-Pack $9", "TP-Link 8-Port Gigabit Network Switch 2 Pack $30",
              "Air Force One (4K Blu-ray) $10"]:
        assert mk(t).watch == [], t
    # Detroit teams and team-gear store sales (2026-11-26)
    assert mk("Nike Men's Detroit Lions Amon-Ra St. Brown Game Jersey $90").watch == ["Detroit gear"]
    assert mk("New Era Detroit Tigers 59FIFTY Fitted Hat $25").watch == ["Detroit gear"]
    assert mk("Red Wings NHL Reverse Retro Hoodie $45").watch == ["Detroit gear"]
    for t in ["LSU Tigers Football Hoodie $30", "Penn State Nittany Lions Tee $15", "Detroit Axle Front Brake Kit $60",
              "Red Wing Heritage Iron Ranger Boots $250", "Engine Pistons Set for Honda $80"]:
        assert "Detroit gear" not in mk(t).watch, t
    fan = mk("Fanatics Black Friday NFL Jerseys Sale: Up to Extra 60% off + shipping varies")
    assert fan.watch == ["Team gear sales"] and fan.is_clothing
    assert mk("Fanatics - $100 Gift Card [Digital] at BestBuy $85").watch == []
    # brand stores: Detroit items at team-gear stores, every item at Detroit stores, team-gear stores' promos
    assert store_item("Detroit Tigers Clean Up", "47 Brand").watch == ["Detroit gear"]
    assert store_item("Chicago Cubs Clean Up", "47 Brand").watch == []
    assert store_item("DCFC Home Jersey", "Detroit City FC").watch == ["Detroit gear"]
    assert store_item("47 Brand Oversized DETROIT Crew- Maroon", "Detroit City FC").watch == ["Detroit gear"]
    promo = Item(title="47 Brand sitewide: 30% off everything", link="x/47", source="Brand store: 47 Brand",
                 kind="deal", store="47 Brand", flags=["sitewide_promo"])
    promo.brands = ["47 Brand"]
    scoring.classify(promo)
    assert promo.watch == ["Team gear sales"]
    # second-level filters on the Watching tab (config.WATCH_SUB)
    assert store_item("DETROIT TIGERS '47 HITCH", "47 Brand").watch_tags == ["Tigers"]
    assert store_item("DCFC Patch Hat- Black", "Detroit City FC").watch_tags == ["Detroit City FC"]
    assert store_item("Ink Detroit Retro Cloverleaf T-Shirt", "Ink Detroit").watch_tags == ["Other Detroit"]
    assert mk("Costco Members: 256GB Nintendo Switch 2 Console + Mario Kart World Bundle $400").watch_tags == ["Switch 2 consoles"]
    assert mk("$92.99: Samsung P9 Express microSDXC 512GB for Nintendo Switch 2 at Amazon").watch_tags == ["Accessories & amiibo"]
    assert mk("Donkey Kong Bananza (Nintendo Switch 2 Digital) - $30 @ Walmart").watch_tags == ["Games & other"]
    assert mk("Fanatics MLB Black Friday Sale: Up to Extra 60% off").watch_tags == ["MLB"]
    assert promo.watch_tags == ["Store-wide"]
    assert mk("Nike Men's Air Force 1 '07 Shoes $75").watch_tags == []  # no sub-filters (the gender switch covers it)
    # watched deals always make the page, even a low-scoring non-clothing one
    def item(n, source, store, score, watch=()):
        it = Item(title=f"{store} {n}", link=f"x/{store}/{n}", source=source, kind="deal", store=store)
        it.score, it.watch = score, list(watch)
        return it
    deals = [item(n, "Slickdeals: tv", "Amazon", 100 - n * 0.01) for n in range(500)]
    low = item(0, "Slickdeals: switch 2", "Walmart", 3, ["Nintendo Switch"])
    page = scoring.pick_for_page(deals + [low], max_deals=100, feed_slots=60, per_store=4)
    assert low in page and len(page) == 100


def test_page_slots_keep_feed_deals():
    # 205 brand stores' markdowns outscored everything and pushed feed and non-clothing deals off the page (2026-11-25)
    def item(n, source, store, score):
        it = Item(title=f"{store} item {n}", link=f"x/{store}/{n}", source=source, kind="deal", store=store)
        it.score = score
        return it
    stores = [item(n, f"Brand store: S{s}", f"S{s}", 150 - n) for s in range(50) for n in range(20)]  # 1,000 items
    feed = [item(n, "Slickdeals: tv", "Amazon", 60 - n * 0.01) for n in range(500)]
    page = scoring.pick_for_page(stores + feed, max_deals=600, feed_slots=300, per_store=4)
    per = {}
    for i in page:
        if i.source.startswith("Brand store"):
            per[i.store] = per.get(i.store, 0) + 1
    assert len(page) == 600 and max(per.values()) <= 4
    assert sum(1 for i in page if not i.source.startswith("Brand store")) == 400  # 300 reserved + 100 left by stores
    # with few feed deals, the stores get the room
    page = scoring.pick_for_page(stores + feed[:50], max_deals=600, feed_slots=300, per_store=20)
    assert len(page) == 600 and sum(1 for i in page if not i.source.startswith("Brand store")) == 50


def test_ordinary_words_are_not_brands():
    # brand names that are ordinary words, from the 2026-11-25 searches and stores
    for t in ["Guess Who? Classic Board Game $9", "Champion Spark Plugs 4-Pack $12",
              "Jeep Wrangler All-Weather Floor Mats $80", "Loft Bed with Desk and Storage $199",
              "Dr Pepper 12-Pack $5", "Orvis Clearwater Fly Rod $199"]:
        assert not mk(t).is_clothing, t
    for t in ["Champion Men's Reverse Weave Hoodie $25", "Wrangler Men's Relaxed Fit Jeans $13",
              "GUESS Women's Puffer Jacket $60", "LOFT 50% off everything", "Orvis Men's Flannel Shirt $40"]:
        assert mk(t).is_clothing, t


def test_baseline_lookup():
    assert BR.baseline_for(["Patagonia"]) == 10
    assert BR.baseline_for([], "Old Navy") == 50
    assert BR.baseline_for([]) == BR.DEFAULT_BASELINE


def test_ordinary_word_brands_need_context():
    # all seen on the live Clothing tab 2026-11-18
    for t in ["[SnS, AC] $11.61 | 4-Pk 80-Count Lysol Disinfecting Wipes (Lavender + Mango) at Amazon",
              "GOOLOO 12V 4500A Portable Car Battery Jump Starter (up to 10L Gas or 8L Diesel) w/ Quick Charge $50",
              "BougeRV 5KW All-in-One Portable Diesel Parking Heater w/ APP Control & Timer $139",
              "$49.47 Keurig K-Express Essentials Single-Serve K-Cup Pod Coffee Maker",
              "[Resale] $403.63 | Breville BES870XL Barista Express Espresso Machine",
              "Today only: PNY's Switch 2-compatible 890MB/s Express microSD card starts at just $30"]:
        it = mk(t)
        assert not it.is_clothing and not ({"Diesel", "Mango", "Express"} & set(it.brands)), t
    # the brands still count when the deal is about them
    assert "Express" in mk("Express: Extra 50% Off Clearance + Free Shipping").brands
    assert mk("Mango Black Friday Sale: 30% off everything").is_clothing
    d = mk("Diesel Men's Larkee Straight Jeans $49 (reg $128)")
    assert d.is_clothing and "Diesel" in d.brands


def test_garment_words_in_other_senses():
    for t in ["CINCOM Heat & Compression Leg Massager CM-102A (Red) $64.99 + Free Shipping",
              "[Prime] NDYIN N80 Portable Wireless Bluetooth Thermal Printer $27.92 + Free Shipping",
              "[AC] $297.99 | Meta Quest 3S 128GB | VR Headset — Golf+ Included — Tee Off in VR at Amazon",
              "Calterm UV Black 100 Pack 7 in. Nylon Cable Tie - down 47.36% ($3.14) to $3.49 from $6.63",
              "Rechargeable Laser Tag Set 4 Pack, No Vest Needed, Kids Adults Game $90",
              "$1.99 | The Blade Itself by Joe Abercrombie (Kindle ebook)"]:
        assert not mk(t).is_clothing, t
    for t in ["Under Armour Men's HeatGear Compression T-Shirt $20", "Men's Heated Puffer Vest w/ Battery Pack $35.99",
              "Smartwool Men's Classic Thermal Merino Base Layer Crew $60 (reg $100)"]:
        assert mk(t).is_clothing, t


def test_slickdeals_store_names():
    from feeds import sd_store
    slug = lambda s: f'<a href="https://slickdeals.net/click?trd=x" data-store-slug="{s}">x</a>'
    assert sd_store(slug("amazon"), "ShuYang US via Amazon [amazon.com] has for Prime Members: ...") == "Amazon"
    assert sd_store(slug("dicks-sporting-goods"), "Dick's Sporting Goods [dickssportinggoods.com] has ...") == \
        "Dick's Sporting Goods"
    assert sd_store(slug("macys"), "Macy's has select ...") == "Macy's"
    assert sd_store(slug("nike-store"), "Nike [nike.com] has ...") == "Nike"
    assert sd_store(slug("finish-line"), "Finishline.com has ...") == "Finish Line"
    assert sd_store(slug("nordstrom-rack"), "Nordstrom Rack has ...") == "Nordstrom Rack"
    assert sd_store(slug("jos-a-bank"), "Jos. A. Bank [josbank.com] has ...") == "Jos. A. Bank"  # description's spelling
    assert sd_store(slug("kemimoto"), "") == "Kemimoto"
    assert sd_store("", "Best Buy has the HP OmniBook X Flip 14 inch laptop") == "Best Buy"
    assert sd_store("", "Woot! has ...") == "Woot"
    assert sd_store("", "Black Friday has arrived early") == ""
    assert sd_store("", "Use promocode SNL3LS64 at checkout") == ""
    # Slickdeals files Gap Inc.'s sister stores under "gap" / "gap-factory" (2026-11-30)
    assert sd_store(slug("gap"), "", "50% to 60% Off Everything: Old Navy Cyber Monday Sale") == "Old Navy"
    assert sd_store(slug("gap"), "Old Navy [oldnavy.gap.com] has ...") == "Old Navy"
    assert sd_store(slug("gap"), "", "Banana Republic ( Not Factory) Cyber Event 40% Off") == "Banana Republic"
    assert sd_store(slug("gap-factory"), "", "Banana republic factory 85% off with stackable codes") == \
        "Banana Republic Factory"
    assert sd_store(slug("gap"), "Gap [gap.com] has 50% off ...", "Gap Cyber Monday: 50% Off") == "Gap"
    assert sd_store(slug("gap-factory"), "", "60% Off or More: Gap Factory Cyber Monday Sale") == "Gap Factory"


def test_store_from_gap_subdomains():
    from feeds import store_from_link
    assert store_from_link("https://oldnavy.gap.com/browse/product.do?pid=1") == "Old Navy"
    assert store_from_link("https://bananarepublic.gap.com/x") == "Banana Republic"
    assert store_from_link("https://bananarepublicfactory.gapfactory.com/x") == "Banana Republic Factory"
    assert store_from_link("https://www.gapfactory.com/x") == "Gap Factory"
    assert store_from_link("https://www.gap.com/x") == "Gap"


def test_gym_equipment_is_not_clothing():
    for t in ["Reebok Heavy Duty Flat Bench – 600 lb Capacity, $37.84 @Walmart",
              "Nike Adjustable Bench $199", "Under Armour Pull-Up Bar $25"]:
        assert not mk(t).is_clothing, t
    for t in ["Bench Men's Puffer Jacket $40", "Pilates Reformer Grip Socks 4-Pack $12",
              "Peloton Spin Bike Shoes $90"]:
        assert mk(t).is_clothing, t


def test_slickdeals_store_from_feed():
    from feeds import parse_feed
    xml = ('<?xml version="1.0"?><rss xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel><item>'
           '<title>Nike Air Max 95 $109.99</title><link>https://slickdeals.net/f/20330001-nike-air-max-95</link>'
           '<description><![CDATA[Foot Locker [footlocker.com] has Nike Men\'s Air Max 95 for $109.99.]]></description>'
           '<content:encoded><![CDATA[<div>Thumb Score: +12 </div><a href="https://slickdeals.net/click?trd=Foot%20Locker" '
           'data-store-slug="foot-locker">Foot Locker</a>]]></content:encoded>'
           '<pubDate>Thu, 19 Nov 2026 02:47:19 +0000</pubDate></item></channel></rss>').encode()
    it = parse_feed(xml, "Slickdeals Frontpage", "deal", 10)[0]
    assert it.store == "Foot Locker" and it.votes == 12 and it.thread_id == "20330001"


def test_store_name_cleanup():
    assert scoring.tidy_store("Woot! An Amazon Company") == "Woot"
    assert scoring.tidy_store("Best Buy Locations") == "Best Buy"
    assert scoring.tidy_store("Newegg ahead of Black Friday") == "Newegg"
    assert scoring.tidy_store("adidas") == "adidas" and scoring.tidy_store("Bed Bath and Beyond") == "Bed Bath and Beyond"
    assert mk("Men's Macrolux Heavy Puffer Jacket (3 Colors) $24.99 at 32 Degrees").store == "32 Degrees"
    # the words before "[amazon.com]" aren't always the store
    assert mk("Arc'teryx Beta SV Jacket Women's $568.01", "Color: Black, Small [amazon.com] has it").store == "Amazon"
    # Hip2Save "on Amazon" / "on Macys.com"; spelling variants fold together
    assert mk("Cozy Washable Slippers Only $9.34 on Amazon (Reg. $26)").store == "Amazon"
    assert mk("Electric Towel Warmer Just $44.99 Shipped on Macys.com (Reg. $149)").store == "Macy's"
    assert mk("Jacket $40 on Sale for Members").store == ""
    assert scoring.tidy_store("Joes New Balance Outlet") == scoring.tidy_store("Joe's New Balance Outlet")


def test_brand_display_names_and_baseline_reason():
    assert mk("Levi's 501 Jeans $30 (reg $70)").brands == ["Levi's"]  # str.title() gave "Levi'S"
    assert scoring.brand_title("j.crew") == "J.Crew" and scoring.brand_title("h&m") == "H&M"
    assert scoring.brand_title("rei") == "REI" and scoring.brand_title("dick's sporting goods") == "Dick's Sporting Goods"
    # the no-name baseline isn't Amazon's usual sale
    it = mk("ZITY Men's Plaid Flannel Hoodie Shirt Jacket $14.99 (reg $29.99)", store="Amazon")
    assert not any("Amazon's usual" in r for r in it.reasons) and it.pct_off == 50
    assert any("Old Navy's usual" in r for r in mk("Old Navy Puffer Jacket 80% off").reasons)


def test_department_store_does_not_make_items_unisex():
    import gender as G
    assert G.detect("Charter Club Cashmere Sweater $40", store="Macy's") == []
    assert G.detect("Macy's Black Friday Sale: 50% off", store="Macy's", has_garment=False) == ["Everyone"]
    # a brand that sells to everyone is weaker than a description naming one audience
    assert G.detect("Nike Air Max 95 $109.99", "Foot Locker has the Nike Men's Air Max 95", brands=["Nike"]) == ["Men's"]
    assert G.detect("Nike Air Max 95 $109.99", brands=["Nike"]) == ["Everyone"]


def test_promo_menus_ranges_and_nav():
    menu = ('<ul class="filters"><li><a>20% Off Sale 30% Off Sale 40% Off Sale 50% Off Sale 60% Off Sale '
            '70% Off Sale</a></li></ul>')
    assert shopify.promo_from_html(menu)[1] == 0  # a filter menu is not a 70% sale (Faithfull, 2026-11-18)
    tiered = '<div class="bar"><p>Black Friday: 30% off $100, 40% off $200, 50% off $300</p></div>'
    assert shopify.promo_from_html(tiered)[1] == 50
    snippet, pct, up_to, _ = shopify.promo_from_html('<div class="bar"><p>70-80% Off Items Online Warehouse Sale</p></div>')
    assert pct == 80 and up_to
    assert shopify._tidy("UP TO 80% OFF Our biggest Black Friday ever No code needed. SHOP: ALL SWIM SHOP: APPAREL") == \
        "UP TO 80% OFF Our biggest Black Friday ever No code needed"
    assert shopify._tidy("BLACK FRIDAY 30% OFF SITEWIDE Early holiday shopping starts now. SHOP WINTER ARRIVALS") == \
        "BLACK FRIDAY 30% OFF SITEWIDE Early holiday shopping starts now"


def test_gym_offers_from_gym_sites():
    # gyms.py reads the offer line off each gym's own page (2026-11-26; real page snippets)
    import gyms
    puregym = ('<div style="color:#ff5350"> Black Friday Sale | 50% off first two full months + $0 join fee | Selected '
               'gyms | Use code SAVEHALF | Hurry, ends soon</div><nav>Find a gym Join</nav>')
    assert gyms.offer_from_html(puregym).startswith("Black Friday Sale | 50% off first two full months + $0 join fee")
    equinox = ('<section class="hero"><h1>Black Friday Early Access</h1><h1>Black Friday Early Access</h1><p>Unlock $0 '
               'initiation and $200 towards your fitness journey when you join. Offer ends soon</p><a>Join Now</a></section>')
    assert gyms.offer_from_html(equinox) == ("Black Friday Early Access: Unlock $0 initiation and $200 towards your fitness "
                                             "journey when you join. Offer ends soon")
    # Equinox's Black Friday offer changed overnight to "rest of the year on us" (2026-11-27)
    eq2 = ('<h1>Black Friday: Rest of the year on us</h1><p>Join today and get the rest of the year on us. '
           'Offer ends Black Friday.</p>')
    assert "rest of the year on us" in gyms.offer_from_html(eq2, "Equinox")
    # headings that run into the offer get a colon (2026-11-27)
    assert gyms.tidy("Black Friday Special Buy 10 Classes, Get 10 Free") == "Black Friday Special: Buy 10 Classes, Get 10 Free"
    assert gyms.tidy("BLACK FRIDAY SALE For a limited time, get 50% off your first month + $0 initiation!") == \
        "Black Friday sale: For a limited time, get 50% off your first month + $0 initiation!"
    assert gyms.tidy("LIMITED TIME OFFER Black Friday Sale: 50% off your first month") == \
        "Limited time offer. Black Friday Sale: 50% off your first month"
    shouting = '<div class="bar"><span>BLACK FRIDAY SAVINGS ARE HERE! GET STARTED FOR $1 DOWN.</span></div>'
    assert gyms.offer_from_html(shouting) == "Black Friday savings are here! Get started for $1 down."
    # banner image alt text: the offer, not the photo description that follows it
    alt = ('<img alt="Black Friday BOGO Deal: Buy 1 year and get year 2 dues free on KeepFit+ memberships. A confident '
           'woman stands in a 24 Hour Fitness gym, framed by gold Black Friday ribbons." src="x.jpg">')
    assert gyms.offer_from_html(alt) == "Black Friday BOGO Deal: Buy 1 year and get year 2 dues free on KeepFit+ memberships."
    # the page's own summary beats a long FAQ answer; the gym's name is dropped from it
    solid = ('<head><meta property="og:title" content="Black Friday Membership Deals: Up to 25% Off | [solidcore]"></head>'
             '<p>Our Black Friday memberships have the promotion built in - you receive 1-2 additional classes for the '
             'first 6/12 months, and 15% off with a 6-month commitment / 25% off with a 12-month commitment.</p>')
    assert gyms.offer_from_html(solid, "[solidcore]") == "Black Friday Membership Deals: Up to 25% Off"
    # not offers: an occasion with no terms, terms with no occasion, a newsletter pitch, a commented-out banner
    for html in ['<div>Black Friday Sale Gift Joy Shop Now</div>', '<div>Join today: 50% off your first month</div>',
                 '<div>Black Friday: subscribe to our newsletter for 10% off</div>',
                 '<!-- <a>CLICK HERE FOR BLACK FRIDAY: 50% OFF!</a> --><p>Welcome</p>']:
        assert gyms.offer_from_html(html) == "", html


def test_gym_deals_watch_and_filters():
    import gyms
    from datetime import datetime, timezone
    g = {"name": "JCC Manhattan", "urls": ["https://mmjccm.org/fall"], "nyc": "Upper West Side (334 Amsterdam Ave)",
         "courts": "two courts"}
    offer = "Don't miss this limited time offer. Join the JCC Health Club or Pool by November 30 and save $180 with no initiation!"
    real_now = gyms.NOW
    try:  # the page is read "now": pin the clock (this test failed every build from Dec 2, once Nov 30 had passed)
        gyms.NOW = datetime(2026, 11, 25, 17, 0, tzinfo=timezone.utc)
        it = gyms.gym_item(g, "https://mmjccm.org/fall", offer)
        assert it.expires.startswith("2026-12-01T04:59")  # "join ... by November 30"
        # read after Nov 30, the stated end has passed: the offer is removed as ended (owner, 2026-12-10)
        gyms.NOW = datetime(2026, 12, 9, 15, 0, tzinfo=timezone.utc)
        stale = gyms.gym_item(g, "https://mmjccm.org/fall", offer)
        assert stale.expires.startswith("2026-12-01T04:59")
        dropped = []
        assert scoring.process([stale], dropped) == [] and dropped == [(stale, "ended", stale.expires)]
    finally:
        gyms.NOW = real_now
    scoring.classify(it)
    scoring.score_deal(it)
    assert it.watch == ["Gym deals"]
    assert set(it.watch_tags) == {"NYC", "Basketball courts"}
    assert "Membership required" not in it.warnings  # the membership is the deal, not a catch
    assert "Basketball: two courts" in it.where
    scoring.extract_pricing(it)
    assert it.price is None and it.category == "Outdoor & Fitness"  # "save $180" is not a price
    harbor = gyms.gym_item({"name": "Harbor Fitness", "urls": [], "nyc": "Brooklyn"}, "https://x/",
                           "Registration fee $149.00 75% off registration fee $37.00 to join. Sale ends Monday November 30")
    scoring.classify(harbor)
    scoring.extract_pricing(harbor)
    assert harbor.pct_off is None  # 75% off a fee, not the membership: no bare % badge
    assert "Lesser-known brand" not in it.warnings and it.brands == ["JCC Manhattan"]
    far = gyms.gym_item({"name": "24 Hour Fitness", "urls": [], "nyc": "", "courts": "most clubs"}, "https://x/",
                        "Black Friday BOGO Deal")
    scoring.classify(far)
    assert far.watch_tags == ["Basketball courts"] and far.where.startswith("No NYC")
    other = gyms.gym_item({"name": "Club Pilates", "urls": [], "nyc": ""}, "https://x/", "Black Friday Special: 30% Off")
    scoring.classify(other)
    assert other.watch_tags == ["Other gyms"]  # no NYC location, no courts
    # deal-site posts: memberships (Gym deals) and equipment (Home gym gear, its own item since 2026-11-27)
    pf = mk("Planet Fitness Black Friday: Join for $0 Down + $15/Month at participating NYC gyms")
    assert pf.watch == ["Gym deals"] and pf.watch_tags == ["NYC"]
    assert "Membership required" not in pf.warnings
    assert pf.price is None  # "$0 Down" is not a price
    assert mk("24 Hour Fitness Black Friday Buy 1 Year Get 2nd Year Free").watch_tags == ["Basketball courts"]
    db = mk("[Sam's Club] NordicTrack Select-A-Weight Adjustable Dumbbell Set (55 lb Pair) $229.98")
    assert db.watch == ["Home gym gear"] and db.watch_tags == ["Weights & racks"] and db.category == "Outdoor & Fitness"
    assert db.price == 229.98  # equipment keeps its price; only membership terms are not prices
    assert mk("Mikolo M11 Smith Machine Home Gym, 2200 lbs Power Rack $659.99").watch_tags == ["Weights & racks"]
    assert mk("Merach 350lbs 10% Auto Incline Walking Pad Treadmill $149.99").watch_tags == ["Cardio"]
    for t in ["Nike Men's Air Jordan MVP 92 Shoes (White/Black/Gym Red) $65.23", "SwissGear 36L Travel & Gym Duffle Bag $19",
              "Smart Watch with 24 Hour Fitness Tracking, Heart Rate $22", "Whoop Black Friday: $60 off memberships",
              "Barbell Apparel Athletic Fit Jeans 40% off"]:
        assert not {"Gym deals", "Home gym gear"} & set(mk(t).watch), t
    assert mk("Costway Core Fitness Abdominal Trainer Crunch Exercise Bench $52").watch == ["Home gym gear"]  # not Crunch
    # other watched things keep one sub-filter each (first match)
    assert mk("Nintendo Switch 2 Console Bundle with Carrying Case $449").watch_tags == ["Switch 2 consoles"]


def test_broad_watch_cannot_crowd_out_others():
    # 666 jacket deals took every guaranteed slot: Detroit gear fell from 84 to 2, Gym deals vanished (2026-11-27)
    import config as C
    def item(n, score, watch):
        it = Item(title=f"x{n}", link=f"x/{n}", source="Slickdeals: x", kind="deal", store=f"S{n}")
        it.score, it.watch = score, [watch]
        return it
    jackets = [item(n, 200 - n * 0.01, "Jackets & coats") for n in range(700)]
    gyms = [item(1000 + n, 5, "Gym deals") for n in range(13)]
    filler = [Item(title=f"f{n}", link=f"f/{n}", source="Slickdeals: tv", kind="deal", store="Amazon") for n in range(3000)]
    for n, f in enumerate(filler):
        f.score = 100 - n * 0.001
    page = scoring.pick_for_page(jackets + gyms + filler, max_deals=2400, feed_slots=1300, per_store=8)
    assert all(g in page for g in gyms)  # every gym deal kept despite its low score
    assert sum("Jackets & coats" in i.watch for i in page) >= C.MAX_WATCHED_PER_LABEL
    # brand stores keep extra items only for narrow watched things (Detroit caps), not for jackets
    import shopify
    assert len(shopify.WATCH_RES) == len(C.WATCH) - len(C.WATCH_BROAD)


def test_watched_overflow_competes_for_slots():
    # past config.MAX_WATCHED, watched deals compete for ordinary slots instead of vanishing
    import config as C
    def item(n, score, watch=()):
        it = Item(title=f"w{n}", link=f"x/{n}", source="Slickdeals: gym", kind="deal", store=f"S{n}")
        it.score, it.watch = score, list(watch)
        return it
    watched = [item(n, 50 - n * 0.01, ["Gym deals"]) for n in range(C.MAX_WATCHED + 20)]
    page = scoring.pick_for_page(watched, max_deals=C.MAX_WATCHED + 100, feed_slots=200, per_store=4)
    assert len(page) == C.MAX_WATCHED + 20


def test_dotted_end_dates():
    import datetime
    import ends
    posted = datetime.datetime(2026, 11, 26, 15, tzinfo=datetime.timezone.utc)
    assert ends.find_end("25% off your first 12 months of All Access. Ends 11.30.", posted).day == 1  # Nov 30 ET
    for t in ["Prices end at $11.30 each", "Valid through 11.30% APR", "Ends 19.99"]:
        assert ends.find_end(t, posted) is None, t


def test_jackets_and_coats_watch():
    # owner: "can you highlight jacket deals?" (2026-11-27): a Watching item with its own filters
    def tags(t, store=None):
        it = store_item(t, store) if store else mk(t)
        return it.watch, it.watch_tags
    assert tags("Repleto Down Jacket - Men's", "Cotopaxi") == (["Jackets & coats"], ["Puffers & down"])
    assert tags("Women's Aspire 3L Rain Jacket - Plus", "Outdoor Research") == (["Jackets & coats"], ["Rain & shells"])
    assert tags("Liza Trucker Jacket", "Hudson Jeans") == (["Jackets & coats"], ["Leather & denim"])
    assert tags("Double Weave Wool Double Breasted Lapelless Coat", "Fear of God") == (["Jackets & coats"], ["Wool & dress coats"])
    assert tags("The Empower Double Breasted Blazer", "Wildfang") == (["Jackets & coats"], ["Blazers & sport coats"])
    assert tags("Adidas Men's Puffer Jacket Only $29.99 Shipped (Reg. $120)")[0] == ["Jackets & coats"]
    # not a jacket: a blazer dress, a vest, a life jacket or a coat rack
    assert tags("The Kenne Shirt Jacket in Canyon Cotton Wool Crepe", "Taylor Stitch")[1] == ["Other jackets"]
    assert tags("Grey Striped Wool Collarless Sport Jacket", "Fear of God")[1] == ["Blazers & sport coats"]
    for t, s in [("Nyla Blazer Dress", "Rebecca Minkoff"), ("Fuego Max Down Vest - Men's", "Cotopaxi"),
                 ("Single-Breasted Blazer Mini Dress in Black", "Oh Polly")]:
        assert "Jackets & coats" not in store_item(t, s).watch, t
    for t in ["Onyx Adult Universal Life Jacket $19.99", "Wall-Mounted Coat Rack with 5 Hooks $15"]:
        assert "Jackets & coats" not in mk(t).watch, t


def test_gym_equipment_is_not_clothing():
    # "CAP Rubber Coated Hex Dumbbell" was clothing with an Accessories tag ("cap" read as a hat), 2026-11-27
    d = mk("CAP Rubber Coated Hex Dumbbell Singles, 10-120 lbs, $11.29 - $186.99 at Amazon $23.26")
    assert not d.is_clothing and d.clothing_tags == [] and d.watch == ["Home gym gear"]
    assert not store_item("Barbell Squat Pad - Black", "Gymreapers").is_clothing
    assert store_item("Oversized Pump Cover Hoodie", "Gymreapers").is_clothing
    assert mk("New Era Detroit Lions 9FIFTY Snapback Cap $25").is_clothing
    assert mk("Barbell Apparel Athletic Fit Jeans 40% off").is_clothing


def test_sneaker_models_are_footwear():
    # sneaker-shop titles name the model, not the garment (DTLR, 2026-11-27)
    assert store_item("Nike Air Force 1 Low LV8 Edge", "DTLR").clothing_tags == ["Footwear"]
    assert store_item("Steve Madden Pryce Grade-School", "DTLR").clothing_tags == ["Footwear"]
    assert store_item("Javi Elevate Toddler", "DTLR").clothing_tags == ["Footwear"]
    assert store_item("Jordan Retro 4 Tee", "DTLR").clothing_tags == ["Tops"]  # a garment word still wins


def test_january_collections_beat_black_friday_leftovers():
    # in January a leftover "black-friday" collection must lose to the winter sales
    assert shopify._handle_score("winter-sale", 2027, 1) > shopify._handle_score("black-friday", 2027, 1)
    assert shopify._handle_score("boxing-day-sale", 2027, 1) > shopify._handle_score("bfcm-sale", 2027, 1)
    assert shopify._handle_score("black-friday", 2026, 11) > shopify._handle_score("winter-sale", 2026, 11)
    assert shopify._handle_score("cyber-monday", 2026, 12) > shopify._handle_score("winter-sale", 2026, 12)


def test_headline_price_skips_minimums_and_discounts():
    # 72 live headlines read a shipping minimum or a "$X off" as the price (2026-11-27)
    for t in ["Levi's Black Friday Deals at Macy's: 40% to 75% off + free shipping w/ $39",
              "Old Navy Black Friday Sale: 50% Off Everything + Free Shipping on $50+",
              "Over $50 Off Meta Adventurer AI Glasses + Free Shipping on Amazon",
              "Kohls Pop Up Stackable $20 off $100 coupon", "7-Eleven/Speedway/Stripes, 11/26/26, $20 off $30+",
              "Duluth Trading Company Buy a $100+ E-Gift Card, Get $25 Bonus GC + 30% Off Everything"]:
        assert scoring.headline_price(t) is None, t
    for t, p in [("Keurig K-Classic Coffee Maker + $15 Kohl's Cash $64.79 + Free Shipping", 64.79),
                 ("Nike One Backpack (Lt Violet Ore) $36.73 + Free Shipping on $49", 36.73),
                 ("Crocs Dylan Clog 45% Off $29.99", 29.99), ("Walmart Clearance Slippers for Family $3.12+", 3.12),
                 ("Reebok 10lb Olympic Cast Iron Weight Plate $9.97+tax. Walmart free shipping after $35", 9.97),
                 ("Woot! Spend $100, Get $20 Off: DeLonghi Rivelia Espresso Machine $840 & More", 840.0),
                 ("$1,299.99: MacBook Air M5 13\" at Amazon", 1299.99)]:
        assert scoring.headline_price(t) == p, t
    assert mk("Over $50 Off Meta Adventurer AI Glasses + Free Shipping on Amazon").price is None


def test_possessive_names():
    # "54 pts deeper than Levi's's usual ~30% sale" (live, 2026-11-27)
    assert scoring.possessive("Levi's") == "Levi's" and scoring.possessive("Macy’s") == "Macy’s"
    assert scoring.possessive("Allbirds") == "Allbirds'" and scoring.possessive("Nike") == "Nike's"


def test_brand_card_picks_carry_fake_sale_warning():
    # Janji's half-zip was $64 on Nov 19 and $76.80 on Nov 26: a top pick on its brand card with no note
    import history
    it = Item(title="Janji: M's Rover Merino Half-Zip", link="https://janji.com/products/ms-rover-merino-half-zip",
              source="Brand store: Janji", kind="deal", flags=["retailer_verified", "was_cheaper"],
              warnings=["Was $64 on Nov 19, cheaper than now"])
    s = {"top": [{"title": "M's Rover Merino Half-Zip", "pct": 40, "link": it.link},
                 {"title": "Atlas Pant", "pct": 30, "link": "https://janji.com/products/atlas"}]}
    history.flag_brand_picks([it], [s])
    assert s["top"][0]["title"] == "Atlas Pant" and s["top"][1]["warn"] == "Was $64 on Nov 19, cheaper than now"


def test_articles_capped_per_source():
    import deal_scout
    arts = [Item(title=f"a{n}", link=f"x/{n}", source="Lifehacker" if n < 50 else f"S{n % 7}", kind="article")
            for n in range(200)]
    picked = deal_scout.pick_articles(arts, n=120, per_source=20)
    assert len(picked) == 120 and sum(a.source == "Lifehacker" for a in picked) == 20


def test_resale_items_are_not_markdowns():
    # used items priced against the new price (Outerknown "...-resale" showed as 88% off, 2026-11-26)
    def product(handle, title="Iconoclast High Rise Skinny - Outerworn", tags=()):
        return {"title": title, "handle": handle, "product_type": "Jeans", "tags": list(tags),
                "variants": [{"available": True, "price": "30.00", "compare_at_price": "248.00"}]}
    assert shopify._product_item("Outerknown", "outerknown.com", product("iconoclast-high-rise-skinny-93xd6xofbt-resale")) is None
    assert shopify._product_item("Patagonia", "x.com", product("fleece", "Worn Wear Retro-X Fleece")) is None
    assert shopify._product_item("X", "x.com", product("jacket", "Down Jacket", tags=["pre-owned"])) is None
    assert shopify._product_item("Outerknown", "outerknown.com", product("iconoclast-high-rise-skinny")) is not None


def test_store_from_headline_start():
    # Hip2Save / TechBargains / 9to5Toys headlines name the store first (141 deals had no store, 2026-11-26)
    assert mk("Kohl's Black Friday Doorbusters | Up to 70% Off Sweaters, Boots & More", source="Hip2Save").store == "Kohl's"
    assert mk("American Eagle Black Friday Sale: 50% Off ALL Jeans", source="Hip2Save").store == "American Eagle"
    assert mk("Amazon - Nike Men's Winflo 11 Road Running Shoes $71.74").store == "Amazon"
    assert mk("Sportsmans Warehouse - Darn Tough socks BOGO $2").store == "Sportsmans Warehouse"
    assert mk("Hoka Black Friday Sale: Up to 40% off").store == "Hoka"
    # a brand before a dash is usually sold elsewhere; a brand before a product is not a store; "at X" still wins
    assert mk("Apple - AirPods Pro 3 Wireless Earbuds").store == ""
    assert mk("Nike Men's Air Max 270 Shoes (White) $70.48").store == ""
    assert mk("Nike Black Friday Deals at Macy's: Up to 70% off").store == "Macy's"
    assert mk("Kohl’s Black Friday Doorbusters | Up to 70% Off").store == "Kohl's"  # curly apostrophe
    assert mk("Woot! Daily Deals: Up to 80% Off Appliances, Bose, More", source="TechBargains").store == "Woot"
    assert mk("Bonobos 30% – 40% off most Black Friday 2026", source="Dappered").store == "Bonobos"
    assert mk("J. Crew 40% off Black Friday 2026", source="Dappered").store == "J.Crew"
    # feeds that link straight to the retailer, and TechBargains' <vendorname>
    import feeds
    assert feeds.store_from_link("https://www.amazon.com/gp/product/B0GJTFXNRX/ref=ox_sc") == "Amazon"
    assert feeds.store_from_link("https://slickdeals.net/f/123") == "" and feeds.store_from_link("") == ""
    xml = (b'<rss><channel><item><title>Apple 2nd Generation AirTag Tracker $18</title><link>https://x.example/a</link>'
           b'<vendorname>Amazon</vendorname></item></channel></rss>')
    assert feeds.parse_feed(xml, "TechBargains", "deal", 0)[0].store == "Amazon"


def test_more_classification_fixes():
    # Quince sells cookware too; watches are accessories; Peloton bottles aren't home-gym gear (2026-11-26)
    assert not mk("Today Only: Rare Black Friday Savings on Quince Ceramic Nonstick Cookware + Free Shipping").is_clothing
    w = mk("Lacoste 12.12 Men's Quartz Watch (White TR90 Case, Silicone Strap) $53.43 - Amazon")
    assert not w.is_clothing or w.clothing_tags == ["Accessories"]
    assert "Home gym gear" not in mk("24-Oz Peloton x CamelBak Podium BPA-Free Water Bottle (Black) $10.50").watch
    assert mk("Peloton Cross Training Tread Treadmill w/ 24\" HD Swivel Touchscreen $2560").watch == ["Home gym gear"]
    # Switch 2 sub-filters: accessory kits aren't console bundles; the bare console is a console
    assert mk("[Prime] $12.91* | ivoler 21-in-1 Accessories Bundle Kit for Nintendo Switch 2 w/ Carrying Case").watch_tags \
        == ["Accessories & amiibo"]
    assert mk("Nintendo Switch 2 - Black ($391.99 + S/H)").watch_tags == ["Switch 2 consoles"]
    assert mk("Nintendo Switch 2 + Mario Kart World Bundle $499.99 @Best Buy").watch_tags == ["Switch 2 consoles"]
    # "buy N, get M free" as a discount: 10 of 20 classes free is 50% off
    assert mk("Pure Barre: Black Friday Special Buy 10 Classes, Get 10 Free").pct_off == 50
    assert mk("Old Navy Socks: Buy 2, Get 1 Free").pct_off == 33


def test_lone_url_summaries_dropped():
    # 2026-12-22: a Slickdeals description that was only a forum-shortened link ended in "-undefined" and stopped the
    # page smoke test for 25 hours. A summary that is only a link says nothing; real text stays (cut at 200).
    from deal_scout import page_summary
    assert page_summary("https://www.vineyardvines.com/cat...-undefined") == ""
    assert page_summary("  www.example.com/sale  ") == ""
    assert page_summary("") == ""
    assert page_summary("Vineyard Vines has 30% off sitewide: https://www.vineyardvines.com/sale") != ""
    assert len(page_summary("x" * 500)) == 200


def test_quarantine_drops_blamed_deals():
    # scout.yml: the smoke test names the deals that break the page (--find-bad), tools/quarantine.py drops them
    # from deals.json and from the page's embedded copy, then the smoke test runs again (2026-12-22)
    import json as _json
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
    import quarantine as Q
    data = {"generated": "2026-12-22T10:00:00+00:00", "commit": "abc",
            "counts": {"total": 3, "deals": 3, "clothing": 2, "brands": 2},
            "items": [{"title": "A", "is_clothing": True}, {"title": "B </script>", "is_clothing": True}, {"title": "C"}],
            "brand_sales": [{"store": "S1"}, {"store": "S2"}]}
    new = Q.drop(data, [{"list": "items", "index": 1}, {"list": "brand_sales", "index": 0}])
    assert [x["title"] for x in new["items"]] == ["A", "C"]
    assert [x["store"] for x in new["brand_sales"]] == ["S2"]
    assert new["counts"] == {"total": 2, "deals": 2, "clothing": 1, "brands": 1, "quarantined": 2}
    assert data["counts"]["total"] == 3 and len(data["items"]) == 3          # the input is not changed
    assert list(new)[:2] == ["generated", "commit"]                          # the guards read these first
    page = "<script>\nconst X = 1;\nconst DATA = {\"old\": 1};\nrender();\n</script>"
    out = Q.page_with(page, data)
    line = out.split("\n")[2]
    assert line.startswith("const DATA = {") and line.endswith("};") and "<\\/script>" in line
    assert _json.loads(line[len("const DATA = "):-1]) == data
    assert out.endswith("\nrender();\n</script>")


def test_keeper_decides_when_to_scrape_and_when_to_give_way():
    # keeper.yml (2026-12-22): scrape hourly, never on top of a running build, and only hourly after a failure
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
    import keeper as K
    from datetime import datetime as _dt, timezone as _tz
    now = _dt(2026, 12, 22, 12, 0, tzinfo=_tz.utc)
    done = {"databaseId": 1, "status": "completed", "conclusion": "success", "createdAt": "2026-12-22T10:00:00Z"}
    assert K.decide(20, [done], now)[0] is False                                    # fresh
    assert K.decide(70, [done], now) == (True, "data is 70 min old")
    assert K.decide(None, [], now) == (True, "data unreadable")
    running = {"databaseId": 2, "status": "in_progress", "conclusion": "", "createdAt": "2026-12-22T11:58:00Z"}
    assert K.decide(70, [running, done], now)[0] is False                           # a build is already running
    failed = {"databaseId": 3, "status": "completed", "conclusion": "failure", "createdAt": "2026-12-22T11:30:00Z"}
    ok, why = K.decide(90, [failed, done], now)
    assert ok is False and "failed 30 min ago" in why                               # back off after a failure
    failed["createdAt"] = "2026-12-22T11:00:00Z"
    assert K.decide(120, [failed, done], now)[0] is True                            # ... for 50 minutes
    # two keepers: the younger gives way to an older one that has run a few minutes, never to its own parent
    older = {"databaseId": 100, "status": "in_progress", "startedAt": "2026-12-22T09:00:00Z"}
    just_started = {"databaseId": 101, "status": "in_progress", "startedAt": "2026-12-22T11:59:00Z"}
    assert K.older_keeper(200, None, [older], now) == 100
    assert K.older_keeper(200, 100, [older], now) is None                           # the parent handing over
    assert K.older_keeper(200, None, [just_started], now) is None                   # a backstop run that will stop
    assert K.older_keeper(50, None, [older], now) is None                           # the older one keeps going
    assert K.older_keeper(200, None, [dict(older, status="completed")], now) is None
    # no end date since 2026-12-23; GitHub's inactivity switch-off is undone, the owner's own switch-off is not
    assert K.END_DATE is None
    flows = [{"path": ".github/workflows/scout.yml", "state": "disabled_inactivity"},
             {"path": ".github/workflows/keeper.yml", "state": "disabled_manually"},
             {"path": ".github/workflows/probe.yml", "state": "active"}]
    assert K.reenable_inactive("o/r", flows, dry_run=True) == ["scout.yml"]


def test_switch_and_ps5_watches():
    # owner 2026-12-22: "as dialed in as possible on nintendo switch deals and ps5". Real titles from that day.
    def sub(t, label, **kw):
        it = mk(t, **kw)
        assert label in it.watch, (t, it.watch)
        return it.watch_tags
    # Switch: every Switch, not only Switch 2; Nintendo's own games even when the title doesn't say Switch
    assert sub("Nintendo Switch OLED w/ White Joy-Cons (Refurbished) $189 + Free Shipping", "Nintendo Switch") \
        == ["Switch / OLED / Lite consoles"]
    assert sub("Costco Members via Nintendo: Nintendo Switch 2 Console System $399.97", "Nintendo Switch") \
        == ["Switch 2 consoles"]
    assert sub("RDS Industries Nintendo Switch Deluxe System Case for $19 + free shipping w/ Prime", "Nintendo Switch") \
        == ["Accessories & amiibo"]
    assert sub("GuliKit TMR Switch Joysticks Replacement for LCD/OLED Joy-Con & Switch Lite $13", "Nintendo Switch") \
        == ["Accessories & amiibo"]
    assert sub("8Bitdo Lite 2 Bluetooth Gamepad for Switch, Android and Raspberry Pi (Pink) $17", "Nintendo Switch") \
        == ["Accessories & amiibo"]
    assert sub("Nintendo eShop $200 Gift Card (Digital Delivery) $173.50", "Nintendo Switch") \
        == ["eShop, Online & gift cards"]
    assert sub("Nintendo Play the Hits Sale: Up to 90% off", "Nintendo Switch") == ["Game sales"]
    assert sub("Mario Kart World $49.99 at Target", "Nintendo Switch") == ["Games & other"]
    assert sub("Switch 1/2 Digital Games: Cyberpunk 2077: Ult. Ed. $28, Hollow Knight: Silksong $15", "Nintendo Switch") \
        == ["Games & other"]
    # PS5: console vs bundle vs accessory
    assert sub("PlayStation 5 Digital 825gb + Camo DualSense Controller - $673.88", "PS5") == ["Consoles & bundles"]
    assert sub("Sony PlayStation 5 Slim Digital Console with GTA6 & Accessories Kit $1299.99", "PS5") \
        == ["Consoles & bundles"]
    assert sub("Sony PS5 Slim Digital Edition Fortnite Flowering Chaos Bundle 825GB SSD + F/S $445.9", "PS5") \
        == ["Consoles & bundles"]
    for t in ["Monoprice Wall Mount for Full-Size PS5 Digital, Disc and Pro Editions $29.99",
              "Sabrent M.2 NVMe PS5 Heatsink (SB-PSHS) $9.99",
              "Logitech G29 Gaming Wheel & Driving Force Shifter Bundle for PlayStation or Xbox for $249"]:
        assert sub(t, "PS5") == ["Controllers & accessories"], t
    assert sub("Starship Troopers: Extermination PS5 Digital Editions $13.99+", "PS5") == ["Games & other"]
    assert sub("Clair Obscur: Expedition 33 (PlayStation 5 Digital) - $34.99 @ PlayStation Store", "PS5") \
        == ["Games & other"]
    assert sub("$100 PlayStation Store eGift Card (Digital Delivery) $86.99", "PS5") == ["PS Plus & gift cards"]
    assert sub("PSN Holiday Sale Sale Megathread: Dying Light 2 Stay Human $6; Assassin's Creed Valhalla $9", "PS5") \
        == ["Game sales"]
    # store-wide game sales go under both, a maker's own sale only under its console, Xbox / PC / board games neither
    both = mk("Best Buy 12 Days of Gaming – Day 11 deals: 50% off MARVEL Tōkon, MGS Master Vol 2, NBA 2K27 $25")
    assert both.watch == ["Nintendo Switch", "PS5"] and both.watch_tags == ["Game sales"]
    assert mk("PlayStation Days of Play 2026 sale starts today: Hundreds of PS5 games").watch == ["PS5"]
    assert mk("Official Nintendo Switch 2 eShop holiday sale now live from $10 (Up to 90% off)").watch \
        == ["Nintendo Switch"]
    for t in ["Microsoft Xbox Game Pass Essential 6-Month Membership for $33", "Steam Winter Game Sale: up to 90% off",
              "Board Game Deals at Amazon: up to 50% off", "Leviton Decora Light Switch 2-Pack $9",
              "TP-Link 5-Port Gigabit Ethernet Switch for the Home $15",
              "Nintendo Animal Crossing Kids Insulated Lunch Box $2.05",
              "BePuzzled Legend of Zelda Triforce Hanayama Cast Brain Teaser (Level 5) $12.88",
              "New LEGO Astro Bot now available on its own for $25 direct from PlayStation",
              "Kirby Avalir 3 Vacuum Cleaner $1,499", "Super Mario Bros. Movie (4K UHD Blu-ray) $15"]:
        it = mk(t)
        assert not {"Nintendo Switch", "PS5"} & set(it.watch), (t, it.watch)
    # the clothes: a PlayStation hoodie is clothing, not a PS5 deal
    for t in ["PlayStation Logo Pullover Hoodie (Black) $25", "Nintendo Boy's Kepp IT Classic T-Shirt, Small $6.37"]:
        it = mk(t)
        assert it.is_clothing and not {"Nintendo Switch", "PS5"} & set(it.watch), (t, it.watch)
    # news feeds: a post is watched only if it reads as a deal; a deal post in a Nintendo / PlayStation guide is
    # watched even when the title names no console
    for t, src in [("New James Bond game delayed on Switch 2, but here’s your first look", "9to5Toys Games"),
                   ("Sony just announced sweeping price increases to PlayStation Plus subscriptions",
                    "9to5Toys PlayStation"),
                   ("Hollow Knight: Silksong - Steelslayer Announced, New Free DLC Coming 2027", "Push Square"),
                   ("Nintendo Switch Sports Resort Update Out Now For Switch 2 (Version 1.1.1)", "Nintendo Life")]:
        assert not {"Nintendo Switch", "PS5"} & set(mk(t, source=src).watch), t
    assert sub("Kirby and the World Beyond pre-order discount now live, more hangover Black Friday deals",
               "Nintendo Switch", source="9to5Toys Nintendo") == ["Games & other"]
    assert sub("Mario Bros. Wonder and Animal Crossing Switch 2 editions hit Amazon all-time lows, more",
               "Nintendo Switch", source="9to5Toys Nintendo") == ["Games & other"]
    assert sub("Feature: 50+ PS5 Games to Buy in PS Store's Massive January Sale", "PS5", source="Push Square") \
        == ["Game sales"]
    assert "Nintendo Switch" not in mk("Xbox Series X Holiday Bundle $449 (save $50)", source="9to5Toys Nintendo").watch


if __name__ == "__main__":
    fails = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            try:
                fn()
                print("ok  ", name)
            except AssertionError as e:
                fails += 1
                print("FAIL", name, e)
    sys.exit(1 if fails else 0)
