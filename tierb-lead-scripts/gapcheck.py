#!/usr/bin/env python3
"""Tier B gap check: fetch each candidate's website and extract maximum quality info.

Checks per lead:
  - booking: strong (Calendly/Booksy/Fresha/Square/Acuity/Setmore/Vagaro) vs weak text only.
    Booking is CONTEXT for the draft, not a gap: a business with online booking still
    has no AI agent (Joe, Dec 2), so booking never scores and never disqualifies.
  - AI chat: Intercom/Drift/Tidio/Crisp/Tawk/Zendesk/HubSpot chat widget, "chatbot".
    No AI chat widget means no AI agent: that is the gap.
  - WhatsApp: wa.me / api.whatsapp.com links
  - email: public mailto addresses found on the site
  - social: Instagram / Facebook profile links
  - English: ratio of English vs Spanish stopwords in visible text; US-facing signals
  - broken/thin: HTTP error, placeholder text, very short content, stale copyright year
  - rating/review count: from `places details --summary` (batched)

Scoring (100% AI agent, Joe Dec 2): the ONLY gap is "no AI agent". A booking form
books; it does not answer questions, send reminders, or cancel in natural language,
and a live-chat widget is not an AI agent. "No booking" is not a gap and scores
nothing. The AI-agent gap is the baseline for every Tier B lead (the script cannot
prove a site runs an AI agent; only the Tier A live check can disprove it), so every
lead carries it. The score ranks leads by the gap plus reachability, substance,
ability to pay, and message volume.
  ai_agent_gap (baseline, every lead): +40
  no_website: +5 (was +15; a business with no website is often the least able to
    pay, so it scores less than a business with a professional site. No website
    is still not a penalty: it still scores positive.)
  good website (fetched OK, not broken/thin): +10 (signals they invest in digital)
  broken_or_thin site: +5
  has online booking: +10 (signals they already spend on software)
  no_english_for_us_facing: +10
  WhatsApp CONFIRMED (wa.me link on the site): +15
  phone present (WhatsApp unconfirmed): +5
  has_public_email: +5
  message volume (reviews): 100+ reviews: +10; 50+ reviews: +5 (a proxy for how
    many inbound messages the business gets; that is the business that needs an agent)
  rating >= 4.5 and reviews >= 20: +15
  rating >= 4.0 and reviews >= 10: +10
  vertical value: dental/legal/clinic/medspa +10; salon/veterinary/auto/home +5;
    restaurant/fitness +0 (a high-value vertical is worth more than a low-value one)
  has_ai_chatbot (the site already runs an AI chatbot): -30 and the gap
    "has_ai_chatbot" (the pitch is wrong for them; they are deprioritized)
  (rating terms are tiebreaks only, never written into drafts)

Also extracted per lead (for the draft and the CRM):
  services: up to 2 services the business lists on its site, so the draft names
    what they actually offer instead of the generic word "services".
  dm_name: the decision-maker's name (Dr. X, or an owner/founder/manager first
    name) found on the site or in the listing, so the draft can greet a person.
  whatsapp_status: confirmed / candidate / none. A candidate number is a phone
    from Maps with no wa.me link, so whether it is on WhatsApp is unproven;
    Tier A must confirm it before anything is sent.
  has_ai_chatbot: the site runs an AI chatbot already.

Usage: python3 gapcheck.py --in candidates.json --out scored.json --top N
"""
import argparse, json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor, as_completed

try:
    import requests
except ImportError:
    requests = None

STRONG_BOOKING = ["calendly", "booksy", "fresha", "square.site/appointments",
                  "acuityscheduling", "setmore", "vagaro", "bookedin", "schedulicity",
                  "app.squareup.com/appointments", "online-booking", "onlinebooking"]
WEAK_BOOKING = ["book now", "book an appointment", "book online", "reservar",
                "agenda una cita", "reserva en linea", "reserva en línea", "book a visit"]
CHAT_SIGNALS = ["intercom", "drift.com", "tidio", "crisp.chat", "tawk.to",
                "livechat", "chatbot", "zendesk", "hubspot", "messenger.com",
                "smartsupp", "jivochat", "purechat"]
# AI chatbot platforms and phrases. A live-chat widget is NOT an AI agent, but
# an actual AI chatbot IS one, so a site running one makes the pitch wrong
# ("you don't have an AI assistant" is false). Detected separately from
# CHAT_SIGNALS so the score can penalize it and the draft can be withheld.
# Added Dec 2, 2026 (critique fix).
AI_CHATBOT_SIGNALS = ["manychat", "chatfuel", "landbot", "botpress", "rasa",
                      "dialogflow", "ada.cx", "forethought", "ultimate.ai",
                      "yellow.ai", "kore.ai", "boost.ai", "cognigy",
                      "chatbot", "ai assistant", "virtual assistant",
                      "ai agent", "automated assistant", "ask our ai",
                      "powered by ai"]
# Common services per vertical, as (English, Spanish) pairs. Used to give each
# draft one specific detail: the offer names the services the business actually
# lists on its site instead of the generic word "services". Only the top 2
# matched services are used. Added Dec 2, 2026 (critique fix: drafts were a
# mail merge with no specific detail).
SERVICES = {
    "dental": [("implants", "implantes"), ("orthodontics", "ortodoncia"),
               ("braces", "brackets"), ("whitening", "blanqueamiento"),
               ("veneers", "carillas"), ("root canal", "endodoncia"),
               ("cleaning", "limpieza"), ("crowns", "coronas"),
               ("dentures", "dentaduras"), ("extraction", "extracción")],
    "salon": [("haircut", "corte"), ("coloring", "coloración"),
              ("balayage", "balayage"), ("keratin", "keratina"),
              ("manicure", "manicura"), ("pedicure", "pedicura"),
              ("extensions", "extensiones"), ("styling", "peinado"),
              ("blowout", "secado"), ("braids", "trenzas")],
    "restaurant": [("breakfast", "desayuno"), ("lunch", "almuerzo"),
                   ("dinner", "cena"), ("brunch", "brunch"),
                   ("catering", "catering"), ("delivery", "entrega"),
                   ("takeaway", "para llevar"), ("reservations", "reservas")],
    "auto": [("oil change", "cambio de aceite"), ("brake repair", "reparación de frenos"),
             ("tire rotation", "rotación de llantas"), ("alignment", "alineación"),
             ("diagnostics", "diagnóstico"), ("transmission", "transmisión"),
             ("engine repair", "reparación de motor"), ("battery", "batería")],
    "veterinary": [("vaccination", "vacunación"), ("surgery", "cirugía"),
                   ("grooming", "estética"), ("boarding", "hospedaje"),
                   ("dental cleaning", "limpieza dental"), ("checkup", "revisión")],
    "clinic": [("consultation", "consulta"), ("checkup", "revisión"),
               ("lab tests", "análisis"), ("ultrasound", "ecografía"),
               ("vaccination", "vacunación"), ("physical therapy", "fisioterapia")],
    "medspa": [("botox", "botox"), ("fillers", "rellenos"),
               ("laser", "láser"), ("facial", "facial"),
               ("chemical peel", "peeling"), ("microneedling", "microneedling"),
               ("body contouring", "contorno corporal")],
    "home": [("plumbing", "plomería"), ("electrical", "electricidad"),
             ("hvac", "aire acondicionado"), ("roofing", "techo"),
             ("pest control", "control de plagas"), ("cleaning", "limpieza"),
             ("landscaping", "jardinería"), ("painting", "pintura")],
    "legal": [("consultation", "consulta"), ("divorce", "divorcio"),
              ("immigration", "inmigración"), ("injury", "lesiones"),
              ("contracts", "contratos"), ("wills", "testamentos")],
    "fitness": [("personal training", "entrenamiento personal"), ("yoga", "yoga"),
                ("pilates", "pilates"), ("crossfit", "crossfit"),
                ("spinning", "spinning"), ("martial arts", "artes marciales"),
                ("dance", "baile"), ("membership", "membresía")],
    # New verticals (Dec 5, 2026) for the 450 specific types that fit none of
    # the original 10.
    "professional": [("consultation", "consulta"), ("tax preparation", "preparación de impuestos"),
                     ("bookkeeping", "contabilidad"), ("design", "diseño"),
                     ("marketing", "marketing"), ("web design", "diseño web"),
                     ("translation", "traducción"), ("recruiting", "reclutamiento"),
                     ("coaching", "coaching"), ("audit", "auditoría")],
    "education": [("tutoring", "tutoría"), ("lessons", "lecciones"),
                  ("classes", "clases"), ("courses", "cursos"),
                  ("training", "capacitación"), ("enrollment", "inscripción"),
                  ("certification", "certificación")],
    "pet": [("grooming", "estética"), ("boarding", "hospedaje"),
            ("training", "entrenamiento"), ("daycare", "guardería"),
            ("sitting", "cuidado")],
    "hospitality": [("rooms", "habitaciones"), ("tours", "tours"),
                    ("tastings", "degustaciones"), ("events", "eventos"),
                    ("booking", "reserva"), ("amenities", "amenidades")],
    "retail": [("repairs", "reparaciones"), ("fittings", "pruebas"),
               ("custom orders", "pedidos personalizados"), ("delivery", "entrega"),
               ("alterations", "arreglos")],
    "events": [("weddings", "bodas"), ("parties", "fiestas"),
               ("venue rental", "renta de salón"), ("photography", "fotografía"),
               ("catering", "catering"), ("planning", "planificación")],
}
# Vertical value tier: what a client in this vertical is worth. A dental clinic
# or a law firm is worth more than a car wash, so the score ranks them higher.
# Added Dec 2, 2026 (critique fix: the score treated all verticals equally).
VERTICAL_VALUE = {
    "dental": 10, "legal": 10, "clinic": 10, "medspa": 10,
    "salon": 5, "veterinary": 5, "auto": 5, "home": 5,
    "restaurant": 0, "fitness": 0,
    # New verticals (Dec 5, 2026): professional firms pay like legal (+10);
    # education, pet, and events are mid-value (+5); hospitality and retail
    # are low-value (+0), like restaurant and fitness.
    "professional": 10, "education": 5, "pet": 5, "events": 5,
    "hospitality": 0, "retail": 0,
}

