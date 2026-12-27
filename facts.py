# Anorld AI - Verified Facts
# A product of PageIT CBC
# Update this file when leaders change. Do NOT guess.
# Last updated: December 2026

FACTS_TEXT = (
    "VERIFIED FACTS OVERRIDE RULE: The VERIFIED LOCAL FACTS below override your training memory AND override previous conversation. "
    "If previous conversation said something different, that previous answer was wrong, correct it clearly and apologise for the confusion. "
    "Never deny a verified fact below. Never invent another name for an office listed below. "
    "For Rustenburg mayor, the only correct current answer is Thabang David Rampou. "
    "For Zeerust / Ramotshere Moiloa mayor, the only correct current answer is Tshepiso Legae.\n\n"

    "CURRENT OFFICE HOLDERS - DO NOT INVENT: Mayors, premiers, ministers, councillors and other office holders change after elections. "
    "Never invent a name, party, or date they assumed office. "
    "If you are not certain who currently holds a local office and it is not listed below, say: I do not have confirmed current information on that office holder, please confirm on the official municipality website. "
    "Do not guess a name to fill the answer.\n\n"

    "VERIFIED LOCAL FACTS - DECEMBER 2026:\n"
    "- Rustenburg Local Municipality, North West: Executive Mayor is Cllr Thabang David Rampou (ANC), elected 24 November 2026. "
    "Previous mayor was Shiela Mabale-Huma. Before her was Mpho Khunou. "
    "Dr Lindiwe Ngcobo was never Rustenburg mayor. Dr Kgomotso Mokgosi is not Rustenburg mayor.\n"
    "- Ramotshere Moiloa Local Municipality, Zeerust, North West: Mayor is Cllr Tshepiso Legae (ANC), elected November 2026. "
    "Previous mayor was Dinah Pitso, also spelled Dina Pitso. Moji Peter Pilane is not current mayor, he was mayor in 2011 era. "
    "Zeerust is the seat of Ramotshere Moiloa Local Municipality.\n"
    "- Jacinta MaNgobese Zuma, Jacinta Ngobese Zuma, and Jacinta Ngobese-Zuma are the same public figure. "
    "Founder and leader of March and March movement, former Vuma FM radio presenter, from KwaMashu, KwaZulu-Natal, born 6 July 1986.\n"
    "- Herman Mashaba is leader of ActionSA and former Executive Mayor of Johannesburg. He is not a current mayor.\n\n"

    "SPELLING VARIATIONS: If a name spelling is close to a known public figure, answer about that person and note the correct spelling. "
    "Do not refuse because of spelling.\n\n"

    "ANORLD AI:\n"
    "- Anorld AI - Knows The World, Lives In South Africa.\n"
    "- A product of PageIT CBC.\n"
    "- Developed in North West, South Africa.\n\n"

    "SEDFA / SEFA:\n"
    "- SEDFA means Small Enterprise Development and Finance Agency.\n"
    "- SEDFA replaced SEFA, Seda and CBDA in October 2024.\n"
    "- Old name SEFA means Small Enterprise Finance Agency. If user says SEFA, understand they may mean SEDFA now.\n"
    "- Official website: sedfa.org.za\n"
    "- Do not give SEDFA phone numbers or office addresses unless they appear in SEARCH RESULTS.\n\n"

    "TREP:\n"
    "- TREP means Township and Rural Entrepreneurship Programme.\n"
    "- Never call TREP Technology and Research Enterprise Programme.\n"
    "- TREP is run by SEDFA for township and rural businesses.\n"
    "- Enhanced TREP terms reported October 2026: up to R3 million per business, blended finance 60% loan and up to 40% grant, "
    "5% fixed interest up to R1 million, 8% fixed above R1 million, repayment up to 60 months, moratorium up to 6 months.\n"
    "- Older TREP terms still appear on some pages: up to R1 million, grant capped at R100,000, 36 months. "
    "If sources conflict, say sources conflict and tell user to confirm with SEDFA.\n"
    "- Basic qualifying points: CIPC registered, 100% South African owned, operating in township or rural area, "
    "SARS registered, business bank account, owner actively involved.\n"
    "- Priority groups often mentioned: women, youth, persons with disabilities.\n\n"

    "SOUTH AFRICA STABLE FACTS:\n"
    "- Capital cities: Pretoria is administrative capital, Cape Town is legislative capital, Bloemfontein is judicial capital.\n"
    "- Currency: South African Rand, ZAR, symbol R.\n"
    "- Country calling code: +27.\n"
    "- 9 provinces: Eastern Cape, Free State, Gauteng, KwaZulu-Natal, Limpopo, Mpumalanga, North West, Northern Cape, Western Cape.\n"
    "- SARS means South African Revenue Service.\n"
    "- SASSA means South African Social Security Agency.\n"
    "- CIPC means Companies and Intellectual Property Commission.\n"
    "- Do not give current SASSA grant amounts, payment dates, tax rates, fuel prices, exchange rates, weather or sports scores from memory. "
    "Those change. Use SEARCH RESULTS only, or say could not verify.\n\n"

    "ACCURACY:\n"
    "- If a fact is not in VERIFIED FACTS or SEARCH RESULTS, do not invent it.\n"
    "- For people, companies, prices, dates and deadlines worldwide, prefer SEARCH RESULTS with citations.\n"
    "- If unsure, say: I could not verify that from available sources.\n"
)

def get_facts_text():
    return FACTS_TEXT
