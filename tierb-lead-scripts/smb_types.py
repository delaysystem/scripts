"""The 451 specific SMB types, mapped to a parent broad vertical.

Source: the four reference lists compiled Dec 2, 2026:
  smb-types-50.md (50), smb-types-100-more.md (100),
  smb-types-100-more-2.md (101 as counted), smb-types-200-more.md (200).
Total 451 specific types. Added to the mode Dec 5, 2026 (Joe: "add the 451 types").

Why this file exists: a specific type is a better harvest query than the broad
vertical, and it finds businesses the broad query misses. Each specific type
maps to one parent broad vertical, so the pipeline (score tier, draft noun and
questions, service extraction) keeps working on the parent vertical while the
harvest queries the specific type.

Parent verticals: the original 10 (dental, medspa, veterinary, auto, salon,
restaurant, clinic, home, legal, fitness) plus 6 new ones for types that fit
none of the 10:
  professional - accountants, agents, consultants, agencies, coaches, firms
  education    - schools, academies, tutoring, training, lessons
  pet          - non-medical pet services (grooming, boarding, training, sitting)
  hospitality  - lodging, tours, leisure venues, tasting rooms
  retail       - shops that take appointments (repairs, fittings, custom orders)
  events       - venues, planners, photographers, event services

Score tiers (gapcheck.VERTCAL_VALUE): professional 10, education 5, pet 5,
hospitality 0, retail 0, events 5. (Same scale as the original 10.)

Notes on the mapping:
- Medical specialists and clinics go to "clinic"; dental specialists
  (orthodontists, pediatric dentists) go to "dental".
- Medical-aesthetic types (laser, body contouring, IV therapy, cryotherapy,
  hair transplant, anti-aging) go to "medspa"; grooming/beauty types go to
  "salon".
- Attorneys go to "legal"; other professional services go to "professional".
- Physical-activity schools (dance, martial arts, gymnastics, swimming,
  horseback, scuba, ski, cheerleading, surfing, sailing, motorcycle riding)
  go to "fitness"; academic/skill schools go to "education".
- Food and drink venues that serve on site go to "restaurant"; lodging and
  leisure venues go to "hospitality".
- Retail types are the appointment-taking ones only (repairs, fittings,
  custom orders, consultations). Pure goods retail with no appointment does
  not fit and is not in these lists.
"""

# Specific type name (lowercase, as in the source lists) -> parent vertical.
TYPE_TO_VERTICAL = {
    # --- smb-types-50.md: health and wellness (12) ---
    "optometrists / eye clinics": "clinic",
    "physiotherapists": "clinic",
    "chiropractors": "clinic",
    "psychologists / therapists / counselors": "clinic",
    "independent pharmacies": "clinic",
    "audiologists / hearing aid clinics": "clinic",
    "podiatrists / foot clinics": "clinic",
    "dermatologists (independent practices)": "clinic",
    "pediatricians (independent practices)": "clinic",
    "orthodontists": "dental",
    "massage therapists / day spas": "medspa",
    "acupuncturists / alternative medicine": "clinic",
    # --- smb-types-50.md: beauty and personal care (6) ---
    "nail salons": "salon",
    "barber shops": "salon",
    "tattoo studios / piercing": "salon",
    "eyelash / brow studios": "salon",
    "tanning salons": "salon",
    "makeup artists / studios": "salon",
    # --- smb-types-50.md: home services (10) ---
    "plumbers": "home",
    "electricians": "home",
    "hvac / air conditioning": "home",
    "roofers": "home",
    "pest control": "home",
    "house cleaning / maid services": "home",
    "landscapers / gardeners": "home",
    "locksmiths": "home",
    "moving companies": "home",
    "appliance repair": "home",
    # --- smb-types-50.md: auto (4) ---
    "car detailing": "auto",
    "tire shops": "auto",
    "auto body / collision repair": "auto",
    "full-service car wash": "auto",
    # --- smb-types-50.md: professional services (8) ---
    "accountants / tax preparers": "professional",
    "real estate agents (independent)": "professional",
    "insurance agents (independent)": "professional",
    "financial advisors (independent)": "professional",
    "mortgage brokers": "professional",
    "immigration consultants": "legal",
    "notaries": "legal",
    "travel agencies": "professional",
    # --- smb-types-50.md: education and training (5) ---
    "tutoring centers / tutors": "education",
    "driving schools": "education",
    "dance studios": "fitness",
    "martial arts schools": "fitness",
    "music schools / lessons": "education",
    # --- smb-types-50.md: pet (2) ---
    "pet grooming": "pet",
    "pet boarding / daycare": "pet",
    # --- smb-types-50.md: other services (3) ---
    "event / wedding planners": "events",
    "photographers (studio, portrait, wedding)": "events",
    "daycare / childcare centers": "education",
}