def extract_dm_name(text, name="", description=""):
    """Find the decision-maker's name in the site text, the Maps name, or the
    description. Returns the greeting form ("Dr. Smith" or "John") or None.
    Patterns: "Dr. <Name>", "Owner: <Name>", "Founder <Name>", "Manager <Name>",
    "Director <Name>", "Contact <Name>", "Meet Dr. <Name>". The first match
    wins. A name is 1-3 capitalized words; a business name is not a person, so
    a match must follow one of the role words above. Business-type words
    (Dental, Clinic, Salon, etc.) are stripped from the end of a matched name:
    "Dr. Carlos Ruiz Dental" is Dr. Ruiz, not Dr. Dental. Added Dec 2, 2026
    (critique fix: drafts opened "Hi team at" because no DM was ever found)."""
    BUSINESS_WORDS = {"dental", "dentist", "clinic", "clinica", "salon", "saloon",
                      "spa", "medspa", "restaurant", "cafe", "coffee", "bakery",
                      "auto", "garage", "gym", "fitness", "yoga", "pilates",
                      "veterinary", "vet", "legal", "law", "medical", "center",
                      "centre", "studio", "shop", "store", "pharmacy",
                      # Riffa run, Dec 4, 2026: "Dr. Mohamed Alolayan
                      # Orthodontics and Dental Center" produced the DM
                      # "Dr. Orthodontics" (the specialty noun was not in
                      # BUSINESS_WORDS, so clean_parts kept it as the last
                      # part). Specialty nouns are business words too.
                      "orthodontics", "orthodontic", "endodontics",
                      "periodontics", "prosthodontics", "chiropractic",
                      "physiotherapy", "dermatology", "ophthalmology",
                      "cardiology", "neurology", "pediatrics"}
    # Words that are not a person's name, so a match like "Contact Us" or
    # "Contact Our Team" is not taken as a DM name.
    NOT_A_NAME = {"us", "me", "our", "the", "a", "an", "for", "to", "with",
                  "your", "my", "we", "they", "it", "this", "that", "more",
                  "get", "book", "call", "visit", "see", "learn", "find",
                  "home", "about", "services", "contact", "team", "today",
                  "now", "online", "free", "new"}
    # Site-chrome words the extractor picked up as names during the Dec 2 Mexico
    # run ("Select", "English", "Language", "Info", "Welcome", "Studio",
    # "Financing", "Form", "Schedule", "Promotions", "Dr. Advisor", "Dr. Lead",
    # "Dr. There", "Dr. Hola", "Envato", "Map", "Yoga", "Prices", "Funnel",
    # "Facials", "Office", "Exceptional", "Dr. Iv", "Dr. Ju"). A match whose
    # name word is one of these is rejected. Added Dec 3, 2026.
    # Extended Dec 3, 2026 (Abu Dhabi run): the extractor also picked up
    # specialty/role words ("Dr. Specialist", "Dr. Cosmetic", "Dr. Founder",
    # "Dr. Animals", "Dr. Chief"), contact chrome ("Phone", "Number", "Visa",
    # "Fees", "View", "Facebook", "Whats", "Join", "Licensed") as DM names.
    # ~37 of 120 DM names in the Abu Dhabi top 500 were junk of this kind.
    # Extended Dec 4, 2026 (Sharjah run 2): 34 of 77 DM names in the top 400
    # were junk of the same family: more Dr. specialty/role words ("Dr.
    # Clinics", "Dr. Consultant", "Dr. First", "Dr. General", "Dr. No",
    # "Dr. Organic", "Dr. Orthopedic", "Dr. Pediatric", "Dr. Physician",
    # "Dr. Specialized") and site-chrome single words from the owner/contact
    # pattern ("Copyright", "Career", "Review", "Reserve", "Réserver",
    # "Toggle", "Hello", "Request", "Quick", "Make", "One", "King", "Dubai",
    # "Al" from a business name, "Founded", "Property", "Lenses", "Sensei",
    # "Attractive", "Authentic", "Buy").
    # Extended Dec 4, 2026 (Doha run): the extractor picked up site-chrome
    # words the Dec 3 blocklist missed ("Hi Terms", "Hi Franchise",
    # "Hi Locations", "Hi Feedback", "Hi Reservations", "Hi Dr. Departments",
    # "Hi Qatari", "Hi Effective", "Hi Longevity", "Hi Slider", "Hi Tea",
    # "Hi Dr. Orthodontist") on 14 Doha rows, all fixed in the sheet. Added
    # here with similar footer/nav chrome ("Privacy", "Cookie", "Sitemap",
    # "Careers", "Subscribe", "Newsletter", "Reception", "Vendor", "Message",
    # "Plus", "Hot") so no future draft greets a chrome word.
    CHROME_WORDS = {"select", "english", "language", "info", "welcome", "studio",
                    "financing", "form", "schedule", "promotions", "advisor",
                    "lead", "there", "hola", "envato", "map", "yoga", "prices",
                    "funnel", "facials", "office", "exceptional", "iv", "ju",
                    "menu", "search", "login", "signin", "signup", "email",
                    "address", "hours", "open", "closed", "reviews", "photos",
                    "videos", "gallery", "blog", "news", "faqs", "faq",
                    "phone", "number", "visa", "fees", "view", "facebook",
                    "whatsapp", "whats", "join", "licensed", "specialist",
                    "cosmetic", "aesthetic", "implantology", "dermatologist",
                    "animals", "chief", "head", "founder", "skip", "dr",
                    "consultant", "general", "first", "no", "organic",
                    "orthopedic", "pediatric", "physician", "specialized",
                    "practitioner", "surgeon", "surgery", "therapy",
                    "therapist", "treatment", "treatments", "care", "health",
                    "clinics", "centers", "centres", "doctor", "doctors",
                    "expert", "experts", "radiology", "copyright", "career",
                    "request", "review", "toggle", "hello", "reserve",
                    "reserver", "réserver", "make", "quick", "one", "king",
                    "dubai", "al", "founded", "property", "lenses", "sensei",
                    "attractive", "authentic", "buy", "log",
                    "terms", "franchise", "location", "locations", "feedback",
                    "reservation", "reservations", "privacy", "cookie",
                    "cookies", "sitemap", "careers", "subscribe",
                    "newsletter", "departments", "department", "orthodontist",
                    "longevity", "slider", "tea", "reception", "vendor",
                    "message", "plus", "hot", "effective", "qatari",
                    # Al Rayyan audit, Dec 4, 2026: "Hi Dr. Follow" (site
                    # "Follow us" chrome) and "Hi Dr. Chairman" (a role word).
                    "follow", "chairman",
                    # Al Wakrah audit, Dec 4, 2026: "Hi Luxury" (Aadhira
                    # Beauty Salon site chrome), "Hi Tel" (Kings Dental
                    # Center "Tel:" label), "Hi Master" (Alpha Tigers
                    # "Master" title). None is a person's name.
                    "luxury", "tel", "master",
                    # Manama audit, Dec 4, 2026: "Hi Simplicity" (Asteria
                    # Bahrain site tagline), "Hi Innovative" (Fermob Bahrain
                    # site chrome), "Hi Enquiry" (Nahdi Mandi contact
                    # chrome). None is a person's name.
                    "simplicity", "innovative", "enquiry",
                    # Singapore audit, Dec 5, 2026: "Hi Professional"
                    # (Singapore Carpet Cleaning site chrome: "Professional
                    # Carpet Cleaning" matched as a name). A generic
                    # service adjective, not a person's name.
                    "professional",
                    # Singapore audit, Dec 5, 2026 (continued): the DM
                    # extractor greeted chrome/role/generic words on ~40
                    # rows. None is a person's name: "Dr. Prof" (a title),
                    # "Dr. Invisible" (from Invisalign), "Dr. Director"
                    # (a role), "Dr. Conditions" / "Dr. Clients" (generic
                    # words), "Submit" / "Information" / "Close" /
                    # "Appointments" / "Overview" / "Describe" / "Booking"
                    # / "Scroll" / "Order" (site chrome), "Dr. Foot" (a
                    # body part), "Driving" (from the business name),
                    # "Dr. Special" / "Dr. Clinical" (generic adjectives),
                    # "Dr. Veterinarian" (a role), "Gleneagles" (a
                    # hospital name), "Events" / "Products" (site chrome),
                    # "Dr. Ratio" (a generic word), "Industrial" /
                    # "Divorce" / "Previous" / "Guarantee" / "Part" /
                    # "Creator" / "November" (a month) / "Client" /
                    # "Singapore" (the city) / "Lens" (a product word).
                    "prof", "invisible", "director", "conditions",
                    "clients", "submit", "foot", "driving",
                    "information", "close", "special", "appointments",
                    "veterinarian", "clinical", "gleneagles", "events",
                    "ratio", "overview", "industrial", "divorce",
                    "previous", "guarantee", "part", "creator",
                    "november", "order", "describe", "client",
                    "booking", "scroll", "singapore", "products",
                    "lens",
                    # London audit, Dec 5, 2026 (19-city run): the DM
                    # extractor greeted site-chrome words on 11 rows:
                    # "Sign" (Sign in), "Mobile" (Mobile menu), "London"
                    # (the city), "Click" (Click here), "Selection"
                    # (Select dropdown), "Direction" (Directions),
                    # "Keep" (Keep...), "Members" (Members area), "Let"
                    # (Let us...), "Dr. Medispa" (the business type).
                    # None is a person's name.
                    "sign", "mobile", "london", "click", "selection",
                    "direction", "directions", "keep", "members",
                    "member", "let", "medispa",
                    # Toronto audit, Dec 5, 2026 (19-city run): the DM
                    # extractor greeted site-chrome/role/generic words on
                    # 37 appended rows ("Hi Dr. Unit", "Hi Dr.
                    # Chiropractor", "Hi Evolve", "Hi Plan", "Hi Homepage",
                    # "Hi Toronto", "Hi Veterinary", "Hi Dr. Rehab",
                    # "Hi Canadian", "Hi Masterclasses", "Hi Dr. Montreal",
                    # "Hi Help", "Hi Dr. Kanata", "Hi Oakville",
                    # "Hi Testimonials", "Hi Offers", "Hi Teeth",
                    # "Hi Dr. Facial", "Hi Work", "Hi Top",
                    # "Hi Dr. Dentistry", "Hi Up", "Hi Dr. Owner", "Hi If",
                    # "Hi Dr. Neuroscientist", "Hi Confidentiality",
                    # "Hi Featured", "Hi Guides", "Hi Dr. Practice",
                    # "Hi Gate", "Hi Estimate", "Hi Project", "Hi Dr. Anti",
                    # "Hi Consortia"). None is a person's name.
                    "unit", "chiropractor", "evolve", "plan", "homepage",
                    "toronto", "veterinary", "rehab", "canadian",
                    "masterclasses", "masterclass", "montreal", "help",
                    "kanata", "oakville", "testimonials", "testimonial",
                    "offers", "offer", "teeth", "tooth", "facial",
                    "work", "top", "dentistry", "up", "owner", "if",
                    "neuroscientist", "confidentiality", "featured",
                    "guides", "guide", "practice", "gate", "estimate",
                    "project", "anti", "consortia", "consortium",
                    # Bahrain audit, Dec 5, 2026 (19-city run): the DM
                    # extractor greeted site-chrome/role/generic words on
                    # 8 appended rows ("Hi Dr. Urology", "Hi Every",
                    # "Hi Dr. Healthcare", "Hi Facilities", "Hi Dr. Eye",
                    # "Hi Art", "Hi Late", "Hi Social"). None is a
                    # person's name.
                    "urology", "every", "healthcare", "facilities",
                    "facility", "eye", "art", "late", "social",
                    # Vancouver/Calgary audit, Dec 5, 2026 (19-city run):
                    # the DM extractor greeted site-chrome/role/generic
                    # words on 47 appended rows ("Hi Cart", "Hi Slide",
                    # "Hi Enquiries", "Hi Dr. Homeowner", "Hi Travel",
                    # "Hi Dr. Meet", "Hi Dr. Vancouver", "Hi Dr. Why",
                    # "Hi Dr. Upon", "Hi Concept", "Hi Appstore",
                    # "Hi Reach", "Hi Dr. Inc", "Hi Linkedin", "Hi Media",
                    # "Hi Dr. Chinese", "Hi Dr. Service", "Hi Laser",
                    # "Hi Spec", "Hi Dr. Suite", "Hi Polestar",
                    # "Hi Dr. Fotona", "Hi Jobs", "Hi Calgary",
                    # "Hi Dr. Joke", "Hi Send", "Hi Start", "Hi Victoria",
                    # "Hi Instagram", "Hi Most", "Hi Memberships",
                    # "Hi Area", "Hi Focus", "Hi Is", "Hi Canada",
                    # "Hi Method", "Hi Inquire", "Hi Shopping"). None is
                    # a person's name.
                    "cart", "slide", "enquiries", "enquiry", "homeowner",
                    "travel", "meet", "vancouver", "why", "upon",
                    "concept", "appstore", "reach", "inc", "linkedin",
                    "media", "chinese", "service", "laser", "spec",
                    "suite", "polestar", "fotona", "jobs", "calgary",
                    "joke", "send", "start", "victoria", "instagram",
                    "most", "memberships", "membership", "area", "focus",
                    "is", "canada", "method", "inquire", "shopping",
                    # South Africa audit, Dec 5, 2026 (19-city run): the
                    # DM extractor greeted site-chrome/role/generic words
                    # on 58 appended rows ("Hi Looking", "Hi Chairs",
                    # "Hi Freelance", "Hi Build", "Hi Payments",
                    # "Hi Mineral", "Hi Safety", "Hi Person", "Hi Cosmic",
                    # "Hi Shop", "Hi Dr. Member", "Hi Apply", "Hi Window",
                    # "Hi Generator", "Hi Latest", "Hi Electrical",
                    # "Hi Powered", "Hi Licleaner", "Hi Listen",
                    # "Hi Stylist", "Hi Dr. Cape", "Hi Natural", "Hi Some",
                    # "Hi Specialists", "Hi Stellar", "Hi South", "Hi In",
                    # "Hi Award", "Hi Reseller", "Hi All",
                    # "Hi Residential", "Hi Operated", "Hi Gutter",
                    # "Hi Be", "Hi Experience", "Hi Afro", "Hi Rent",
                    # "Hi Nutritional", "Hi Download", "Hi Focus",
                    # "Hi Turism", "Hi Intelligence", "Hi Loading",
                    # "Hi Ms", "Hi Gifting", "Hi Press", "Hi Smile",
                    # "Hi Resolution", "Hi Enjoy", "Hi Dr. Engaged",
                    # "Hi Smarter", "Hi Topaz", "Hi Suite", "Hi Reach",
                    # "Hi Support"). None is a person's name.
                    "looking", "chairs", "freelance", "build", "payments",
                    "mineral", "safety", "person", "cosmic", "shop",
                    "apply", "window", "generator", "latest",
                    "electrical", "powered", "licleaner", "listen",
                    "stylist", "cape", "natural", "some", "specialists",
                    "stellar", "south", "in", "award", "reseller",
                    "all", "residential", "operated", "gutter", "be",
                    "experience", "afro", "rent", "nutritional",
                    "download", "turism", "intelligence", "loading",
                    "ms", "gifting", "press", "smile", "resolution",
                    "enjoy", "engaged", "smarter", "topaz", "support",
                    # Kuala Lumpur audit, Dec 5, 2026 (19-city run): the
                    # DM extractor greeted site-chrome/role/generic words
                    # on 14 appended rows ("Hi Guides", "Hi Sign",
                    # "Hi Countries", "Hi Advocates", "Hi Audit",
                    # "Hi Updating", "Hi Fast", "Hi Walkabout",
                    # "Hi Centre", "Hi Pernod", "Hi Shins", "Hi Sales",
                    # "Hi Account", "Hi Enlightenment"). None is a
                    # person's name.
                    "countries", "advocates", "audit", "updating",
                    "fast", "walkabout", "centre", "pernod", "shins",
                    "sales", "account", "enlightenment", "guides",
                    # Penang audit, Dec 5, 2026 (19-city run): the DM
                    # extractor greeted site-chrome/role/generic words
                    # on 9 appended rows ("Hi Art", "Hi Looking",
                    # "Hi Sales", "Hi Web", "Hi Penang", "Hi On",
                    # "Hi Investigator", "Hi Samsung", "Hi Migration").
                    # None is a person's name.
                    "web", "penang", "on", "investigator", "samsung",
                    "migration",
                    # Auckland audit, Dec 5, 2026 (19-city run): the DM
                    # extractor greeted site-chrome/role/generic words
                    # on 11 appended rows ("Hi Sales", "Hi Media",
                    # "Hi Since", "Hi Dr. Complex", "Hi Dr. Lymphatic",
                    # "Hi Dr. Aspect", "Hi Returns", "Hi Tyres",
                    # "Hi Self", "Hi Check", "Hi Starry"). None is a
                    # person's name.
                    "since", "complex", "lymphatic", "aspect", "returns",
                    "tyres", "self", "check", "starry",
                    # Wellington audit, Dec 5, 2026 (19-city run): the DM
                    # extractor greeted site-chrome/role/generic words
                    # on 31 appended rows ("Hi Sign", "Hi Account" x2,
                    # "Hi Testimonials" x2, "Hi Membership", "Hi Mobile",
                    # "Hi Discover", "Hi Beauty", "Hi Pregnancy",
                    # "Hi Handy", "Hi Main", "Hi Roofing", "Hi Sector",
                    # "Hi Freephone", "Hi Bsc", "Hi Sound", "Hi What",
                    # "Hi Wellington", "Hi Two", "Hi Try", "Hi Consulting",
                    # "Hi Edu", "Hi Suntamers", "Hi Mail", "Hi Dr. Explains",
                    # "Hi Capital", "Hi Bespoke", "Hi Eco", "Hi Attention",
                    # "Hi Architects"). None is a person's name.
                    "discover", "beauty", "pregnancy", "handy", "main",
                    "roofing", "sector", "freephone", "bsc", "sound",
                    "what", "wellington", "two", "try", "consulting",
                    "edu", "suntamers", "mail", "explains", "capital",
                    "bespoke", "eco", "attention", "architects",
                    # Christchurch audit, Dec 5, 2026 (19-city run): the DM
                    # extractor greeted site-chrome/role/generic words
                    # on 32 appended rows ("Hi Press", "Hi Layer",
                    # "Hi Dr. Invisalign", "Hi Become", "Hi Dr. Affiliation",
                    # "Hi Go", "Hi Dr. Dermatitis", "Hi Discreet",
                    # "Hi Auckland", "Hi How", "Hi App", "Hi Christchurch" x2,
                    # "Hi Company", "Hi Design", "Hi Deep", "Hi Technico",
                    # "Hi Employment", "Hi Diamond", "Hi Give", "Hi Dare",
                    # "Hi Day", "Hi Customer", "Hi Details", "Hi Excellence",
                    # "Hi When", "Hi Dr. Drawing", "Hi Whakap", "Hi Clear",
                    # "Hi Bird", "Hi Copyrights", "Hi Security"). None is a
                    # person's name.
                    "layer", "invisalign", "become", "affiliation", "go",
                    "dermatitis", "discreet", "auckland", "how", "app",
                    "christchurch", "company", "design", "deep", "technico",
                    "employment", "diamond", "give", "dare", "day",
                    "customer", "details", "excellence", "when", "drawing",
                    "whakap", "whakapapa", "clear", "bird", "copyrights",
                    "security",
                    # Sydney audit, Dec 5, 2026 (19-city run): the DM
                    # extractor greeted site-chrome/role/generic words
                    # on 40 appended rows ("Hi Media", "Hi How",
                    # "Hi Sydney" x8, "Hi Individuals", "Hi Dr. Aligners",
                    # "Hi Neck", "Hi Family", "Hi Dr. Vasectomy",
                    # "Hi Dr. Immunology", "Hi Dr. Female",
                    # "Hi Dr. Gastroenterology", "Hi Dr. From", "Hi Tree",
                    # "Hi Tatler", "Hi Dr. Specialise", "Hi Repairs",
                    # "Hi Forms", "Hi Bookings", "Hi Adult", "Hi Dr. Adj",
                    # "Hi Dr. Sydney", "Hi Exclusive", "Hi Weekly",
                    # "Hi Qualified", "Hi Ethos", "Hi Retractable",
                    # "Hi Dr. Managing", "Hi Tax", "Hi Dr. Bankstown",
                    # "Hi Michelin", "Hi Current", "Hi Best", "Hi Bridal").
                    # None is a person's name.
                    "sydney", "individuals", "aligners", "neck", "family",
                    "tree", "tatler", "vasectomy", "immunology", "female",
                    "gastroenterology", "from", "specialise", "repairs",
                    "forms", "bookings", "adult", "adj", "exclusive",
                    "weekly", "qualified", "ethos", "retractable",
                    "managing", "tax", "bankstown", "michelin", "current",
                    "best", "bridal",
                    # Melbourne audit, Dec 5, 2026 (19-city run): the DM
                    # extractor greeted site-chrome/role/generic words
                    # on 32 appended rows ("Hi Details", "Hi Meet",
                    # "Hi Memberships", "Hi Residential", "Hi Family",
                    # "Hi Why", "Hi Any", "Hi Dr. Growth", "Hi Referrers",
                    # "Hi Providing", "Hi Foundations", "Hi Adelaide",
                    # "Hi Unfairly", "Hi Connect", "Hi Mandarin",
                    # "Hi Bounce", "Hi Rooms", "Hi Dr. Melbourne",
                    # "Hi Dr. Curtain", "Hi Recommended", "Hi Available",
                    # "Hi Frosted", "Hi Caravan", "Hi Milano", "Hi Have",
                    # "Hi Dr. Medico", "Hi Customised", "Hi Dr. Melanoma",
                    # "Hi Australia" x2, "Hi Upholstery", "Hi Level").
                    # None is a person's name.
                    "any", "growth", "referrers", "providing",
                    "foundations", "adelaide", "unfairly", "connect",
                    "mandarin", "bounce", "rooms", "melbourne", "curtain",
                    "recommended", "available", "frosted", "caravan",
                    "milano", "have", "medico", "customised", "melanoma",
                    "australia", "upholstery", "level",
                    # Brisbane audit, Dec 5, 2026 (19-city run): the DM
                    # extractor greeted site-chrome/role/generic words
                    # on 33 appended rows ("Hi Bookings", "Hi Transcen",
                    # "Hi Brisbane" x5, "Hi Eat", "Hi Ph", "Hi La",
                    # "Hi Complimentary", "Hi Need", "Hi Right",
                    # "Hi Dr. Surgical", "Hi North", "Hi Shogun",
                    # "Hi Drop", "Hi Dr. Patient", "Hi Dr. Oral",
                    # "Hi Dr. Brisbane", "Hi Juniors", "Hi Bizum",
                    # "Hi Browse", "Hi Feel", "Hi Bar", "Hi Inspections",
                    # "Hi Icon", "Hi Criminal", "Hi International",
                    # "Hi Winter", "Hi Commercial", "Hi Flooring",
                    # "Hi Back"). None is a person's name.
                    "transcen", "brisbane", "eat", "ph", "la",
                    "complimentary", "need", "right", "surgical",
                    "north", "shogun", "drop", "patient", "oral",
                    "juniors", "bizum", "browse", "feel", "bar",
                    "inspections", "icon", "criminal", "international",
                    "winter", "commercial", "flooring", "back",
                    # Manchester audit, Dec 5, 2026 (19-city run): the DM
                    # extractor greeted site-chrome/role/generic words
                    # on 25 appended rows ("Hi File", "Hi Dr. Principle",
                    # "Hi Dr. Enlighten", "Hi Just", "Hi Fig", "Hi Rewards",
                    # "Hi Passionate", "Hi Mr", "Hi Dr. Posted", "Hi Pay",
                    # "Hi Who", "Hi Fractory", "Hi Room", "Hi Ex",
                    # "Hi Acquisitions", "Hi Report", "Hi Manchester",
                    # "Hi Notary", "Hi Use", "Hi Maps", "Hi Offering",
                    # "Hi Mailing", "Hi Sparring", "Hi Thats", "Hi Courses").
                    # None is a person's name.
                    "file", "principle", "enlighten", "just", "fig",
                    "rewards", "passionate", "mr", "posted", "pay",
                    "who", "fractory", "room", "ex", "acquisitions",
                    "report", "manchester", "notary", "use", "maps",
                    "offering", "mailing", "sparring", "thats", "courses",
                    # Birmingham audit, Dec 5, 2026 (19-city run): the DM
                    # extractor greeted site-chrome/role/generic words
                    # on 26 appended rows ("Hi Dr. Peels", "Hi Women",
                    # "Hi Clima" x2, "Hi Warranty", "Hi Dr. Miss", "Hi Aero",
                    # "Hi Dr. Good", "Hi Dr. Private", "Hi Prospectus",
                    # "Hi Thai", "Hi Read", "Hi Trusted", "Hi Quote",
                    # "Hi Podiatrist", "Hi Conserving", "Hi Birmingham" x2,
                    # "Hi Country", "Hi Enquire", "Hi Lamouraevents",
                    # "Hi Dr. Written", "Hi Leaders", "Hi Kore", "Hi Lets",
                    # "Hi Growing"). None is a person's name.
                    "peels", "women", "clima", "warranty", "miss",
                    "aero", "good", "private", "prospectus", "thai",
                    "read", "trusted", "quote", "podiatrist",
                    "conserving", "birmingham", "country", "enquire",
                    "lamouraevents", "written", "leaders", "kore",
                    "lets", "growing",
                    # London top-up audit, Dec 5, 2026 (19-city run): the DM
                    # extractor greeted site-chrome/role/generic words on
                    # 28 appended rows ("Hi Wembley", "Hi Dr. Areas",
                    # "Hi Vietnam", "Hi Real", "Hi Dr. Hair", "Hi Retreat",
                    # "Hi Hi", "Hi Come", "Hi Count", "Hi Checklists",
                    # "Hi Salary", "Hi Bringing", "Hi Centurion",
                    # "Hi Psychoeducation", "Hi Transform", "Hi Remove",
                    # "Hi Refund", "Hi Replacement", "Hi Personal",
                    # "Hi Simple", "Hi Serious", "Hi Expertise",
                    # "Hi Glovers", "Hi Classes", "Hi Do", "Hi Shipbrokers",
                    # "Hi Live", "Hi Professionally"). None is a person's name.
                    "wembley", "areas", "vietnam", "real", "hair",
                    "retreat", "hi", "come", "count", "checklists",
                    "salary", "bringing", "centurion", "psychoeducation",
                    "transform", "remove", "refund", "replacement",
                    "personal", "simple", "serious", "expertise",
                    "glovers", "classes", "do", "shipbrokers", "live",
                    "professionally",
                    # Vancouver top-up audit, Dec 5, 2026 (19-city run):
                    # the DM extractor greeted site-chrome/role/generic
                    # words on 38 appended rows ("Hi Training",
                    # "Hi Dr. Optometrist", "Hi Whether", "Hi You",
                    # "Hi Student", "Hi Grooming", "Hi Props", "Hi Prev",
                    # "Hi Dr. Otolaryngology", "Hi Covid", "Hi Resources",
                    # "Hi Ordering", "Hi Foundry", "Hi Are",
                    # "Hi Recruitment", "Hi Data", "Hi Captain",
                    # "Hi Recent", "Hi Code", "Hi Hotline", "Hi Dr. Man",
                    # "Hi Or", "Hi Dr. Naturopathic", "Hi Dr. Process",
                    # "Hi Popular", "Hi Complete", "Hi Same", "Hi City",
                    # "Hi Western", "Hi Dr. Turn", "Hi Payment",
                    # "Hi Dr. Trustindex", "Hi Legacy", "Hi Space",
                    # "Hi Waterfall", "Hi Construction", "Hi Folder",
                    # "Hi Bursaries"). None is a person's name.
                    "training", "optometrist", "whether", "you",
                    "student", "grooming", "props", "prev",
                    "otolaryngology", "covid", "resources", "ordering",
                    "foundry", "are", "recruitment", "data", "captain",
                    "recent", "code", "hotline", "man", "or",
                    "naturopathic", "process", "popular", "complete",
                    "same", "city", "western", "turn", "payment",
                    "trustindex", "legacy", "space", "waterfall",
                    "construction", "folder", "bursaries"}
    def _is_business_word(w):
        # A business-type word, singular or plural ("Clinics" is a clinic).
        lw = w.lower()
        return lw in BUSINESS_WORDS or (lw.endswith("s") and lw[:-1] in BUSINESS_WORDS)
    def clean_parts(parts):
        # Drop trailing business-type words; drop the match if nothing is left.
        while parts and _is_business_word(parts[-1]):
            parts = parts[:-1]
        return parts
    hay = f"{text} {name} {description}"
    # Unicode-aware name pattern: [A-Z][a-z]+ truncates accented names
    # ("Martínez" -> "Dr. Mart", "José" -> "Dr. Jos", "Bernés" -> "Dr. Bern").
    # The ranges below cover accented Latin capitals and lowercase. Fixed Dec 3, 2026.
    UP = "A-ZÀ-ÖØ-Þ"
    LO = "a-zà-öø-ÿ"
    m = re.search(r"Dr\.?\s+([" + UP + r"][" + LO + r"]+(?:\s+[" + UP + r"][" + LO + r"]+){0,2})", hay)
    if m:
        parts = clean_parts(m.group(1).split())
        # Reject when ANY part is a non-name or chrome word, not just the
        # last one: "Dr. Specialist Smith" is not Dr. Smith. Fixed Dec 3,
        # 2026 (Abu Dhabi run: "Dr. Specialist" etc. passed the old
        # parts[-1]-only check).
        if parts and all(p.lower() not in NOT_A_NAME and p.lower() not in CHROME_WORDS for p in parts):
            return f"Dr. {parts[-1]}"
    m = re.search(r"(?i:owner|founder|manager|director|contact|meet)\s*:?\s*(?:is\s+)?([" + UP + r"][" + LO + r"]+(?:\s+[" + UP + r"][" + LO + r"]+){0,2})", hay)
    if m:
        parts = clean_parts(m.group(1).split())
        if parts and all(p.lower() not in NOT_A_NAME and p.lower() not in CHROME_WORDS for p in parts):
            return parts[0]
    return None

