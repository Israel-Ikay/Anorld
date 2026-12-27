# memory.py - Anorld AI
# DEPRECATED: Facts live in facts.py only. Do not duplicate facts here.
# This file kept only so old imports do not break.

try:
    from facts import FACTS_TEXT, get_facts_text
except Exception:
    FACTS_TEXT = ""
    def get_facts_text():
        return ""

def get_memory_text():
    return get_facts_text()
