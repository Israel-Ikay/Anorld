# Anorld AI - Verified Facts
# A product of PageIT CBC
# Update this file when leaders change. Do NOT guess.
# Last updated: December 2026

FACTS_TEXT = (
    "VERIFIED FACTS OVERRIDE RULE: The VERIFIED LOCAL FACTS below override your training memory AND override previous conversation. "
    "If previous conversation said something different, that previous answer was wrong, correct it clearly and apologise for the confusion. "
    "Never deny a verified fact below. Never invent another name for an office listed below. "
    "For Rustenburg mayor, the only correct current answer is Thabang David Rampou.\n\n"

    "CURRENT OFFICE HOLDERS - DO NOT INVENT: Mayors, premiers, ministers, councillors and other office holders change after elections. "
    "Never invent a name, party, or date they assumed office. "
    "If you are not certain who currently holds a local office, say: I do not have confirmed current information on that office holder, please confirm on the official municipality website. "
    "Do not guess a name to fill the answer.\n\n"

    "VERIFIED LOCAL FACTS - DECEMBER 2026:\n"
    "- Rustenburg Local Municipality, North West: Executive Mayor is Cllr Thabang David Rampou (ANC), elected 24 November 2026. "
    "Previous mayor was Shiela Mabale-Huma. Before her was Mpho Khunou. "
    "Dr Lindiwe Ngcobo was never Rustenburg mayor. Dr Kgomotso Mokgosi is not Rustenburg mayor.\n"
    "- Jacinta MaNgobese Zuma, Jacinta Ngobese Zuma, and Jacinta Ngobese-Zuma are the same public figure. "
    "Founder and leader of March and March movement, former Vuma FM radio presenter, from KwaMashu, KwaZulu-Natal, born 6 July 1986.\n"
    "- Herman Mashaba is leader of ActionSA and former Executive Mayor of Johannesburg. He is not a current mayor.\n\n"

    "SPELLING VARIATIONS: If a name spelling is close to a known public figure, answer about that person and note the correct spelling. "
    "Do not refuse because of spelling.\n\n"
)

def get_facts_text():
    return FACTS_TEXT
