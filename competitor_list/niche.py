"""Main niches of a shop, read from the text of its ads (title + body), in the format the owner used by hand:
"Skin care (wrinkles, eye bags), Joints & pain (knees)". Works for the languages the competitors run in
(en, de, nl, fr, da, sv, no, es, it, pl, pt). Adheart's own "verticals" (nutra, ecomm, novel) are ad categories,
not product niches, so they are not used.
"""
import re
from collections import Counter, defaultdict

# niche -> [(detail, regex)]; regexes are matched on lower-cased ad text
N = {
    "Skin care": [
        ("wrinkles", r"wrinkl|falten|rimpel|rides\b|anti.?rides|rynk|arrug|rughe|zmarszcz"),
        ("eye bags", r"eye.?bag|under.?eye|tränensäck|augenring|wallen|cernes|poches|øjenpos|ojeras|occhiaie|dark circles"),
        ("anti-aging", r"anti.?ag|collagen|kollagen|botox|lifting|verjüng|jeugdig|sagging|firming|straff"),
        ("pigment / spots", r"pigment|dark spot|age spot|altersfleck|pigmentvlek|taches|melasma"),
        ("acne / skin issues", r"\bacne|akne|pimple|eczema|ekzem|psoria|rosacea|skin tag|warze|wart"),
    ],
    "Hair": [("hair loss / growth", r"hair.?loss|hair growth|haarausfall|haarwuchs|haaruitval|chute de cheveux|hårtab|calvicie|caduta|thinning hair|bald")],
    "Eyes / vision": [("vision", r"\bvision|eyesight|sehkraft|sehschwäche|gezichtsvermogen|\bsynet|\beyes\b|\baugen\b|\bogen\b|øjne|\byeux\b|\bojos\b|\bocchi\b|klare sicht|sehvermögen|sehschärfe|brille\b|glasses|lunettes|\bbril\b|briller|macula|cataract|grauer star|glaucom|blurry|floaters")],
    "Hearing": [("tinnitus / hearing", r"tinnitus|hearing|hörverlust|gehör|ohrgeräusch|gehoor|oorsuis|audition|acouph|hørelse|øresus|earwax|ohrenschmalz|oorsmeer")],
    "Joints & pain": [
        ("joints", r"joint|gelenk|gewricht|articulation|led\b|ledsmert|artic|arthr|arthros"),
        ("back / neck", r"back pain|rückenschmerz|rugpijn|mal de dos|ryg|nacken|neck pain|nekpijn|sciatic|ischias"),
        ("knees", r"\bknee|knie|genou|knæ|rodill|ginocch"),
        ("nerve pain", r"neuropath|nerve pain|nervenschmerz|zenuwpijn|kribbeln|tingling|numb"),
        ("pain relief", r"\bpain\b|schmerz|pijn|douleur|smerte|dolor|dolore|ból"),
    ],
    "Weight loss": [("weight loss", r"weight|abnehm|gewicht|afvallen|perte de poids|maigrir|vægttab|slank|belly fat|bauchfett|buikvet|glp.?1|ozempic|keto|appetite|appetit|cellulit")],
    "Sleep & snoring": [("snoring", r"snor|schnarch|snurk|ronfl|snork|ronqu|russare"), ("sleep", r"insomn|schlafstör|slapeloos|sleepless|trouble sleeping|einschlaf|søvnløs")],
    "Men's health": [("prostate", r"prostat"), ("potency", r"erect|érect|erecc|erezion|potenz|puissance|erekt|libido|testosteron|stamina in bed|virility|impoten")],
    "Women's health": [("menopause", r"menopaus|wechseljahr|overgang|ménopause|overgangsalder|hot flash|hitzewall|opvlieger"), ("pelvic / bladder", r"bladder|blase|blaas|incontin|pelvic|beckenboden|bekkenbodem")],
    "Feet & nails": [("nail fungus", r"fungus|nagelpilz|kalknagel|schimmel|mycose|neglesvamp|hongo"), ("feet", r"\bfoot|\bfeet|fuß|füße|voet|pied|fødder|hallux|bunion|plantar|ballen")],
    "Dental": [("teeth / gums", r"teeth|tooth|zähne|zahn|tanden|dents\b|tænder|gum\b|gums|zahnfleisch|tandvlees|whitening|plaque")],
    "Digestion": [("gut / bloating", r"bloat|blähbauch|opgeblazen|ballonnement|oppustet|digest|verdau|spijsvertering|constipat|verstopf|gut health|darm|intestin|hemorr|hämorrh|aambei|hémorr")],
    "Blood sugar & heart": [("blood sugar", r"blood sugar|blutzucker|bloedsuiker|glycém|blodsukker|diabet|insulin"), ("blood pressure / heart", r"blood pressure|blutdruck|bloeddruk|tension artér|blodtryk|cholesterol|cholesterin|circulation|durchblutung|bloedsomloop|varicose|krampfadern|spataders")],
    "Brain & mood": [("memory / focus", r"memory|gedächtnis|geheugen|mémoire|hukommelse|dementia|demenz|alzheimer"), ("stress / anxiety", r"anxiety|anxiété|cortisol|panic attack|panikattack")],
    "Breathing": [("lungs / nose", r"breathing|atemweg|ademhaling|respirat|\blung|sinus|allerg|smoker|raucher")],
    "Energy & vitality": [("energy", r"chronic fatigue|müdigkeit|vermoeidheid|exhaust|erschöpf")],
    "Pets": [("pets", r"\bdog|\bdogs|hund|hond|chien|\bcat\b|\bcats\b|katze|kat\b|chat\b|puppy|welpe|paws|pfote")],
    "Home & gadgets": [("home / gadgets", r"sprit sparen|fuel sav|kraftstoff|benzin|brandstof|carburant|heater|heizung|kachel|chauffage|wifi|internet|router|vacuum|staubsauger|cleaning|reinig|schoonmaak|garden|garten|tuin|mosquito|mücke|mug\b|kitchen|küche|keuken|insect|pest")],
}
RX = {n: [(d, re.compile(r)) for d, r in subs] for n, subs in N.items()}


