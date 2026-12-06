"""Who the list is for: the kind of work wanted, what is too far from it, and the languages spoken.

match.py scores every posting against this. It is a hand-weighted linear model on purpose: each
theme is a feature with a weight, so once enough postings have a yes/no from the person, the
weights can be fitted from those answers instead of set by hand.

The profile: an internal management consultant. Organisation-wide change, efficiency and strategy
work, the way a consulting firm does it, inside a UN agency. Not field operations, not a technical
specialism, not fundraising.

Terms are regular expressions matched on lower-case text with accents removed.
"title": terms that only count in the job title (too common in descriptions to mean anything there).
"""

# (key, Italian label shown on the TV, weight, terms, extra title-only terms)
THEMES = [
    ("consulting", "consulenza interna", 3, [
        r"management consult", r"internal consult", r"management analy", r"business analy",
        r"management advisory", r"advisory services", r"operating model",
        r"organi[sz]ational (review|design|development|effectiveness)",
    ], []),
    ("change", "trasformazione e change management", 3, [
        r"business transformation", r"organi[sz]ational transformation", r"transformation (agenda|programme|office|initiative)",
        r"change management", r"organi[sz]ational change", r"change (initiative|agenda|process|programme)s?\b",
        r"\breforms?\b", r"restructur", r"moderni[sz]ation",
    ], [r"transformation", r"\bchange\b"]),
    ("efficiency", "efficienza e processi", 3, [
        r"efficienc", r"process (improvement|re-?engineering|optimi[sz]ation|redesign|mapping)",
        r"business process", r"continuous improvement", r"\blean\b", r"cost (saving|reduction|efficien|optimi)",
        r"streamlin", r"simplif", r"operational excellence",
    ], [r"\bprocess", r"optimi[sz]ation"]),
    ("un_reform", "riforma ONU e servizi comuni", 3, [
        r"\bun reform", r"common back office", r"common (services|premises)", r"shared services?",
        r"business operations strateg", r"efficiency agenda", r"development coordination office",
        r"global shared", r"un development system reform",
    ], []),
    ("strategy", "strategia e pianificazione", 2, [
        r"strateg(y|ic) (planning|plan|development|review|advice|advisory|initiatives?)\b",
        r"corporate (strategy|planning)", r"business plan", r"\broadmap",
    ], [r"strateg", r"\bplanning\b"]),
    ("performance", "performance e risultati", 2, [
        r"performance (management|improvement|measurement|indicators)", r"corporate performance",
        r"\bkpis?\b", r"key performance indicator", r"benchmark",
    ], [r"\bperformance\b"]),
    ("innovation", "innovazione organizzativa", 2, [
        r"business innovation", r"innovation (strategy|agenda|portfolio|unit|division|office)",
        r"new ways of working", r"business model",
    ], [r"innovation"]),
    ("supply_chain", "strategia di supply chain", 2, [
        r"supply chain (strategy|planning|optimi[sz]ation|design|transformation)",
        r"end-to-end supply chain", r"network (design|optimi[sz]ation)",
    ], []),
    ("analysis", "analisi per le decisioni", 1, [
        r"data-driven", r"quantitative analy", r"business cases?\b", r"cost[- ]benefit",
        r"financial model", r"scenario (analysis|planning)",
    ], []),
    ("projects", "gestione di progetti", 1, [
        r"project management", r"programme management", r"\bpmo\b", r"stakeholder (management|engagement)",
    ], []),
]

# Job titles from other lines of work. One of these in the title sinks the posting, unless the
# title also names one of the themes ("Logistics Officer, Supply Chain Planning").
AWAY_TITLES = [
    r"financ", r"account", r"budget", r"treasur", r"investment", r"audit", r"\brisk", r"compliance",
    r"legal", r"judicial", r"lawyer", r"investigat", r"forensic", r"ombuds",
    r"engineer", r"architect", r"procure", r"contracts? management", r"property management",
    r"communicat", r"public information", r"\bmedia\b", r"editor", r"translat", r"interpret",
    r"human resources", r"\bhr\b", r"recruit", r"benefits", r"\btalent\b",
    r"security", r"medical", r"\bhealth\b", r"nutrition", r"agronom", r"fisher", r"forest", r"veterinar",
    r"livestock", r"irrigation", r"agribusiness", r"\bland\b", r"climate", r"environment", r"energy",
    r"economist", r"economic affairs", r"statistic", r"human rights", r"political affairs",
    r"humanitarian affairs", r"civil affairs", r"protection", r"gender", r"child", r"conflict",
    r"information (systems?|technology|management|analyst)", r"\bit\b", r"telecommunic", r"software",
    r"developer", r"data (analyst|specialist|scientist|engineer)", r"analytics", r"digital product",
    r"product (manager|owner|specialist)", r"evaluation", r"logistics", r"warehouse", r"fleet",
    r"aviation", r"shipping", r"travel", r"administrative", r"special assistant", r"liaison",
    r"sustainable development", r"policy specialist", r"education", r"\bsocial\b",
]

# Titles that are out even when they also name a theme ("Partnerships Officer (Innovation)"):
# fundraising and partnerships, building digital products, and field operations.
NEVER_TITLES = [
    r"partnership", r"fundrais", r"resource mobili", r"donor", r"digital product",
    r"product (manager|owner|specialist|lead)", r"\bfield\b", r"emergency",
]

# In the description: work that needs field or front-line operations experience.
FIELD_WORK = [
    r"field experience", r"experience in the field", r"field operations", r"emergency operations",
    r"hardship duty station", r"experience in (a )?(humanitarian|emergency) (context|setting|operation)",
    r"deep field", r"non-family duty station",
]

# Languages spoken well enough to work in. A posting that requires another one is left out.
LANGUAGES_SPOKEN = ["english", "italian"]
LANGUAGES_OTHER = ["french", "spanish", "arabic", "russian", "chinese", "portuguese"]

# Points needed for one, two and three stars.
STARS = (10, 17, 22)