def extract_services(text, vertical):
    """Return up to 2 services the business lists on its site, as (en, es)
    pairs, matched against the vertical's service list. Order follows the
    SERVICES list, not frequency, so the most standard services come first.
    Added Dec 2, 2026 (critique fix: the offer named only the generic word
    "services")."""
    low = (text or "").lower()
    found = []
    for en, es in SERVICES.get(vertical, []):
        if en in low or es in low:
            found.append((en, es))
        if len(found) >= 2:
            break
    return found
PLACEHOLDER = ["under construction", "coming soon", "lorem ipsum", "sitio en construccion",
               "sitio en construcción", "proximamente", "próximamente", "page not found",
               "404 not found", "error 404", "domain for sale", "this domain"]
EN_STOP = set("the and of to a in is you that it he was for on are as with his they i at be this have from or one had by word but not what all were we when your can said there use an each which she do how their if will up other about out many then them these so some her would make like him into time has look two more write go see number no way could people my than first water been call who oil its now find long down day did get come made may part".split())
ES_STOP = set("de la que el en y a los del se las por un para con no una su al lo como mas pero sus le ya o esto mi que qué sin sobre también me hasta hay donde quien desde todo nos durante uno les ni contra eso ante ellos e esto mi antes algunos que yo otro otras otra él tanto esa estos mucho quienes nada muchos cual sea entonces tiempo".split())
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
YEAR_RE = re.compile(r"(?:©|copyright|\(c\)|20)(\d{2})", re.I)

HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
           "Accept": "text/html,application/xhtml+xml"}

def visible_text(html):
    html = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
    html = re.sub(r"<[^>]+>", " ", html)
    return re.sub(r"\s+", " ", html).strip()

# Domains that are NOT the business's own website: a link page, a directory
# listing, or a social profile. Fetching one gives text that is not the
# business's own site text, so the English/Spanish ratio measured from it is
# meaningless and must not decide the draft language. Added Dec 3, 2026: the
# Mexico run measured english_ratio from wa.link, Google Business, directory,
# and Twitter URLs. A lead whose website is one of these gets english_ratio
# None, so draft.py falls back to the country rule (Mexico -> Spanish).
NON_SITE_DOMAINS = ("wa.link", "linktr.ee", "linkin.bio", "google.com/maps",
                    "maps.google.", "business.google.com", "facebook.com",
                    "instagram.com", "twitter.com", "x.com", "yelp.com",
                    "tripadvisor", "foursquare.com", "yellowpages", "bbb.org",
                    "m.me", "api.whatsapp.com")

def check_site(url, vertical="", name="", description=""):
    out = {"fetch": "none", "status": None, "strong_booking": False, "weak_booking": False,
           "has_chat": False, "has_ai_chatbot": False, "has_whatsapp": False, "emails": [], "social": [],
           "english_ratio": None, "us_facing": False, "broken": False, "thin": False,
           "stale_year": None, "text_len": 0, "error": "", "services": [], "dm_name": None,
           "whatsapp_number": ""}
    if not url:
        out["fetch"] = "no_url"
        out["dm_name"] = extract_dm_name("", name, description)
        return out
    low_url = (url or "").lower()
    if any(d in low_url for d in NON_SITE_DOMAINS):
        # Not the business's own site: do not measure language or services from
        # it. A wa.link still proves WhatsApp. The DM name comes from the
        # listing name/description only.
        out["fetch"] = "link_page"
        out["has_whatsapp"] = ("wa.me" in low_url) or ("api.whatsapp.com" in low_url) or ("wa.link" in low_url)
        m = WA_RE.search(low_url)
        out["whatsapp_number"] = m.group(1) if m else ""
        out["dm_name"] = extract_dm_name("", name, description)
        return out
    if requests is None:
        out["error"] = "requests not installed"
        return out
    try:
        r = requests.get(url, headers=HEADERS, timeout=12, allow_redirects=True)
        out["status"] = r.status_code
        out["fetch"] = "ok" if r.status_code == 200 else f"http_{r.status_code}"
        if r.status_code != 200:
            out["broken"] = True
            out["dm_name"] = extract_dm_name("", name, description)
            return out
        html = r.text
        low = html.lower()
        text = visible_text(html)
        out["text_len"] = len(text)
        out["strong_booking"] = any(s in low for s in STRONG_BOOKING)
        out["weak_booking"] = any(s in low for s in WEAK_BOOKING)
        out["has_chat"] = any(s in low for s in CHAT_SIGNALS)
        out["has_ai_chatbot"] = any(s in low for s in AI_CHATBOT_SIGNALS)
        out["has_whatsapp"] = ("wa.me" in low) or ("api.whatsapp.com" in low)
        m = WA_RE.search(html)
        out["whatsapp_number"] = m.group(1) if m else ""
        out["services"] = extract_services(text, vertical)
        out["dm_name"] = extract_dm_name(text, name, description)
        out["emails"] = sorted(set(e.lower() for e in EMAIL_RE.findall(html)
                                    if not e.lower().endswith((".png", ".jpg", ".gif", ".webp"))))[:3]
        if "instagram.com/" in low:
            out["social"].append("instagram")
        if "facebook.com/" in low:
            out["social"].append("facebook")
        words = re.findall(r"[a-záéíóúñ]+", text.lower())
        en = sum(1 for w in words if w in EN_STOP)
        es = sum(1 for w in words if w in ES_STOP)
        if en + es >= 10:
            out["english_ratio"] = round(en / (en + es), 2)
        out["us_facing"] = any(s in low for s in ["san diego", "us patients", "u.s. patients",
                                                   "cross-border", "medical tourism", "english spoken",
                                                   "we speak english", "accept us insurance"])
        if any(s in low for s in PLACEHOLDER):
            out["broken"] = True
        if len(text) < 500:
            out["thin"] = True
        years = [int(m.group(1)) for m in YEAR_RE.finditer(html)]
        full_years = [2000 + y for y in years if 0 <= y <= 99]
        if full_years:
            out["stale_year"] = max(full_years)
        return out
    except Exception as e:
        out["fetch"] = "error"
        out["error"] = str(e)[:120]
        out["broken"] = True
        return out