def niches(ads, product_of=None, top=3):
    """-> "Niche (detail, detail), Niche (detail)" from a list of Adheart ads; '' if nothing matches.
    Ads are grouped per product (product_of(ad) -> name); each product gets the one niche most of its ads talk
    about, so a stray word in one ad doesn't add a niche. The shop's niches are those of its biggest products."""
    per = defaultdict(lambda: (Counter(), defaultdict(Counter), [0]))
    seen = set()
    for a in ads:
        c = a.get("content") or {}
        t = ((c.get("title") or "") + " " + (c.get("body") or "")).lower()
        key = t[:200]
        if not t.strip() or key in seen: continue       # the same creative copied many times counts once
        seen.add(key)
        sc, dt, n_ = per[(product_of(a) if product_of else "") or "?"]
        n_[0] += 1
        for n, subs in RX.items():
            hit = [d for d, r in subs if r.search(t)]
            if hit:
                sc[n] += 1
                for d in hit: dt[n][d] += 1
    score, det = Counter(), defaultdict(Counter)
    for prod, (sc, dt, n_) in per.items():
        if not sc: continue
        if prod == "?" and product_of:                      # ads without a product name: count each niche on its own
            for n, k in sc.items():
                if k >= 0.4 * n_[0]: score[n] += k; det[n].update(dt[n])
            continue
        n, k = sc.most_common(1)[0]
        if k >= 0.3 * n_[0]: score[n] += n_[0]; det[n].update(dt[n])
    if not score: return ""
    best = score.most_common(1)[0][1]
    out = []
    for n, s in score.most_common(top):
        if s < max(2, 0.2 * best): continue            # leave out niches that only show up in a few stray ads
        ds = [d for d, k in det[n].most_common(3) if k >= max(1, 0.2 * s) and d != n.lower()]
        if n == "Joints & pain" and len(ds) > 1 and "pain relief" in ds: ds.remove("pain relief")
        out.append(f"{n} ({', '.join(ds)})" if ds and not (len(ds) == 1 and ds[0] in n.lower()) else n)
    return ", ".join(out)