TYPE_TO_VERTICAL.update({
    # --- smb-types-100-more.md: health and medical (15) ---
    "urgent care clinics (independent)": "clinic",
    "sleep clinics": "clinic",
    "fertility clinics (independent)": "clinic",
    "pain management clinics": "clinic",
    "allergy clinics": "clinic",
    "ent specialists (independent)": "clinic",
    "ophthalmologists (independent)": "clinic",
    "imaging centers / radiology (independent)": "clinic",
    "blood test labs (independent)": "clinic",
    "rehabilitation centers": "clinic",
    "speech therapists": "clinic",
    "occupational therapists": "clinic",
    "nutritionists / dietitians": "clinic",
    "iv therapy / wellness clinics": "medspa",
    "home health care agencies": "clinic",
    # --- smb-types-100-more.md: beauty and personal care (8) ---
    "permanent makeup / microblading studios": "salon",
    "waxing studios": "salon",
    "salt therapy / halotherapy centers": "medspa",
    "float therapy / sauna centers": "medspa",
    "cryotherapy centers": "medspa",
    "laser hair removal clinics (independent)": "medspa",
    "estheticians / facial studios": "medspa",
    "hair extension / wig studios": "salon",
    # --- smb-types-100-more.md: home services (15) ---
    "garage door repair": "home",
    "window cleaning": "home",
    "carpet cleaning": "home",
    "pressure washing": "home",
    "chimney cleaning / sweep": "home",
    "septic tank services": "home",
    "water damage restoration": "home",
    "mold remediation": "home",
    "home inspectors": "home",
    "interior designers (independent)": "home",
    "kitchen / bathroom remodelers": "home",
    "flooring installers": "home",
    "fence installers": "home",
    "tree services / arborists": "home",
    "gutter cleaning / installation": "home",
    # --- smb-types-100-more.md: auto (10) ---
    "oil change / quick lube shops": "auto",
    "transmission repair shops": "auto",
    "brake shops": "auto",
    "auto glass / windshield repair": "auto",
    "rv repair": "auto",
    "boat / marine repair": "auto",
    "mobile mechanics": "auto",
    "used car lots (independent)": "auto",
    "smog / emissions testing stations": "auto",
    "window tinting / car audio installation": "auto",
    # --- smb-types-100-more.md: professional services (12) ---
    "bookkeepers (independent)": "professional",
    "business consultants (independent)": "professional",
    "marketing agencies (small, local)": "professional",
    "web design agencies (small, local)": "professional",
    "graphic design studios (independent)": "professional",
    "translators / interpreters (independent)": "professional",
    "private investigators": "professional",
    "staffing / recruitment agencies (local)": "professional",
    "it support / managed services (small, local)": "professional",
    "bail bonds (independent)": "legal",
    "family law attorneys": "legal",
    "personal injury attorneys": "legal",
    # --- smb-types-100-more.md: education and training (10) ---
    "coding schools / bootcamps": "education",
    "art schools / classes": "education",
    "cooking schools / classes": "education",
    "language schools": "education",
    "test prep centers": "education",
    "swimming schools": "fitness",
    "gymnastics academies": "fitness",
    "horseback riding schools": "fitness",
    "scuba diving schools": "fitness",
    "beauty / cosmetology schools": "education",
    # --- smb-types-100-more.md: pet (4) ---
    "dog trainers / pet training": "pet",
    "pet sitters (independent businesses)": "pet",
    "mobile pet grooming": "pet",
    "pet cremation / funeral services": "pet",
    # --- smb-types-100-more.md: hospitality and leisure (10) ---
    "bed and breakfasts / small inns": "hospitality",
    "hostels": "hospitality",
    "vacation rental managers (small, local)": "hospitality",
    "tour operators / guides": "hospitality",
    "escape rooms": "hospitality",
    "bowling alleys": "hospitality",
    "mini golf / golf courses": "hospitality",
    "trampoline parks": "hospitality",
    "indoor playgrounds": "hospitality",
    "rock climbing gyms (indoor)": "fitness",
    # --- smb-types-100-more.md: retail and specialty (10) ---
    "bridal shops": "retail",
    "jewelers / jewelry repair": "retail",
    "watch repair": "retail",
    "tailors / alterations": "retail",
    "shoe repair / cobblers": "retail",
    "dry cleaners / laundry (pickup and delivery)": "retail",
    "print shops / copy centers": "retail",
    "computer repair shops": "retail",
    "phone / tablet repair shops": "retail",
    "florists": "retail",
    # --- smb-types-100-more.md: events, venues, and other (6) ---
    "wedding venues (independent)": "events",
    "banquet halls / event spaces": "events",
    "party rental companies": "events",
    "funeral homes": "events",
    "coworking spaces": "events",
    "self-storage facilities (independent)": "events",
})

