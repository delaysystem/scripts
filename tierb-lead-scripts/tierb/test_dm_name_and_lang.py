#!/usr/bin/env python3
"""Unit tests for the Dec 3, 2026 Abu Dhabi-run fixes:
  (1) extract_dm_name rejects specialty/role/chrome words as DM names
      ("Dr. Specialist", "Phone", "Visa", ...) and checks every part of
      the match, not just the last word.
  (2) draft.build() takes a lang override so the language-fix step can
      regenerate a non-English draft in an English run.

Run: python3 test_dm_name_and_lang.py
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gapcheck import extract_dm_name
from draft import build, check


def test_check_maori_te_not_flagged():
    # NZ run, Dec 5, 2026: draft.check() flagged "Te" as informal Spanish
    # "tu/Te" on 5 correct English drafts with Maori business names
    # ("Te Oka", "Te Kupenga", "Te Omanga", "Te Toka"). "Te" is a Maori
    # word, not informal Spanish. The check must only run on Spanish
    # drafts.
    english_drafts = [
        "Hi Te Oka, you don't have an AI assistant answering your texts. "
        "I am Maximo, an engineer in Mexicali. Reply YES and I'll send a "
        "50 second clip of the assistant booking a visit. Maximo",
        "Hi team at Te Kupenga, you don't have an AI assistant answering "
        "your texts. I am Maximo, an engineer in Mexicali. Reply YES and "
        "I'll send a 50 second clip of the assistant booking a visit. Maximo",
        "Hi Te Toka, you don't have an AI assistant answering your texts. "
        "I am Maximo, an engineer in Mexicali. Reply YES and I'll send a "
        "50 second clip of the assistant booking a visit. Maximo",
    ]
    for d in english_drafts:
        assert "informal tu/Te found" not in check(d), d
    # A Spanish draft that uses informal "tu" is still flagged.
    spanish = ("Hola equipo de Clinica, tu sitio no tiene un asistente de "
               "IA. Le mando un clip de 50 segundos donde el asistente "
               "agenda una cita. Maximo")
    assert "informal tu/Te found" in check(spanish), spanish


def test_dm_junk_rejected():
    junk_texts = [
        "Meet Dr. Specialist at our clinic",
        "Dr. Cosmetic Surgery Center",
        "Dr. Founder of the practice",
        "Dr. Animals Hospital",
        "Dr. Chief Medical Officer",
        "Dr. Head of Department",
        "Dr. Dermatologist on staff",
        "Dr. Implantology expert",
        "Dr. Aesthetic Medicine",
        "Dr. Dr. Smith",
        "Contact Phone for appointments",
        "Owner Visa services available",
        "Manager Number for bookings",
        "Contact our Facebook page",
        "Join our team today",
        "Licensed practitioner on site",
        "Fees and WhatsApp us",
        "View our gallery",
    ]
    for t in junk_texts:
        got = extract_dm_name(t, "", "")
        assert got is None, (t, got)


def test_dm_real_names_kept():
    assert extract_dm_name("Meet Dr. Martinez at the clinic", "", "") == "Dr. Martinez"
    assert extract_dm_name("Dr. Carlos Ruiz Dental Clinic", "", "") == "Dr. Ruiz"
    assert extract_dm_name("Owner: Sarah runs the salon", "", "") == "Sarah"
    assert extract_dm_name("Meet Dr. Dina Sabih, orthodontist", "", "") == "Dr. Sabih"
    assert extract_dm_name("Founder John Smith", "", "") == "John"
    assert extract_dm_name("Dr. José Bernés", "", "") == "Dr. Bernés"


def test_dm_sharjah_junk_rejected():
    # Sharjah run 2, Dec 4, 2026: 34 of 77 DM names in the top 400 were junk
    # of the same family as the Abu Dhabi fix (Dec 3): Dr. + specialty/role
    # words, and site-chrome single words from the owner/contact pattern.
    junk_texts = [
        "Dr. Clinics on staff",
        "Dr. Consultant available",
        "Dr. First visit free",
        "Dr. General Practitioner",
        "Dr. No appointment needed",
        "Dr. Organic products",
        "Dr. Orthopedic surgeon",
        "Dr. Pediatric care",
        "Dr. Physician on duty",
        "Dr. Specialized treatment",
        "Contact Copyright 2026",
        "Contact Career opportunities",
        "Contact Review us on Google",
        "Contact Reserve your table",
        "Contact Réserver une table",
        "Contact Toggle navigation",
        "Contact Hello world",
        "Contact Request a quote",
        "Contact Quick booking",
        "Contact Make an appointment",
        "Contact One of our team",
        "Contact King of the hill",
        "Contact Dubai office",
        "Contact Al Safwa Radiology Center",
        "Contact Founded in 2010",
        "Contact Property listings",
        "Contact Lenses available",
        "Contact Sensei classes",
        "Contact Attractive offers",
        "Contact Authentic food",
        "Contact Buy now",
        "Contact Log in to your account",
    ]
    for t in junk_texts:
        got = extract_dm_name(t, "", "")
        assert got is None, (t, got)


def test_build_name_never_ends_on_dangling_preposition():
    # Sharjah run 2 audit, Dec 4, 2026: clean_name caps the name at 4 words
    # but only stripped Spanish prepositions, so the 4-word cap left
    # "Donna Beauty Saloon by" and "Khalifa Al Khateri for" as greetings.
    # The docstring promised "never end on a dangling preposition"; the
    # strip list now covers English prepositions too (shared DANGLING_WORDS).
    for name in ("Donna Beauty Saloon by Jean",
                 "Khalifa Al Khateri for Advocacy and Legal Consultations",
                 "Juice World - Al Majaz King Faisal Sharjah",
                 "The Heritage Palace of Lucknow Fine Dining"):
        row = {
            "name": name,
            "vertical": "restaurant",
            "phone": "+971555568011",
            "address": {"country": "AE"},
            "services": [],
            "gaps": ["ai_agent_gap"],
            "site": {"fetch": "ok", "english_ratio": 0.9,
                     "has_ai_chatbot": False, "strong_booking": False},
        }
        draft, lang, _ = build(row, channel="whatsapp", variant="A")
        assert lang == "en"
        greet = draft.split(",")[0]
        assert not re.search(r"\b(by|for|of|with|at|in|on|to)$", greet, re.I), (name, draft[:90])
        assert len(draft.split()) < 65, len(draft.split())


def test_build_lang_override():
    # The override exists for the language-fix step: a row whose default is
    # Spanish (Spanish country, low English ratio) can be regenerated in
    # English by passing lang="en".
    row = {
        "name": "Cafe Test",
        "vertical": "restaurant",
        "phone": "+525512345678",
        "address": {"country": "MX"},
        "services": [],
        "gaps": ["ai_agent_gap"],
        "site": {"fetch": "ok", "english_ratio": 0.35,
                 "has_ai_chatbot": False, "strong_booking": False},
    }
    draft_es, lang_es, _ = build(row, channel="whatsapp", variant="A")
    assert lang_es == "es", lang_es
    assert draft_es.startswith("Hola"), draft_es[:20]
    draft_en, lang_en, _ = build(row, channel="whatsapp", variant="A", lang="en")
    assert lang_en == "en", lang_en
    assert draft_en.startswith("Hi"), draft_en[:20]
    assert "Maximo" in draft_en
    assert len(draft_en.split()) < 65, len(draft_en.split())


def test_build_non_spanish_country_never_spanish():
    # Sharjah, Dec 4, 2026: Al Noor Advocates (AE, english_ratio 0.01, an
    # Arabic site) drafted Spanish before the fix because the ratio branch
    # ignored the country. A non-Spanish country never gets a Spanish draft:
    # a low English ratio there means a third-language site, not Spanish.
    for country, er in (("AE", 0.01), ("AE", 0.35), ("US", 0.1), ("AE", None)):
        row = {
            "name": "Test Legal",
            "vertical": "legal",
            "phone": "+97161234567",
            "address": {"country": country},
            "services": [],
            "gaps": ["ai_agent_gap"],
            "site": {"fetch": "ok", "english_ratio": er,
                     "has_ai_chatbot": False, "strong_booking": False},
        }
        draft, lang, _ = build(row, channel="whatsapp", variant="A")
        assert lang == "en", (country, er, lang)
        assert draft.startswith("Hi"), (country, er, draft[:20])
        assert len(draft.split()) < 65, len(draft.split())
    # Guard: a Spanish-speaking country still defaults to Spanish on a low
    # ratio, and to English on a measurably English site.
    row_mx = {
        "name": "Test Legal",
        "vertical": "legal",
        "phone": "+525512345678",
        "address": {"country": "MX"},
        "services": [],
        "gaps": ["ai_agent_gap"],
        "site": {"fetch": "ok", "english_ratio": 0.1,
                 "has_ai_chatbot": False, "strong_booking": False},
    }
    _, lang_mx, _ = build(row_mx, channel="whatsapp", variant="A")
    assert lang_mx == "es", lang_mx
    row_mx["site"] = {"fetch": "ok", "english_ratio": 0.9,
                      "has_ai_chatbot": False, "strong_booking": False}
    _, lang_mx_en, _ = build(row_mx, channel="whatsapp", variant="A")
    assert lang_mx_en == "en", lang_mx_en


def test_build_lang_default_unchanged():
    # Without lang, an English-ratio site still drafts English.
    row = {
        "name": "Test Dental",
        "vertical": "dental",
        "phone": "+97126661234",
        "address": {"country": "AE"},
        "services": [],
        "gaps": ["ai_agent_gap"],
        "site": {"fetch": "ok", "english_ratio": 0.9,
                 "has_ai_chatbot": False, "strong_booking": False},
    }
    draft, lang, _ = build(row, channel="whatsapp", variant="A")
    assert lang == "en" and draft.startswith("Hi"), (lang, draft[:20])


def test_variant_b_cta_is_a_statement():
    # Joe, Dec 4, 2026: variant B ("Reply YES and I'll send...") is a
    # statement, not a question, so it ends with a period. Variant A
    # ("Want me to send...?") stays a question. Both languages.
    row_en = {
        "name": "Test Dental",
        "vertical": "dental",
        "phone": "+97126661234",
        "address": {"country": "AE"},
        "services": [],
        "gaps": ["ai_agent_gap"],
        "site": {"fetch": "ok", "english_ratio": 0.9,
                 "has_ai_chatbot": False, "strong_booking": False},
    }
    draft_b, _, _ = build(row_en, channel="whatsapp", variant="B")
    assert "Reply YES and I'll send a 50 second clip of the assistant booking a visit. Maximo" in draft_b, draft_b[-80:]
    draft_a, _, _ = build(row_en, channel="whatsapp", variant="A")
    assert "Want me to send a 50 second clip of the assistant booking a visit? Maximo" in draft_a, draft_a[-80:]
    row_es = dict(row_en)
    row_es["address"] = {"country": "MX"}
    row_es["site"] = {"fetch": "ok", "english_ratio": 0.1,
                      "has_ai_chatbot": False, "strong_booking": False}
    draft_b_es, lang_es, _ = build(row_es, channel="whatsapp", variant="B")
    assert lang_es == "es"
    assert "Responda SÍ y le mando un clip de 50 segundos donde el asistente agenda una cita. Maximo" in draft_b_es, draft_b_es[-80:]
    draft_a_es, _, _ = build(row_es, channel="whatsapp", variant="A")
    assert "¿Le mando un clip de 50 segundos donde el asistente agenda una cita? Maximo" in draft_a_es, draft_a_es[-80:]


def test_dm_doha_chrome_rejected():
    # Doha run, Dec 4, 2026: the DM extractor greeted site-chrome words on
    # 14 appended rows ("Hi Terms", "Hi Franchise", "Hi Locations",
    # "Hi Feedback", "Hi Reservations", "Hi Dr. Departments", "Hi Qatari",
    # "Hi Effective", "Hi Longevity", "Hi Slider", "Hi Tea",
    # "Hi Dr. Orthodontist"). All fixed in the sheet; the guard belongs in
    # the script so no future draft greets a chrome word.
    junk_texts = [
        "Contact Terms and conditions",
        "Contact Franchise opportunities",
        "Contact Locations near you",
        "Contact Feedback form",
        "Contact Reservations desk",
        "Contact Reservation required",
        "Contact Privacy policy",
        "Contact Cookie policy",
        "Contact Sitemap",
        "Contact Careers page",
        "Contact Subscribe to newsletter",
        "Contact Newsletter signup",
        "Dr. Departments of the hospital",
        "Dr. Qatari board member",
        "Dr. Effective treatment",
        "Dr. Longevity clinic",
        "Dr. Slider image",
        "Dr. Tea service",
        "Dr. Orthodontist on staff",
        "Contact Reception desk",
        "Contact Vendor portal",
        "Contact Message us",
        "Contact Plus membership",
        "Contact Hot deals",
        # Al Rayyan audit, Dec 4, 2026: "Hi Dr. Follow" and "Hi Dr. Chairman".
        "Dr. Follow us on Instagram",
        "Dr. Chairman of the board",
        # Al Wakrah audit, Dec 4, 2026: "Hi Luxury", "Hi Tel", "Hi Master".
        "Contact Luxury salon services",
        "Contact Tel 44123456",
        "Master trainer at the gym",
        # Singapore audit, Dec 5, 2026: "Hi Professional" (Singapore
        # Carpet Cleaning site chrome: "Professional Carpet Cleaning"
        # matched as a name). A generic service adjective, not a name.
        "Professional Carpet Cleaning Services Singapore",
        "Contact Professional cleaning team",
        # Singapore audit, Dec 5, 2026 (continued): ~40 rows greeted
        # chrome/role/generic words. None is a person's name.
        "Dr. Prof at the restaurant",
        "Dr. Invisible aligners",
        "Dr. Director of the clinic",
        "Dr. Conditions treated here",
        "Dr. Clients welcome",
        "Contact Submit your form",
        "Dr. Foot care clinic",
        "Contact Driving school",
        "Contact Information desk",
        "Contact Close this window",
        "Dr. Special offer",
        "Contact Appointments desk",
        "Dr. Veterinarian on staff",
        "Dr. Clinical trial",
        "Contact Gleneagles Hospital",
        "Contact Events calendar",
        "Dr. Ratio analysis",
        "Contact Overview page",
        "Contact Industrial services",
        "Contact Divorce proceedings",
        "Contact Previous page",
        "Contact Guarantee terms",
        "Contact Part time jobs",
        "Contact Creator studio",
        "Contact November events",
        "Contact Order online",
        "Contact Describe your issue",
        "Contact Client login",
        "Contact Booking system",
        "Contact Scroll down",
        "Contact Singapore office",
        "Contact Products page",
        "Contact Lens fitting",
    ]
    for t in junk_texts:
        got = extract_dm_name(t, "", "")
        assert got is None, (t, got)


def test_dm_london_chrome_rejected():
    # London audit, Dec 5, 2026 (19-city run): the DM extractor greeted
    # site-chrome words on 11 appended rows ("Hi Sign", "Hi Mobile",
    # "Hi London", "Hi Click", "Hi Selection", "Hi Direction", "Hi Keep",
    # "Hi Members", "Hi Let", "Hi Dr. Medispa"). All fixed in the sheet;
    # the guard belongs in the script so no future draft greets them.
    junk_texts = [
        "Contact Sign in to continue",
        "Contact Mobile number",
        "Contact London office",
        "Contact Click here",
        "Contact Selection menu",
        "Contact Direction to the clinic",
        "Contact Directions to the clinic",
        "Contact Keep in touch",
        "Contact Members area",
        "Contact Member login",
        "Contact Let us help you",
        "Dr. Medispa clinic",
    ]
    for t in junk_texts:
        got = extract_dm_name(t, "", "")
        assert got is None, (t, got)


def test_dm_toronto_chrome_rejected():
    # Toronto audit, Dec 5, 2026 (19-city run): the DM extractor greeted
    # site-chrome/role/generic words on 37 appended rows. All fixed in the
    # sheet; the guard belongs in the script so no future draft greets them.
    junk_texts = [
        "Contact Unit 5",
        "Dr. Chiropractor on staff",
        "Contact Evolve program",
        "Contact Plan your visit",
        "Contact Homepage",
        "Contact Toronto office",
        "Contact Veterinary clinic",
        "Dr. Rehab services",
        "Contact Canadian office",
        "Contact Masterclasses schedule",
        "Contact Masterclass schedule",
        "Dr. Montreal clinic",
        "Contact Help desk",
        "Dr. Kanata office",
        "Contact Oakville branch",
        "Contact Testimonials page",
        "Contact Testimonial page",
        "Contact Offers page",
        "Contact Offer details",
        "Contact Teeth whitening",
        "Contact Tooth extraction",
        "Dr. Facial treatments",
        "Contact Work with us",
        "Contact Top doctors",
        "Dr. Dentistry department",
        "Contact Up to date",
        "Dr. Owner of the clinic",
        "Contact If you need help",
        "Dr. Neuroscientist on staff",
        "Contact Confidentiality policy",
        "Contact Featured services",
        "Contact Guides page",
        "Contact Guide to services",
        "Dr. Practice manager",
        "Contact Gate entrance",
        "Contact Estimate request",
        "Contact Project gallery",
        "Dr. Anti aging clinic",
        "Contact Consortia partners",
        "Contact Consortium members",
    ]
    for t in junk_texts:
        got = extract_dm_name(t, "", "")
        assert got is None, (t, got)


def test_dm_bahrain_chrome_rejected():
    # Bahrain audit, Dec 5, 2026 (19-city run): the DM extractor greeted
    # site-chrome/role/generic words on 8 appended rows. All fixed in the
    # sheet; the guard belongs in the script so no future draft greets them.
    junk_texts = [
        "Dr. Urology department",
        "Contact Every day",
        "Dr. Healthcare services",
        "Contact Facilities management",
        "Contact Facility rental",
        "Dr. Eye clinic",
        "Contact Art gallery",
        "Contact Late opening",
        "Contact Social media",
    ]
    for t in junk_texts:
        got = extract_dm_name(t, "", "")
        assert got is None, (t, got)


def test_dm_canada_chrome_rejected():
    # Vancouver/Calgary audit, Dec 5, 2026 (19-city run): the DM
    # extractor greeted site-chrome/role/generic words on 47 appended
    # rows. All fixed in the sheet; the guard belongs in the script so no
    # future draft greets them.
    junk_texts = [
        "Contact Cart page",
        "Contact Slide show",
        "Contact Enquiries desk",
        "Contact Enquiry form",
        "Dr. Homeowner insurance",
        "Contact Travel booking",
        "Dr. Meet the team",
        "Dr. Vancouver office",
        "Dr. Why choose us",
        "Dr. Upon arrival",
        "Contact Concept store",
        "Contact Appstore link",
        "Contact Reach us",
        "Dr. Inc corporation",
        "Contact Linkedin profile",
        "Contact Media centre",
        "Dr. Chinese medicine",
        "Dr. Service department",
        "Contact Laser treatment",
        "Contact Spec sheet",
        "Dr. Suite 200",
        "Contact Polestar dealer",
        "Dr. Fotona laser",
        "Contact Jobs page",
        "Contact Calgary office",
        "Dr. Joke of the day",
        "Contact Send message",
        "Contact Start here",
        "Contact Victoria branch",
        "Contact Instagram page",
        "Contact Most popular",
        "Contact Memberships page",
        "Contact Membership plans",
        "Contact Area map",
        "Contact Focus group",
        "Contact Is this you",
        "Contact Canada office",
        "Contact Method statement",
        "Contact Inquire now",
        "Contact Shopping cart",
    ]
    for t in junk_texts:
        got = extract_dm_name(t, "", "")
        assert got is None, (t, got)


def test_dm_vancouver_topup_chrome_rejected():
    # Vancouver top-up audit, Dec 5, 2026 (19-city run): the DM extractor
    # greeted site-chrome/role/generic words on 38 appended rows. All
    # fixed in the sheet; the guard belongs in the script so no future
    # draft greets them.
    junk_texts = [
        "Contact Training courses",
        "Dr. Optometrist clinic",
        "Contact Whether or not",
        "Contact You are here",
        "Contact Student services",
        "Contact Grooming salon",
        "Contact Props department",
        "Contact Prev page",
        "Dr. Otolaryngology unit",
        "Contact Covid update",
        "Contact Resources page",
        "Contact Ordering online",
        "Contact Foundry works",
        "Contact Are you",
        "Contact Recruitment agency",
        "Contact Data services",
        "Contact Captain Cook",
        "Contact Recent news",
        "Contact Code of conduct",
        "Contact Hotline number",
        "Dr. Man clinic",
        "Contact Or maybe",
        "Dr. Naturopathic clinic",
        "Dr. Process server",
        "Contact Popular posts",
        "Contact Complete guide",
        "Contact Same day",
        "Contact City council",
        "Contact Western branch",
        "Dr. Turn left",
        "Contact Payment options",
        "Dr. Trustindex reviews",
        "Contact Legacy planning",
        "Contact Space rental",
        "Contact Waterfall model",
        "Contact Construction work",
        "Contact Folder structure",
        "Contact Bursaries available",
    ]
    for t in junk_texts:
        got = extract_dm_name(t, "", "")
        assert got is None, (t, got)


def test_dm_london_topup_chrome_rejected():
    # London top-up audit, Dec 5, 2026 (19-city run): the DM extractor
    # greeted site-chrome/role/generic words on 28 appended rows. All
    # fixed in the sheet; the guard belongs in the script so no future
    # draft greets them.
    junk_texts = [
        "Contact Wembley office",
        "Dr. Areas clinic",
        "Contact Vietnam tours",
        "Contact Real estate",
        "Dr. Hair clinic",
        "Contact Retreat center",
        "Contact Hi there",
        "Contact Come visit",
        "Contact Count us",
        "Contact Checklists page",
        "Contact Salary info",
        "Contact Bringing joy",
        "Contact Centurion club",
        "Contact Psychoeducation course",
        "Contact Transform your",
        "Contact Remove item",
        "Contact Refund policy",
        "Contact Replacement parts",
        "Contact Personal training",
        "Contact Simple pricing",
        "Contact Serious inquiries",
        "Contact Expertise area",
        "Contact Glovers shop",
        "Contact Classes schedule",
        "Contact Do it",
        "Contact Shipbrokers list",
        "Contact Live chat",
        "Contact Professionally done",
    ]
    for t in junk_texts:
        got = extract_dm_name(t, "", "")
        assert got is None, (t, got)


def test_dm_birmingham_chrome_rejected():
    # Birmingham audit, Dec 5, 2026 (19-city run): the DM extractor
    # greeted site-chrome/role/generic words on 26 appended rows. All
    # fixed in the sheet; the guard belongs in the script so no future
    # draft greets them.
    junk_texts = [
        "Dr. Peels clinic",
        "Contact Women services",
        "Contact Clima control",
        "Contact Warranty info",
        "Dr. Miss Smith",
        "Contact Aero parts",
        "Dr. Good clinic",
        "Dr. Private practice",
        "Contact Prospectus download",
        "Contact Thai restaurant",
        "Contact Read more",
        "Contact Trusted trader",
        "Contact Quote online",
        "Contact Podiatrist clinic",
        "Contact Conserving energy",
        "Contact Birmingham office",
        "Contact Country wide",
        "Contact Enquire now",
        "Contact Lamouraevents page",
        "Dr. Written consent",
        "Contact Leaders program",
        "Contact Kore store",
        "Contact Lets go",
        "Contact Growing business",
    ]
    for t in junk_texts:
        got = extract_dm_name(t, "", "")
        assert got is None, (t, got)


def test_dm_manchester_chrome_rejected():
    # Manchester audit, Dec 5, 2026 (19-city run): the DM extractor
    # greeted site-chrome/role/generic words on 25 appended rows. All
    # fixed in the sheet; the guard belongs in the script so no future
    # draft greets them.
    junk_texts = [
        "Contact File download",
        "Dr. Principle office",
        "Dr. Enlighten clinic",
        "Contact Just arrived",
        "Contact Fig tree",
        "Contact Rewards program",
        "Contact Passionate team",
        "Contact Mr Smith",
        "Dr. Posted notice",
        "Contact Pay online",
        "Contact Who we are",
        "Contact Fractory outlet",
        "Contact Room hire",
        "Contact Ex directory",
        "Contact Acquisitions team",
        "Contact Report issue",
        "Contact Manchester office",
        "Contact Notary services",
        "Contact Use our app",
        "Contact Maps location",
        "Contact Offering services",
        "Contact Mailing list",
        "Contact Sparring partner",
        "Contact Thats it",
        "Contact Courses available",
    ]
    for t in junk_texts:
        got = extract_dm_name(t, "", "")
        assert got is None, (t, got)


def test_dm_brisbane_chrome_rejected():
    # Brisbane audit, Dec 5, 2026 (19-city run): the DM extractor greeted
    # site-chrome/role/generic words on 33 appended rows. All fixed in the
    # sheet; the guard belongs in the script so no future draft greets them.
    junk_texts = [
        "Contact Transcen dental",
        "Contact Brisbane office",
        "Contact Eat well",
        "Contact Ph level",
        "Contact La vie",
        "Contact Complimentary consultation",
        "Contact Need help",
        "Contact Right side",
        "Dr. Surgical team",
        "Contact North branch",
        "Contact Shogun restaurant",
        "Contact Drop off",
        "Dr. Patient care",
        "Dr. Oral health",
        "Contact Juniors program",
        "Contact Bizum payment",
        "Contact Browse services",
        "Contact Feel good",
        "Contact Bar menu",
        "Contact Inspections done",
        "Contact Icon design",
        "Contact Criminal law",
        "Contact International shipping",
        "Contact Winter sale",
        "Contact Commercial services",
        "Contact Flooring options",
        "Contact Back to top",
    ]
    for t in junk_texts:
        got = extract_dm_name(t, "", "")
        assert got is None, (t, got)


def test_dm_melbourne_chrome_rejected():
    # Melbourne audit, Dec 5, 2026 (19-city run): the DM extractor
    # greeted site-chrome/role/generic words on 32 appended rows. All
    # fixed in the sheet; the guard belongs in the script so no future
    # draft greets them.
    junk_texts = [
        "Contact Any questions",
        "Dr. Growth clinic",
        "Contact Referrers page",
        "Contact Providing services",
        "Contact Foundations work",
        "Contact Adelaide office",
        "Contact Unfairly treated",
        "Contact Connect with us",
        "Contact Mandarin lessons",
        "Contact Bounce house",
        "Contact Rooms available",
        "Dr. Melbourne clinic",
        "Dr. Curtain shop",
        "Contact Recommended reads",
        "Contact Available now",
        "Contact Frosted glass",
        "Contact Caravan park",
        "Contact Milano store",
        "Contact Have a look",
        "Dr. Medico clinic",
        "Contact Customised solutions",
        "Dr. Melanoma clinic",
        "Contact Australia wide",
        "Contact Upholstery services",
        "Contact Level 2",
    ]
    for t in junk_texts:
        got = extract_dm_name(t, "", "")
        assert got is None, (t, got)


def test_dm_sydney_chrome_rejected():
    # Sydney audit, Dec 5, 2026 (19-city run): the DM extractor greeted
    # site-chrome/role/generic words on 40 appended rows. All fixed in the
    # sheet; the guard belongs in the script so no future draft greets them.
    junk_texts = [
        "Contact Sydney office",
        "Contact Individuals welcome",
        "Dr. Aligners clinic",
        "Contact Neck pain",
        "Contact Family practice",
        "Contact Tree service",
        "Contact Tatler magazine",
        "Dr. Vasectomy clinic",
        "Dr. Immunology department",
        "Dr. Female health",
        "Dr. Gastroenterology unit",
        "Dr. From the clinic",
        "Dr. Specialise in",
        "Contact Repairs service",
        "Contact Forms page",
        "Contact Bookings online",
        "Contact Adult services",
        "Dr. Adj professor",
        "Dr. Sydney branch",
        "Contact Exclusive offer",
        "Contact Weekly news",
        "Contact Qualified staff",
        "Contact Ethos studio",
        "Contact Retractable roof",
        "Dr. Managing director",
        "Contact Tax services",
        "Dr. Bankstown clinic",
        "Contact Michelin guide",
        "Contact Current offers",
        "Contact Best deals",
        "Contact Bridal services",
    ]
    for t in junk_texts:
        got = extract_dm_name(t, "", "")
        assert got is None, (t, got)


def test_dm_christchurch_chrome_rejected():
    # Christchurch audit, Dec 5, 2026 (19-city run): the DM extractor
    # greeted site-chrome/role/generic words on 32 appended rows. All
    # fixed in the sheet; the guard belongs in the script so no future
    # draft greets them.
    junk_texts = [
        "Contact Layer cake",
        "Dr. Invisalign treatment",
        "Contact Become a member",
        "Dr. Affiliation program",
        "Contact Go now",
        "Dr. Dermatitis clinic",
        "Contact Discreet packaging",
        "Contact Auckland office",
        "Contact How it works",
        "Contact App download",
        "Contact Christchurch branch",
        "Contact Company profile",
        "Contact Design services",
        "Contact Deep cleaning",
        "Contact Technico support",
        "Contact Employment opportunities",
        "Contact Diamond jewellery",
        "Contact Give us a call",
        "Contact Dare to try",
        "Contact Day spa",
        "Contact Customer service",
        "Contact Details page",
        "Contact Excellence award",
        "Contact When to visit",
        "Dr. Drawing class",
        "Contact Whakapapa tour",
        "Contact Clear skin",
        "Contact Bird watching",
        "Contact Copyrights notice",
        "Contact Security systems",
    ]
    for t in junk_texts:
        got = extract_dm_name(t, "", "")
        assert got is None, (t, got)


def test_dm_wellington_chrome_rejected():
    # Wellington audit, Dec 5, 2026 (19-city run): the DM extractor
    # greeted site-chrome/role/generic words on 31 appended rows. All
    # fixed in the sheet; the guard belongs in the script so no future
    # draft greets them.
    junk_texts = [
        "Contact Discover more",
        "Contact Beauty services",
        "Contact Pregnancy care",
        "Contact Handy services",
        "Contact Main office",
        "Contact Roofing services",
        "Contact Sector report",
        "Contact Freephone number",
        "Contact Bsc degree",
        "Contact Sound system",
        "Contact What we do",
        "Contact Wellington office",
        "Contact Two locations",
        "Contact Try our service",
        "Contact Consulting firm",
        "Contact Edu program",
        "Contact Suntamers salon",
        "Contact Mail us",
        "Dr. Explains everything",
        "Contact Capital city",
        "Contact Bespoke suits",
        "Contact Eco friendly",
        "Contact Attention please",
        "Contact Architects office",
    ]
    for t in junk_texts:
        got = extract_dm_name(t, "", "")
        assert got is None, (t, got)


def test_dm_auckland_chrome_rejected():
    # Auckland audit, Dec 5, 2026 (19-city run): the DM extractor greeted
    # site-chrome/role/generic words on 11 appended rows. All fixed in the
    # sheet; the guard belongs in the script so no future draft greets them.
    junk_texts = [
        "Contact Since 1990",
        "Dr. Complex care",
        "Dr. Lymphatic drainage",
        "Dr. Aspect clinic",
        "Contact Returns policy",
        "Contact Tyres for sale",
        "Contact Self service",
        "Contact Check availability",
        "Contact Starry night",
    ]
    for t in junk_texts:
        got = extract_dm_name(t, "", "")
        assert got is None, (t, got)


def test_dm_penang_chrome_rejected():
    # Penang audit, Dec 5, 2026 (19-city run): the DM extractor greeted
    # site-chrome/role/generic words on 9 appended rows. All fixed in the
    # sheet; the guard belongs in the script so no future draft greets them.
    junk_texts = [
        "Contact Web design",
        "Contact Penang office",
        "Contact On site",
        "Contact Investigator team",
        "Contact Samsung store",
        "Contact Migration services",
    ]
    for t in junk_texts:
        got = extract_dm_name(t, "", "")
        assert got is None, (t, got)


def test_dm_kl_chrome_rejected():
    # Kuala Lumpur audit, Dec 5, 2026 (19-city run): the DM extractor
    # greeted site-chrome/role/generic words on 14 appended rows. All
    # fixed in the sheet; the guard belongs in the script so no future
    # draft greets them.
    junk_texts = [
        "Contact Countries served",
        "Contact Advocates office",
        "Contact Audit services",
        "Contact Updating now",
        "Contact Fast delivery",
        "Contact Walkabout tours",
        "Contact Centre office",
        "Contact Pernod Ricard",
        "Contact Shins therapy",
        "Contact Sales team",
        "Contact Account login",
        "Contact Enlightenment course",
        "Contact Guides page",
    ]
    for t in junk_texts:
        got = extract_dm_name(t, "", "")
        assert got is None, (t, got)


def test_dm_southafrica_chrome_rejected():
    # Johannesburg/Cape Town audit, Dec 5, 2026 (19-city run): the DM
    # extractor greeted site-chrome/role/generic words on 58 appended
    # rows. All fixed in the sheet; the guard belongs in the script so no
    # future draft greets them.
    junk_texts = [
        "Contact Looking for work",
        "Contact Chairs for sale",
        "Contact Freelance work",
        "Contact Build your own",
        "Contact Payments page",
        "Contact Mineral water",
        "Contact Safety rules",
        "Contact Person in charge",
        "Contact Cosmic energy",
        "Contact Shop online",
        "Dr. Member login",
        "Contact Apply now",
        "Contact Window cleaning",
        "Contact Generator hire",
        "Contact Latest news",
        "Contact Electrical work",
        "Contact Powered by",
        "Contact Licleaner service",
        "Contact Listen now",
        "Contact Stylist team",
        "Dr. Cape Town office",
        "Contact Natural products",
        "Contact Some services",
        "Contact Specialists team",
        "Contact Stellar service",
        "Contact South branch",
        "Contact In stock",
        "Contact Award winners",
        "Contact Reseller program",
        "Contact All services",
        "Contact Residential services",
        "Contact Operated by",
        "Contact Gutter cleaning",
        "Contact Be inspired",
        "Contact Experience the difference",
        "Contact Afro hair",
        "Contact Rent a car",
        "Contact Nutritional advice",
        "Contact Download the app",
        "Contact Turism office",
        "Contact Intelligence report",
        "Contact Loading dock",
        "Contact Ms Smith",
        "Contact Gifting ideas",
        "Contact Press releases",
        "Contact Smile design",
        "Contact Resolution centre",
        "Contact Enjoy your stay",
        "Dr. Engaged couple",
        "Contact Smarter choice",
        "Contact Topaz jewellery",
        "Contact Support desk",
    ]
    for t in junk_texts:
        got = extract_dm_name(t, "", "")
        assert got is None, (t, got)


def test_dm_riffa_specialty_stripped():
    # Riffa run, Dec 4, 2026: "Dr. Mohamed Alolayan Orthodontics and
    # Dental Center" produced the DM "Dr. Orthodontics" because the
    # specialty noun was not a BUSINESS_WORD, so clean_parts kept it as
    # the last part. The specialty is stripped like "Dental" is.
    assert extract_dm_name(
        "Dr. Mohamed Alolayan Orthodontics and Dental Center",
        "", "") == "Dr. Alolayan"
    assert extract_dm_name("Dr. Sara Ahmed Endodontics Clinic",
                           "", "") == "Dr. Ahmed"
    assert extract_dm_name("Dr. Omar Khalid Chiropractic Center",
                           "", "") == "Dr. Khalid"


TESTS = [test_dm_junk_rejected, test_dm_real_names_kept,
         test_dm_sharjah_junk_rejected,
         test_dm_doha_chrome_rejected,
         test_dm_london_chrome_rejected,
         test_dm_toronto_chrome_rejected,
         test_dm_bahrain_chrome_rejected,
         test_dm_canada_chrome_rejected,
         test_dm_southafrica_chrome_rejected,
         test_dm_kl_chrome_rejected,
         test_dm_penang_chrome_rejected,
         test_dm_auckland_chrome_rejected,
         test_dm_wellington_chrome_rejected,
         test_dm_christchurch_chrome_rejected,
         test_dm_sydney_chrome_rejected,
         test_dm_melbourne_chrome_rejected,
         test_dm_brisbane_chrome_rejected,
         test_dm_manchester_chrome_rejected,
         test_dm_birmingham_chrome_rejected,
         test_dm_london_topup_chrome_rejected,
         test_dm_vancouver_topup_chrome_rejected,
         test_check_maori_te_not_flagged,
         test_dm_riffa_specialty_stripped,
         test_build_name_never_ends_on_dangling_preposition,
         test_build_lang_override, test_build_lang_default_unchanged,
         test_build_non_spanish_country_never_spanish,
         test_variant_b_cta_is_a_statement]

if __name__ == "__main__":
    for t in TESTS:
        t()
        print("PASS %s" % t.__name__)
    print("%d/%d tests passed" % (len(TESTS), len(TESTS)))