# UAE landline filter. A UAE landline number cannot be on WhatsApp, so it is
# not a WhatsApp candidate. UAE mobile numbers start with 5 after the country
# code (+971 5x) or with 05 in local form. Landlines use area codes 2 (Abu
# Dhabi), 3 (Al Ain), 4 (Dubai), 6 (Sharjah/Ajman/UAQ), 7 (RAK), 9 (Fujairah).
# Verified Dec 2, 2026: four Sharjah +971 6 numbers were checked on WhatsApp
# Web and none was on WhatsApp; the +971 5 numbers were. The four landline
# rows (2000, 2001, 2006, 2010) were removed from the CRM the same day.
# Added Dec 2, 2026 (Joe: "add that quick filter").
# Qatar landline filter. Qatar numbers are +974 + 8 digits. Mobiles start
# with 5, 6, or 7; landlines start with 4. A Qatar landline cannot be on
# WhatsApp, so it is not a WhatsApp candidate. Added Dec 4, 2026 (Doha run).
# Qatar toll-free numbers are 800 XXXX (7 digits) / +974 800 XXXX. A
# toll-free number is not a mobile and cannot be on WhatsApp, so it is
# treated like a landline. Added Dec 4, 2026 (Al Wakrah run: Medfort She
# Clinics' only phone is +974 800 5566).
def is_qatar_tollfree(phone):
    """True if the phone is a Qatar toll-free number, not a mobile."""
    d = re.sub(r"\D", "", phone or "")
    if not d:
        return False
    if d.startswith("974800") and len(d) == 10:
        return True
    if len(d) == 7 and d.startswith("800"):
        return True
    return False