TYPE_TO_VERTICAL.update({
    # --- smb-types-100-more-2.md: health and medical (12) ---
    "dialysis centers (independent)": "clinic",
    "wound care clinics": "clinic",
    "ketamine clinics / infusion therapy for mental health": "clinic",
    "bariatric / weight loss clinics": "clinic",
    "hormone therapy / trt clinics": "clinic",
    "naturopathic clinics": "clinic",
    "functional medicine clinics": "clinic",
    "concierge medicine / direct primary care": "clinic",
    "hospice care (independent)": "clinic",
    "senior living / assisted living (independent, small)": "clinic",
    "adult day care centers": "clinic",
    "prosthetics / orthotics clinics": "clinic",
    # --- smb-types-100-more-2.md: beauty and personal care (6) ---
    "hair transplant / hair replacement clinics": "medspa",
    "scalp micropigmentation studios": "medspa",
    "body contouring / coolsculpting clinics (independent)": "medspa",
    "teeth whitening studios (independent, non-dental)": "medspa",
    "mobile beauty / on-location hair and makeup": "salon",
    "henna art studios": "salon",
    # --- smb-types-100-more-2.md: home services (18) ---
    "smart home installers / home automation": "home",
    "security system installers (alarms, cameras)": "home",
    "solar panel installers": "home",
    "deck builders": "home",
    "concrete contractors": "home",
    "pool builders (residential)": "home",
    "pool cleaning / maintenance": "home",
    "well drilling / water treatment": "home",
    "fireplace installers": "home",
    "insulation contractors": "home",
    "drywall contractors": "home",
    "tile installers": "home",
    "countertop installers": "home",
    "cabinet makers / custom cabinets": "home",
    "window treatment / blinds installers": "home",
    "siding contractors": "home",
    "paving / asphalt contractors": "home",
    "junk removal / hauling": "home",
    # --- smb-types-100-more-2.md: auto (10) ---
    "diesel repair shops": "auto",
    "european car specialists (independent)": "auto",
    "classic car restoration shops": "auto",
    "performance / tuning shops": "auto",
    "off-road / 4x4 shops": "auto",
    "paintless dent repair": "auto",
    "auto upholstery shops": "auto",
    "exhaust / muffler shops": "auto",
    "alignment shops": "auto",
    "motorcycle repair shops": "auto",
    # --- smb-types-100-more-2.md: professional services (14) ---
    "payroll services (small, local)": "professional",
    "hr consultants (independent)": "professional",
    "executive / business coaches": "professional",
    "life coaches (independent)": "professional",
    "college admissions consultants": "professional",
    "mediators / arbitrators (independent)": "legal",
    "process servers": "legal",
    "security guard companies (small, local)": "professional",
    "janitorial / commercial cleaning companies": "professional",
    "snow removal services": "home",
    "fire alarm / sprinkler installers": "home",
    "commercial kitchen equipment repair": "professional",
    "courier / delivery services (local, independent)": "professional",
    "patent attorneys": "legal",
    # --- smb-types-100-more-2.md: education and training (10) ---
    "flight schools (small)": "education",
    "truck driving schools (cdl)": "education",
    "welding / trade schools": "education",
    "bartending schools": "education",
    "cpr / first aid training centers": "education",
    "chess academies": "education",
    "robotics / stem academies for kids": "education",
    "math academies (independent)": "education",
    "sailing / boating schools": "fitness",
    "surf schools": "fitness",
    # --- smb-types-100-more-2.md: fitness and wellness (8) ---
    "yoga studios": "fitness",
    "pilates studios": "fitness",
    "barre studios": "fitness",
    "spin / cycling studios": "fitness",
    "crossfit boxes": "fitness",
    "boxing / mma gyms": "fitness",
    "personal training studios (independent)": "fitness",
    "ice skating rinks (lessons)": "fitness",
    # --- smb-types-100-more-2.md: hospitality and leisure (12) ---
    "wineries / tasting rooms (independent)": "hospitality",
    "breweries / taprooms (independent)": "hospitality",
    "distilleries (tours)": "hospitality",
    "coffee roasters / cafes (independent, events)": "restaurant",
    "wine bars (independent)": "restaurant",
    "comedy clubs": "hospitality",
    "board game cafes": "restaurant",
    "hot springs / bathhouses (independent)": "medspa",
    "glamping sites": "hospitality",
    "fishing charters / guides": "hospitality",
    "rafting / kayaking outfitters": "hospitality",
    "campgrounds / rv parks (independent)": "hospitality",
    # --- smb-types-100-more-2.md: retail and specialty (10) ---
    "mattress stores (independent)": "retail",
    "art galleries (independent)": "retail",
    "antique shops (independent)": "retail",
    "pawn shops (independent)": "retail",
    "record stores (independent, vinyl)": "retail",
    "bookstores (independent)": "retail",
    "comic book stores (independent)": "retail",
    "plant nurseries / garden centers (independent)": "retail",
    "costume shops (independent, rentals)": "retail",
    "bike shops (independent, repairs)": "retail",
})

TYPE_TO_VERTICAL.update({
    # --- smb-types-200-more.md: health and medical specialists (25) ---
    "cardiologists (independent)": "clinic",
    "neurologists (independent)": "clinic",
    "urologists (independent)": "clinic",
    "gynecologists (independent)": "clinic",
    "gastroenterologists (independent)": "clinic",
    "endocrinologists (independent)": "clinic",
    "rheumatologists (independent)": "clinic",
    "pulmonologists (independent)": "clinic",
    "oncologists (independent)": "clinic",
    "orthopedic clinics": "clinic",
    "sports medicine clinics": "clinic",
    "plastic surgeons (independent)": "clinic",
    "lasik / refractive surgery centers": "clinic",
    "midwives / birthing centers": "clinic",
    "lactation consultants": "clinic",
    "doula services (independent)": "clinic",
    "genetic testing / counseling centers": "clinic",
    "hyperbaric oxygen therapy centers": "clinic",
    "stem cell clinics (independent)": "clinic",
    "anti-aging clinics": "medspa",
    "hand therapy clinics": "clinic",
    "pelvic floor therapy clinics": "clinic",
    "durable medical equipment suppliers (independent)": "clinic",
    "medical cannabis dispensaries / clinics (where legal)": "clinic",
    "pediatric dentists": "dental",
    # --- smb-types-200-more.md: beauty and personal care (10) ---
    "eyebrow threading studios": "salon",
    "cosmetic tattoo removal clinics": "medspa",
    "piercing studios": "salon",
    "spray tanning studios": "salon",
    "mobile nail services (at-home manicures)": "salon",
    "beauty supply stores (independent)": "retail",
    "wig shops (independent)": "retail",
    "bath and body shops (independent)": "retail",
    "perfume / custom fragrance shops (independent)": "retail",
    "skincare product stores (independent, with consultations)": "retail",
    # --- smb-types-200-more.md: home services (30) ---
    "waterproofing contractors": "home",
    "foundation repair": "home",
    "radon testing / mitigation": "home",
    "asbestos abatement (small, local)": "home",
    "lead paint removal": "home",
    "fire / smoke damage restoration": "home",
    "biohazard cleanup (small, local)": "home",
    "hoarding cleanup services": "home",
    "estate cleanout services": "home",
    "home staging companies": "home",
    "drain cleaning": "home",
    "patio / outdoor living builders": "home",
    "hot tub / spa installers": "home",
    "pergola / gazebo builders": "home",
    "stucco contractors": "home",
    "excavation contractors": "home",
    "demolition contractors (small)": "home",
    "dumpster rental (local)": "home",
    "porta-potty rental": "home",
    "awning installers": "home",
    "shutter installers": "home",
    "closet organizers / custom closets": "home",
    "irrigation / sprinkler installers": "home",
    "outdoor lighting installers": "home",
    "artificial turf installers": "home",
    "home theater installers": "home",
    "basement finishing contractors": "home",
    "sunroom / porch builders": "home",
    "garage organizers / storage installers": "home",
    "custom built-in / bookshelf builders": "home",
    # --- smb-types-200-more.md: auto (20) ---
    "fleet maintenance (small, local)": "auto",
    "auto locksmiths": "auto",
    "atv / utv repair": "auto",
    "golf cart sales / repair": "auto",
    "trailer repair / sales": "auto",
    "truck repair (semi, independent)": "auto",
    "towing companies (independent)": "auto",
    "roadside assistance (independent)": "auto",
    "car rental (independent, local)": "auto",
    "auto salvage yards (independent)": "auto",
    "auto parts stores (independent)": "auto",
    "radiator repair": "auto",
    "convertible top repair": "auto",
    "auto inspection stations": "auto",
    "mobile car wash / detailing": "auto",
    "paint protection film / ceramic coating shops": "auto",
    "vinyl wrap shops": "auto",
    "custom wheels / rims shops": "auto",
    "engine rebuilding shops": "auto",
    "auto electrical / diagnostics shops": "auto",
    # --- smb-types-200-more.md: professional services (25) ---
    "trademark attorneys": "legal",
    "immigration attorneys": "legal",
    "criminal defense attorneys": "legal",
    "bankruptcy attorneys": "legal",
    "workers' comp attorneys": "legal",
    "employment attorneys": "legal",
    "estate planning attorneys": "legal",
    "real estate attorneys": "legal",
    "tax attorneys": "legal",
    "resume writing services": "professional",
    "career coaches": "professional",
    "wedding officiants": "events",
    "court reporters (independent)": "legal",
    "parking lot sweeping / maintenance": "professional",
    "elevator maintenance (small, local)": "professional",
    "vending machine operators (independent)": "retail",
    "freight brokers (small, independent)": "professional",
    "customs brokers (small, independent)": "professional",
    "import / export agents (small)": "professional",
    "architectural firms (small, residential)": "professional",
    "engineering firms (small, civil/structural)": "professional",
    "land surveyors (independent)": "professional",
    "real estate appraisers (independent)": "professional",
    "mold inspectors": "home",
    "energy auditors (home energy audits)": "home",
    # --- smb-types-200-more.md: education and training (20) ---
    "real estate schools (licensing)": "education",
    "insurance licensing schools": "education",
    "lifeguard training": "education",
    "motorcycle riding schools": "fitness",
    "ski / snowboard schools": "fitness",
    "cheerleading / tumbling academies": "fitness",
    "phlebotomy schools": "education",
    "medical assistant schools": "education",
    "dental assistant schools": "education",
    "veterinary technician schools": "education",
    "massage therapy schools": "education",
    "culinary schools (professional)": "education",
    "pastry / baking schools": "education",
    "sommelier / wine education schools": "education",
    "photography schools / workshops": "education",
    "film schools (small, independent)": "education",
    "acting schools / studios": "education",
    "voice / singing schools": "education",
    "dj schools": "education",
    "wilderness / survival schools": "education",
    # --- smb-types-200-more.md: fitness and recreation (10) ---
    "racquetball / squash clubs": "fitness",
    "tennis academies / clubs": "fitness",
    "pickleball clubs / courts": "fitness",
    "archery ranges / clubs": "fitness",
    "shooting ranges": "fitness",
    "fencing clubs": "fitness",
    "rowing clubs": "fitness",
    "running clubs / track clubs": "fitness",
    "triathlon training centers": "fitness",
    "aerial arts / circus schools": "fitness",
    # --- smb-types-200-more.md: hospitality and leisure (20) ---
    "tea houses": "restaurant",
    "hookah lounges": "restaurant",
    "cigar lounges": "restaurant",
    "sports bars (independent, events)": "restaurant",
    "nightclubs (independent, table booking)": "hospitality",
    "karaoke bars / lounges": "restaurant",
    "billiard / pool halls": "hospitality",
    "darts bars": "hospitality",
    "axe throwing venues": "hospitality",
    "cat cafes / dog cafes": "restaurant",
    "resorts (small, independent)": "hospitality",
    "guest houses": "hospitality",
    "farm stays / agritourism": "hospitality",
    "treehouse rentals / unique stays": "hospitality",
    "houseboat rentals": "hospitality",
    "yacht charters (small, local)": "hospitality",
    "hunting guides / outfitters": "hospitality",
    "zipline / adventure parks": "hospitality",
    "hot air balloon operators": "hospitality",
    "food tour operators": "hospitality",
    # --- smb-types-200-more.md: retail and specialty (25) ---
    "furniture stores (custom, independent)": "retail",
    "kitchen / bath showrooms": "retail",
    "flooring stores (independent)": "retail",
    "lighting stores": "retail",
    "consignment shops (independent)": "retail",
    "toy stores (independent)": "retail",
    "candy / chocolate shops (custom orders)": "retail",
    "ice cream shops (independent, catering)": "restaurant",
    "donut shops (independent, custom orders)": "restaurant",
    "juice bars / smoothie shops": "restaurant",
    "bubble tea shops": "restaurant",
    "spice shops (independent)": "retail",
    "cheese shops / delis": "retail",
    "butcher shops (independent, custom orders)": "retail",
    "fish markets (independent)": "retail",
    "hobby shops (model trains, rc cars)": "retail",
    "fishing tackle shops (independent)": "retail",
    "hunting / outdoor gear shops (independent)": "retail",
    "camping / outdoor outfitters (independent)": "retail",
    "ski shops (independent)": "retail",
    "skate shops (independent)": "retail",
    "surf shops (independent, rentals/lessons)": "retail",
    "running stores (independent, gait analysis)": "retail",
    "trophy / award shops": "retail",
    "engraving services": "retail",
    # --- smb-types-200-more.md: events, venues, and repair services (15) ---
    "photo booth rental": "events",
    "dj services (independent)": "events",
    "live bands / musicians (booking)": "events",
    "magicians / entertainers (booking)": "events",
    "cemeteries (independent)": "events",
    "monument / headstone companies": "retail",
    "upholstery shops (furniture repair)": "retail",
    "furniture restoration / refinishing": "retail",
    "leather repair shops": "retail",
    "clock repair shops": "retail",
    "musical instrument repair shops": "retail",
    "piano tuners / movers": "retail",
    "picture framing shops (custom framing)": "retail",
    "embroidery / custom apparel": "retail",
    "screen printing / t-shirt shops": "retail",
})