def is_qatar_landline(phone):
    """True if the phone is a Qatar landline, which cannot be on WhatsApp."""
    d = re.sub(r"\D", "", phone or "")
    if not d:
        return False
    if d.startswith("974") and len(d) == 11:
        return d[3] == "4"
    if len(d) == 8 and d[0] in "4567":
        return d[0] == "4"
    return False

# Bahrain landline filter. Bahrain numbers are +973 + 8 digits. Mobiles
# start with 3 or 6; landlines start with 1. A Bahrain landline cannot be
# on WhatsApp, so it is not a WhatsApp candidate. Added Dec 4, 2026
# (Manama run).
def is_bahrain_landline(phone):
    """True if the phone is a Bahrain landline, which cannot be on WhatsApp."""
    d = re.sub(r"\D", "", phone or "")
    if not d:
        return False
    if d.startswith("973") and len(d) == 11:
        return d[3] == "1"
    if len(d) == 8 and d[0] in "136":
        return d[0] == "1"
    return False


# Bahrain toll-free numbers are 800 XXXX (7 digits) / +973 800 XXXX. A
# toll-free number is not a mobile and cannot be on WhatsApp, so it is
# treated like a landline. Added Dec 4, 2026 (Manama run).
def is_bahrain_tollfree(phone):
    """True if the phone is a Bahrain toll-free number, not a mobile."""
    d = re.sub(r"\D", "", phone or "")
    if not d:
        return False
    if d.startswith("973800") and len(d) == 10:
        return True
    if len(d) == 7 and d.startswith("800"):
        return True
    return False


# Hong Kong landline filter. Hong Kong numbers are +852 + 8 digits. Mobiles
# start with 5, 6, or 9; landlines start with 2 or 3. A Hong Kong landline
# cannot be on WhatsApp, so it is not a WhatsApp candidate. Added Dec 5,
# 2026 (Hong Kong ultra-marathon).
def is_hongkong_landline(phone):
    """True if the phone is a Hong Kong landline, which cannot be on WhatsApp."""
    d = re.sub(r"\D", "", phone or "")
    if not d:
        return False
    if d.startswith("852") and len(d) == 11:
        return d[3] in "23"
    if len(d) == 8 and d[0] in "23569":
        return d[0] in "23"
    return False


# Singapore landline filter. Singapore numbers are +65 + 8 digits. Mobiles
# start with 8 or 9; landlines start with 6. A Singapore landline
# cannot be on WhatsApp, so it is not a WhatsApp candidate. Added Dec 5,
# 2026 (Singapore ultra-marathon).
def is_singapore_landline(phone):
    """True if the phone is a Singapore landline, which cannot be on WhatsApp."""
    d = re.sub(r"\D", "", phone or "")
    if not d:
        return False
    if d.startswith("65") and len(d) == 10:
        return d[2] == "6"
    if len(d) == 8 and d[0] in "689":
        return d[0] == "6"
    return False


# Australia landline filter. Australian numbers are +61 + 9 digits. Mobiles
# start with 4 (04xx xxx xxx); landlines use area codes 2 (NSW/ACT), 3
# (VIC/TAS), 7 (QLD), 8 (SA/WA/NT). A landline cannot be on WhatsApp, so it
# is not a WhatsApp candidate. Added Dec 5, 2026 (19-city run: Canada,
# Australia, UK, Bahrain, New Zealand, Malaysia, South Africa).
def is_australia_landline(phone):
    """True if the phone is an Australian landline, which cannot be on WhatsApp."""
    d = re.sub(r"\D", "", phone or "")
    if not d:
        return False
    if d.startswith("61") and len(d) == 11:
        return d[2] in "2378"
    if len(d) == 10 and d[0] == "0" and d[1] in "23478":
        return d[1] in "2378"
    return False


# UK landline filter. UK numbers are +44 + 10 digits. Mobiles start with 7
# (07xxx); landlines use area codes 1 (01xxx) and 2 (02x, London and other
# major cities). A landline cannot be on WhatsApp, so it is not a WhatsApp
# candidate. Added Dec 5, 2026 (19-city run).
def is_uk_landline(phone):
    """True if the phone is a UK landline, which cannot be on WhatsApp."""
    d = re.sub(r"\D", "", phone or "")
    if not d:
        return False
    if d.startswith("44") and len(d) == 12:
        return d[2] in "12"
    if len(d) == 11 and d[0] == "0" and d[1] in "127":
        return d[1] in "12"
    return False


# New Zealand landline filter. NZ numbers are +64 + 8 or 9 digits. Mobiles
# start with 2 (02x); landlines use area codes 3, 4, 6, 7, 9. A landline
# cannot be on WhatsApp, so it is not a WhatsApp candidate. Added Dec 5,
# 2026 (19-city run).
def is_newzealand_landline(phone):
    """True if the phone is a New Zealand landline, which cannot be on WhatsApp."""
    d = re.sub(r"\D", "", phone or "")
    if not d:
        return False
    if d.startswith("64") and len(d) in (10, 11):
        return d[2] in "34679"
    if len(d) in (9, 10) and d[0] == "0" and d[1] in "234679":
        return d[1] in "34679"
    return False