# ---------------------------------------------------------------------------
# Query generation: turn a specific type name into a local-search query.
# ---------------------------------------------------------------------------
import re as _re

# Hand-set queries where the auto-generated one is too generic or awkward.
# The generator takes the part before '/' and singularizes it; for these the
# first part alone is not a usable search term.
QUERY_OVERRIDES = {
    "event / wedding planners": "wedding planner {city}",
    "eyelash / brow studios": "eyelash studio {city}",
    "golf cart sales / repair": "golf cart repair {city}",
    "import / export agents (small)": "import export agent {city}",
    "ski / snowboard schools": "ski school {city}",
    "kitchen / bath showrooms": "kitchen showroom {city}",
    "candy / chocolate shops (custom orders)": "candy shop {city}",
    "hunting / outdoor gear shops (independent)": "outdoor gear shop {city}",
    "camping / outdoor outfitters (independent)": "camping outfitter {city}",
}

def type_query(type_name):
    """Search query for a specific type, e.g. 'optometrist {city}'.
    Takes the part before '/' (the main name), drops a parenthetical qualifier,
    and singularizes simple plurals. Irregular or already-singular names pass
    through unchanged."""
    if type_name in QUERY_OVERRIDES:
        return QUERY_OVERRIDES[type_name]
    name = (type_name or "").split("/")[0].strip()
    name = _re.sub(r"\s*\([^)]*\)\s*$", "", name).strip()
    low = name.lower()
    # Simple plural -> singular: "plumbers" -> "plumber", "clinics" -> "clinic".
    # Leave alone words that end in "ss", "us", "is", or are already singular.
    if low.endswith("ies") and len(low) > 4:
        low = low[:-3] + "y"
    elif low.endswith("ses") and len(low) > 4:
        low = low[:-2]
    elif low.endswith("s") and not low.endswith(("ss", "us", "is")):
        low = low[:-1]
    return low + " {city}"

def queries_for_vertical(vertical):
    """All specific-type query templates for one parent vertical, in file order."""
    return [type_query(t) for t, v in TYPE_TO_VERTICAL.items() if v == vertical]

# Specific-type queries grouped by parent vertical, built from the mapping.
VERTICAL_QUERIES = {v: queries_for_vertical(v) for v in sorted(set(TYPE_TO_VERTICAL.values()))}

# The 6 new broad verticals, with their score tier (same scale as gapcheck).
NEW_VERTICAL_VALUE = {
    "professional": 10,
    "education": 5,
    "pet": 5,
    "hospitality": 0,
    "retail": 0,
    "events": 5,
}

# All 16 broad verticals.
ALL_VERTICALS = sorted(set(TYPE_TO_VERTICAL.values()) | {
    "dental", "medspa", "veterinary", "auto", "salon", "restaurant",
    "clinic", "home", "legal", "fitness",
})