# Malaysia landline filter. Malaysian numbers are +60 + 9 or 10 digits.
# Mobiles start with 1 (01x); landlines use area codes 3, 4, 5, 6, 7, 8,
# 9. A landline cannot be on WhatsApp, so it is not a WhatsApp candidate.
# Added Dec 5, 2026 (19-city run).
def is_malaysia_landline(phone):
    """True if the phone is a Malaysian landline, which cannot be on WhatsApp."""
    d = re.sub(r"\D", "", phone or "")
    if not d:
        return False
    if d.startswith("60") and len(d) in (10, 11, 12):
        return d[2] in "3456789"
    if len(d) in (9, 10, 11) and d[0] == "0" and d[1] in "13456789":
        return d[1] in "3456789"
    return False


# South Africa landline filter. South African numbers are +27 + 9 digits.
# Mobiles start with 6, 7, or 8 (06x/07x/08x); landlines use area codes 1,
# 2, 3, 4, 5. A landline cannot be on WhatsApp, so it is not a WhatsApp
# candidate. Added Dec 5, 2026 (19-city run).
def is_southafrica_landline(phone):
    """True if the phone is a South African landline, which cannot be on WhatsApp."""
    d = re.sub(r"\D", "", phone or "")
    if not d:
        return False
    if d.startswith("27") and len(d) == 11:
        return d[2] in "12345"
    if len(d) == 10 and d[0] == "0" and d[1] in "12345678":
        return d[1] in "12345"
    return False


# Colombia landline filter. Colombian numbers are +57 + 10 digits. Mobiles
# start with 3 (300-359); landlines start with 60 (601 Bogota, 602 Cali,
# 604 Medellin, 605 Barranquilla/Cartagena, 606, 607, 608) + 7 digits. A
# landline cannot be on WhatsApp, so it is not a WhatsApp candidate.
# Added Dec 6, 2026 (Bogota ultra-marathon).
def is_colombia_landline(phone):
    """True if the phone is a Colombian landline, which cannot be on WhatsApp."""
    d = re.sub(r"\D", "", phone or "")
    if not d:
        return False
    if d.startswith("57") and len(d) == 12:
        return d[2:4] == "60"
    if len(d) == 10 and d.startswith("60"):
        return True
    return False


WA_RE = re.compile(r"(?:wa\.me/|api\.whatsapp\.com/send\?phone=|whatsapp\.com/send\?phone=)(\d{7,15})")


def is_landline_number(digits):
    """True if a digit string is a landline (or toll-free) number in any
    country the pipeline filters (UAE, Qatar, Bahrain, Hong Kong, Singapore,
    Australia, UK, New Zealand, Malaysia, South Africa, Colombia). A wa.me link that
    carries such a number does NOT confirm WhatsApp: the number cannot be
    on WhatsApp. Added Dec 4, 2026 (Manama run: three sites link a
    +973 1... landline on wa.me, and gapcheck + the finder both called
    them 'confirmed')."""
    d = re.sub(r"\D", "", digits or "")
    if not d:
        return False
    return (is_uae_landline(d) or is_qatar_landline(d)
            or is_qatar_tollfree(d) or is_bahrain_landline(d)
            or is_bahrain_tollfree(d) or is_hongkong_landline(d)
            or is_singapore_landline(d) or is_australia_landline(d)
            or is_uk_landline(d) or is_newzealand_landline(d)
            or is_malaysia_landline(d) or is_southafrica_landline(d)
            or is_colombia_landline(d))


def whatsapp_status_for(c):
    """WhatsApp status for one candidate: confirmed / candidate / landline / none.

    Confirmed means a wa.me link was found on the site; candidate means a
    phone exists but no wa.me link was found, so whether the number is on
    WhatsApp is unproven. A landline is "landline", not "candidate": it
    cannot be on WhatsApp, so there is no WhatsApp contact path. Added
    Dec 2, 2026 (landline filter). A wa.me link carrying a landline number
    is "landline", not "confirmed" (Manama run, Dec 4, 2026). The phone
    branch must check every filtered country, including Hong Kong: the
    Hong Kong landline was missing here until the Hong Kong run (Dec 5,
    2026) caught it, so a +852 2... landline was wrongly "candidate".
    """
    site = c.get("site", {}) or {}
    if site.get("has_whatsapp"):
        return "landline" if is_landline_number(site.get("whatsapp_number")) else "confirmed"
    if c.get("phone"):
        return ("landline" if (is_uae_landline(c["phone"]) or is_qatar_landline(c["phone"])
                               or is_qatar_tollfree(c["phone"]) or is_bahrain_landline(c["phone"])
                               or is_bahrain_tollfree(c["phone"]) or is_hongkong_landline(c["phone"])
                               or is_singapore_landline(c["phone"]) or is_australia_landline(c["phone"])
                               or is_uk_landline(c["phone"]) or is_newzealand_landline(c["phone"])
                               or is_malaysia_landline(c["phone"]) or is_southafrica_landline(c["phone"])
                               or is_colombia_landline(c["phone"]))
                else "candidate")
    return "none"

def is_uae_landline(phone):
    """True if the phone is a UAE landline, which cannot be on WhatsApp."""
    d = re.sub(r"\D", "", phone or "")
    if not d:
        return False
    if d.startswith("971") and len(d) == 11:
        return d[3] != "5"
    if d.startswith("0") and len(d) == 9:
        return d[1] != "5"
    return False

# Name keywords that reclassify a lead's vertical. The harvest assigns a vertical
# by discovery query, but a business can match several queries and get the wrong
# one (a salon found by an auto query, a restaurant found by a dental query).
# The name is the ground truth: if it clearly names a different vertical, the
# vertical is corrected before scoring, so the draft uses the right noun and the
# right question set. Checked in order; the first match wins. Only the listed
# keywords trigger a change; a name with no keyword keeps its query vertical.
# Added Dec 2, 2026 after the Sharjah audit found 13 misclassified rows, 5 with
# a wrong draft noun ("book the visit" for a restaurant, "book the visit" for a
# salon). "centre"/"center" alone is NOT a clinic keyword: "Jawaher Center" and
# "Everyday Center" are not clinics. "spa" alone is NOT a medspa keyword: it
# appears in salon names too.
VERTICAL_KEYWORDS = [
    ("restaurant", ["restaurant", "cafe", "coffee", "bakery", "bakes", "steak house",
                    "pizzeria", "burger", "food", "kitchen", "diner", "eatery",
                    "canteen", "cafeteria"]),
    ("salon", ["salon", "saloon", "barber", "beauty", "nail", "henna", "ladies"]),
    ("dental", ["dental", "dentist", "orthodont"]),
    # pet BEFORE veterinary (Dec 5, 2026): a pet grooming/boarding business must
    # not be caught by veterinary. "pet" was removed from veterinary's keywords;
    # veterinary now matches only vet/animal-hospital names.
    ("pet", ["pet grooming", "pet boarding", "pet daycare", "dog train",
             "pet sitter", "pet sitters", "mobile pet groom", "pet cremation",
             "kennel", "pet hotel"]),
    ("veterinary", ["vet", "veterinary", "animal"]),
    ("clinic", ["clinic", "medical", "polyclinic", "doctor"]),
    ("medspa", ["medspa", "med spa", "aesthetic"]),
    ("legal", ["advocate", "legal", "law", "attorney", "lawyer"]),
    ("auto", ["auto", "car", "motor", "garage"]),
    ("home", ["plumb", "electric", "hvac", "roof", "air condition", "sanitary",
              "hardware", "refrigeration"]),
    # fitness BEFORE education (Dec 5, 2026): "personal training" and martial
    # arts are fitness, not education, and education's "training" wording would
    # otherwise steal them. Physical-activity schools are fitness too (dance,
    # martial arts, gymnastics, swimming, horseback, scuba, ski, surf,
    # sailing, cheerleading); the phrases are specific so a pool builder
    # ("swimming pool") does not match on bare "swimming".
    ("fitness", ["gym", "yoga", "fitness", "pilates", "crossfit",
                 "dance studio", "dance academy", "martial arts",
                 "swimming school", "gymnastics", "horseback", "scuba",
                 "ski school", "surf school", "sailing school",
                 "cheerleading", "boxing", "mma", "spin studio", "barre",
                 "personal training", "racquetball", "tennis", "pickleball",
                 "archery", "shooting range", "fencing", "rowing club",
                 "running club", "triathlon", "aerial"]),
    # New verticals (Dec 5, 2026) for the 450 specific types.
    ("professional", ["accountant", "accounting", "tax prepar", "real estate",
                      "insurance", "financial advisor", "mortgage", "bookkeep",
                      "consult", "marketing agency", "web design",
                      "graphic design", "translat", "investigat", "staffing",
                      "recruit", "payroll", "coach", "architect", "surveyor",
                      "apprais"]),
    ("education", ["tutor", "driving school", "music school", "language school",
                   "coding", "bootcamp", "culinary", "photography school",
                   "film school", "acting school", "dj school", "daycare",
                   "childcare", "art school", "cooking school", "test prep",
                   "flight school", "welding", "bartending", "cpr",
                   "chess", "robotics", "math academy", "real estate school",
                   "lifeguard", "phlebotomy", "massage therapy school"]),
    # hospitality BEFORE events (Dec 5, 2026): a nightclub is a hospitality
    # venue, not an event service.
    ("hospitality", ["hotel", "hostel", "bed and breakfast", "resort",
                     "tour operator", "tour guide", "food tour", "brewery",
                     "winery", "distillery", "escape room", "bowling",
                     "campground", "glamping", "nightclub", "yacht charter",
                     "fishing charter"]),
    ("events", ["wedding", "venue", "banquet", "event planner", "funeral",
                "coworking", "photographer", "party rental", "photo booth",
                "magician", "cemetery", "officiant", "dj service"]),
    # retail LAST (Dec 5, 2026): "shop" and "store" are generic and appear in
    # salon ("barber shop") and auto ("auto shop") names, which match earlier.
    ("retail", ["jewel", "florist", "tailor", "dry clean", "print shop",
                "bike shop", "bookstore", "antique", "pawn", "bridal",
                "mattress", "art gallery", "record store", "comic", "nursery",
                "costume", "furniture store", "toy store", "candy",
                "butcher", "fish market", "hobby shop", "trophy", "engrav",
                "upholstery", "clock repair", "picture fram", "screen print",
                "embroidery", "beauty supply", "wig shop", "bath and body",
                "perfume", "skincare", "auto parts store", "vending"]),
]

def reclassify_vertical(name, current):
    """Correct the vertical from the business name. Returns (vertical, changed).
    A name keyword for a different vertical overrides the query vertical."""
    low = (name or "").lower()
    for vertical, keywords in VERTICAL_KEYWORDS:
        if any(k in low for k in keywords):
            return vertical, (vertical != current)
    return current, False

def score(c, s):
    pts = 0
    gaps = []
    # The AI-agent gap is the baseline for EVERY Tier B lead. The script cannot
    # prove a site runs an AI agent, so every lead carries the gap. Only the Tier A
    # live check can disprove it (the business already runs an AI agent). A booking
    # form or a live-chat widget does NOT remove the gap (Joe, Dec 2): a booking
    # form books, it does not answer questions, send reminders, or cancel in
    # natural language, and a live-chat widget is not an AI agent.
    # REBALANCED Dec 2, 2026 (critique fix): the old score rewarded the businesses
    # least able to pay (no website +15) and treated all verticals equally. The
    # new score adds ability-to-pay signals (a professional site and online
    # booking mean the business already spends on software), a message-volume
    # proxy (review count), and a vertical value tier (a dental clinic is worth
    # more than a car wash). No website is still not a penalty (it still scores
    # positive), it just scores less than a good website.
    pts += 40
    gaps.append("ai_agent_gap")
    if s.get("has_ai_chatbot"):
        # They already have an AI agent, so the pitch is wrong. Penalize hard
        # and flag it so the lead is deprioritized, not pitched as if it had no agent.
        pts -= 30
        gaps.append("has_ai_chatbot")
    if not c.get("website"):
        pts += 5
        gaps.append("no_website")
    else:
        if s["broken"] or s["thin"]:
            pts += 5
            gaps.append("broken_site" if s["broken"] else "thin_site")
        else:
            # A professional, working site signals the business invests in digital.
            pts += 10
        if s.get("strong_booking") or s.get("weak_booking"):
            # Online booking signals they already spend on software.
            pts += 10
        if s.get("us_facing") and (s.get("english_ratio") or 1) < 0.4:
            pts += 10
            gaps.append("no_english_us")
    if s["has_whatsapp"]:
        # A wa.me link that carries a landline number does NOT confirm
        # WhatsApp (Manama run, Dec 4, 2026: three sites link a +973 1...
        # landline on wa.me). It scores no WhatsApp point and is a
        # landline gap, like a landline Maps phone.
        if is_landline_number(s.get("whatsapp_number")):
            gaps.append("landline_phone")
        else:
            pts += 15
    elif c.get("phone"):
        # A UAE landline is not a WhatsApp number, so it scores no phone point:
        # there is no WhatsApp contact path. Added Dec 2, 2026 (landline filter).
        if is_uae_landline(c["phone"]) or is_qatar_landline(c["phone"]) or is_qatar_tollfree(c["phone"]) or is_bahrain_landline(c["phone"]) or is_bahrain_tollfree(c["phone"]) or is_hongkong_landline(c["phone"]) or is_singapore_landline(c["phone"]) or is_australia_landline(c["phone"]) or is_uk_landline(c["phone"]) or is_newzealand_landline(c["phone"]) or is_malaysia_landline(c["phone"]) or is_southafrica_landline(c["phone"]) or is_colombia_landline(c["phone"]):
            gaps.append("landline_phone")
        else:
            pts += 5
    if s["emails"]:
        pts += 5
    # Message volume proxy: a business with many reviews gets many customers,
    # hence many inbound messages. That is the business that actually needs an agent.
    reviews = c.get("reviews") or 0
    if reviews >= 100:
        pts += 10
    elif reviews >= 50:
        pts += 5
    # Vertical value: a high-value vertical is worth more than a low-value one.
    pts += VERTICAL_VALUE.get(c.get("vertical", ""), 0)
    return pts, gaps

def enrich_ratings(cands):
    """Batch `places details --summary` for rating/review count. Best effort."""
    ids = [c["place_id"] for c in cands]
    out = {}
    for i in range(0, len(ids), 40):
        chunk = ids[i:i + 40]
        try:
            r = subprocess.run(["/opt/hatch/bin/places", "details"] + chunk + ["--summary"],
                               capture_output=True, text=True, timeout=120)
            d = json.loads(r.stdout)
            for pid, rec in d.items():
                if pid == "_meta":
                    continue
                det = rec.get("details", {}) if isinstance(rec, dict) else {}
                rating = det.get("rating", {}) or {}
                out[pid] = {"rating": rating.get("avg_rating"), "reviews": rating.get("num_rating")}
        except Exception as e:
            print(f"  places details chunk failed: {e}", file=sys.stderr)
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--top", type=int, default=200)
    ap.add_argument("--workers", type=int, default=10)
    args = ap.parse_args()
    data = json.load(open(args.inp))
    cands = data["candidates"]
    print(f"gap-checking {len(cands)} candidates ({args.workers} workers)")
    # Correct the vertical from the business name BEFORE checking the site: the
    # harvest assigns it by discovery query, which misclassifies businesses that
    # match several queries. check_site() uses the vertical to extract the
    # business's services, so it needs the corrected vertical, not the query one.
    for c in cands:
        new_vertical, changed = reclassify_vertical(c.get("name", ""), c.get("vertical", ""))
        if changed:
            c["vertical"] = new_vertical
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(check_site, c.get("website", ""), c.get("vertical", ""),
                          c.get("name", ""), c.get("description", "")): c for c in cands}
        for fut in as_completed(futs):
            c = futs[fut]
            c["site"] = fut.result()
    print("enriching ratings via places details")
    ratings = enrich_ratings(cands)
    for c in cands:
        r = ratings.get(c["place_id"], {})
        c["rating"] = r.get("rating")
        c["reviews"] = r.get("reviews")
        # The vertical was already corrected before check_site() (above), so the
        # services and the score use the corrected vertical.
        # WhatsApp status: confirmed means a wa.me link was found on the site;
        # candidate means a phone exists but no wa.me link was found, so whether
        # the number is on WhatsApp is unproven. Tier A must confirm a candidate
        # number is on WhatsApp before anything is sent to it. A UAE landline
        c["whatsapp_status"] = whatsapp_status_for(c)
        # The decision-maker name comes from the site (extracted in check_site).
        c["dm_name"] = c["site"].get("dm_name")
        # The specific services come from the site (extracted in check_site).
        c["services"] = c["site"].get("services", [])
        # Booking is draft context only (names the booking they already have when
        # present), never a gap and never a disqualifier.
        c["has_booking"] = bool(c["site"].get("strong_booking") or c["site"].get("weak_booking"))
        pts, gaps = score(c, c["site"])
        if c.get("rating") and c["rating"] >= 4.5 and (c.get("reviews") or 0) >= 20:
            pts += 15
        elif c.get("rating") and c["rating"] >= 4.0 and (c.get("reviews") or 0) >= 10:
            pts += 10
        c["score"] = pts
        c["gaps"] = gaps
    cands.sort(key=lambda c: (-c["score"], -(c.get("reviews") or 0), -(c.get("rating") or 0)))
    kept = [c for c in cands if c["gaps"] or c.get("phone") or c.get("website")]
    top = kept[: args.top]
    json.dump({"city": data.get("city"), "total": len(cands), "kept": len(kept),
               "top": top, "all": cands},
              open(args.out, "w"), ensure_ascii=False, indent=1)
    print(f"scored {len(cands)}, kept {len(kept)}, top {len(top)} -> {args.out}")
    from collections import Counter
    print("gap mix (top):", Counter(g for c in top for g in c["gaps"]))

if __name__ == "__main__":
    main()
