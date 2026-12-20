"""The synthetic world the demo runs against.

Every company, person and posting here is made up. Nothing is read from the
owner's own job search: the profile is the packaged sample (Alex Morgan), and
the companies are invented names chosen not to match real employers.
"""
from __future__ import annotations

import dataclasses
import random

# The bar every market surfaces at in the demo. The packaged filters.yaml uses
# three different bars, which the gate panel cannot draw as one line; a single
# bar is a legitimate user setting and reads better on screen.
BAR = 0.70


@dataclasses.dataclass(frozen=True)
class Co:
    name: str
    slug: str
    yc_batch: str | None = None
    team_size: int | None = None
    country: str | None = None


COMPANIES: dict[str, Co] = {
    co.slug: co
    for co in [
        Co("Halcyon Grid", "halcyongrid", team_size=140, country="GB"),
        Co("Bramble AI", "bramble-ai", yc_batch="W24", team_size=12, country="GB"),
        Co("Kestrel Health", "kestrelhealth", team_size=210, country="GB"),
        Co("Tailspin Data", "tailspindata", team_size=95, country="NL"),
        Co("Contoso Cloud", "contoso-cloud", team_size=480, country="NL"),
        Co("Larkspur Payments", "larkspur", team_size=160, country="GB"),
        Co("Orrin Labs", "orrinlabs", yc_batch="S23", team_size=18, country="US"),
        Co("Quarry Systems", "quarrysystems", team_size=70, country="DE"),
        Co("Lumenfield", "lumenfield", team_size=55, country="NL"),
        Co("Galata Ledger", "galataledger", team_size=85, country="TR"),
        Co("Ferrow Logistics", "ferrowlogistics", team_size=600, country="GB"),
        Co("Fabrikam Robotics", "fabrikam-robotics", team_size=230, country="DE"),
        Co("Copperline Bank", "copperline", team_size=900, country="GB"),
        Co("Saltmarsh Analytics", "saltmarsh", team_size=40, country="GB"),
        Co("Tidewell Energy", "tidewell", team_size=310, country="GB"),
        Co("Pellucid Search", "pellucid", yc_batch="W25", team_size=9, country="US"),
        Co("Hollowtree Games", "hollowtree", team_size=120, country="GB"),
        Co("Ostwind Mobility", "ostwind", team_size=260, country="DE"),
        Co("Sarnıç Data", "sarnicdata", team_size=35, country="TR"),
        Co("Kilnworks", "kilnworks", yc_batch="S24", team_size=14, country="US"),
        Co("Wrenfield Labs", "wrenfield", yc_batch="W23", team_size=26, country="US"),
        Co("Thistledown Insure", "thistledown", team_size=380, country="GB"),
        Co("Grachtwerk", "grachtwerk", team_size=65, country="NL"),
        Co("Sablecrest Security", "sablecrest", team_size=150, country="DE"),
        Co("Kuzeyrüzgarı Yazılım", "kuzeyruzgari", team_size=45, country="TR"),
    ]
}


@dataclasses.dataclass(frozen=True)
class Posting:
    co: str  # slug into COMPANIES
    title: str
    source: str
    market: str
    location: str
    remote: str  # remote | hybrid | onsite
    country: str | None
    city: str | None
    seniority: str | None
    score: float | None = None  # gate score; None means not gated
    passed: bool = True  # deterministic pass
    reasoning: str | None = None
    fail_codes: tuple[str, ...] = ()
    salary: tuple[int, int, str] | None = None
    posted_days: int = 3
    poster: str | None = None


# The jobs the shortlist is built from. Above the bar, then the near misses,
# then the rest of the corpus that never reaches the screen but fills the
# filters' vocabulary and the board counts.
POSTINGS: list[Posting] = [
    # --- above the bar ------------------------------------------------------
    Posting("halcyongrid", "Senior Backend Engineer, Platform", "greenhouse", "global_remote",
            "Remote (UK or EU)", "remote", "GB", None, "senior", 0.91,
            reasoning="Python and PostgreSQL platform work at Alex's level, and the Kafka telemetry "
                      "pipeline is close to the order-events system he built at Contoso Retail.",
            salary=(85000, 100000, "GBP"), posted_days=1,
            poster="Priya Raman"),
    Posting("bramble-ai", "Founding Backend Engineer", "ashby", "yc",
            "London, UK", "hybrid", "GB", "London", "senior", 0.88,
            reasoning="A small team wants someone to own the Python API layer and Postgres; his latency "
                      "work and the open-source Kafka tool are exactly the founding brief.",
            salary=(90000, 115000, "GBP"), posted_days=2),
    Posting("kestrelhealth", "Senior Backend Engineer", "lever", "global_remote",
            "Remote, United Kingdom", "remote", "GB", None, "senior", 0.86,
            reasoning="Clinical data APIs in Python on Kubernetes; leading 14 services through a "
                      "zero-downtime migration speaks directly to their reliability focus.",
            salary=(80000, 95000, "GBP"), posted_days=2),
    Posting("tailspindata", "Staff Platform Engineer", "greenhouse", "global_remote",
            "Remote (Europe)", "remote", "NL", None, "staff", 0.84,
            reasoning="Owns the Kafka and Kubernetes platform he already runs; staff scope is a step up, "
                      "but the migration he led is solid evidence for it.",
            salary=(105000, 125000, "EUR"), posted_days=4),
    Posting("larkspur", "Senior Backend Engineer, Payments", "ashby", "global_remote",
            "Remote (UK)", "remote", "GB", None, "senior", 0.82,
            reasoning="An event-driven payments ledger in Python and Kafka, a strong overlap with the "
                      "two-million-events-a-day pipeline on his CV.",
            salary=(88000, 104000, "GBP"), posted_days=3),
    Posting("contoso-cloud", "Platform Engineer, Kubernetes", "workable", "global_remote",
            "Amsterdam, Netherlands", "hybrid", "NL", "Amsterdam", "senior", 0.80,
            reasoning="Go and Kubernetes platform team; he has both, though Go is secondary to Python "
                      "on his CV and the role is hybrid in Amsterdam.",
            salary=(78000, 92000, "EUR"), posted_days=5),
    Posting("orrinlabs", "Backend Engineer (Python)", "lever", "yc",
            "Remote", "remote", None, None, "mid", 0.79,
            reasoning="Data APIs on PostgreSQL for a seed-stage team; his query-layer redesign is the "
                      "headline match. No salary stated.", posted_days=1),
    Posting("copperline", "Senior Python Engineer", "linkedin", "global_remote",
            "London, UK", "hybrid", "GB", "London", "senior", 0.77,
            reasoning="Python services for a retail bank's lending platform in London; good stack fit, "
                      "with regulated-industry experience listed as a plus he lacks.",
            salary=(82000, 96000, "GBP"), posted_days=6),
    Posting("quarrysystems", "Backend Engineer, Go", "recruitee", "global_remote",
            "Berlin, Germany", "hybrid", "DE", "Berlin", "mid", 0.76,
            reasoning="Go services and PostgreSQL in Berlin with remote weeks; a good stack match, and "
                      "his Go depth is what the interview would test.",
            salary=(70000, 85000, "EUR"), posted_days=3),
    Posting("lumenfield", "AI Platform Engineer", "remotive", "global_remote",
            "Remote (Europe)", "remote", None, None, "senior", 0.75,
            reasoning="Serving infrastructure for ML models on AWS and Kubernetes; the backend "
                      "fundamentals fit, with little ML exposure on the CV.", posted_days=2),
    Posting("galataledger", "Senior Backend Developer", "kariyer_net", "tr_local",
            "Istanbul, Türkiye", "hybrid", "TR", "Istanbul", "senior", 0.74,
            reasoning="Python microservices for a fintech ledger; the stack fits well, and two office "
                      "days a week in Istanbul are the open question.", posted_days=4),
    Posting("fabrikam-robotics", "Backend Engineer, Fleet Platform", "wwr", "global_remote",
            "Remote (Europe)", "remote", "DE", None, "mid", 0.72,
            reasoning="Fleet telemetry ingestion in Go and Kafka; relevant pipeline experience, though "
                      "robotics would be a new domain for him.", posted_days=5),
    # --- near misses --------------------------------------------------------
    Posting("saltmarsh", "Data Platform Engineer", "greenhouse", "global_remote",
            "London, UK", "hybrid", "GB", "London", "mid", 0.68,
            reasoning="A Spark-heavy data platform; his pipeline work transfers, but the role centres "
                      "on tooling he has not used.", posted_days=3),
    Posting("tidewell", "Senior Site Reliability Engineer", "smartrecruiters", "global_remote",
            "Remote (UK)", "remote", "GB", None, "senior", 0.66,
            reasoning="Kubernetes experience fits, but the posting wants deep AWS networking and a "
                      "heavy on-call rotation.", posted_days=7),
    Posting("pellucid", "ML Infrastructure Engineer", "ashby", "yc",
            "Remote", "remote", None, None, "senior", 0.64,
            reasoning="Asks for production GPU scheduling and vector search, neither of which is on "
                      "his CV.", posted_days=2),
    Posting("hollowtree", "Backend Engineer, Live Services", "workable", "global_remote",
            "London, UK", "onsite", "GB", "London", "mid", 0.62,
            reasoning="Strong distributed-systems overlap, but the game backend is C# on Azure, a "
                      "different language and cloud.", posted_days=9),
    Posting("ostwind", "Senior Backend Engineer (Kotlin)", "recruitee", "global_remote",
            "Berlin, Germany", "hybrid", "DE", "Berlin", "senior", 0.61,
            reasoning="A Kotlin and JVM shop; his Python and Go background would mean a language "
                      "switch from day one.", posted_days=6),
    Posting("sarnicdata", "Backend Developer", "kariyer_net", "tr_local",
            "Istanbul, Türkiye", "onsite", "TR", "Istanbul", "mid", 0.59,
            reasoning="Reasonable technical fit, but fluent Turkish is required for client work.",
            posted_days=8),
    # --- the rest of the corpus ---------------------------------------------
    Posting("kilnworks", "Founding Platform Engineer", "ashby", "yc", "Remote", "remote", None, None,
            "senior"),
    Posting("wrenfield", "Backend Engineer, Integrations", "greenhouse", "yc", "Remote (US)",
            "remote", "US", None, "mid", passed=False, fail_codes=("field_mismatch",)),
    Posting("thistledown", "Engineering Manager, Platform", "smartrecruiters", "global_remote",
            "London, UK", "hybrid", "GB", "London", "lead", passed=False,
            fail_codes=("title_unmatched",)),
    Posting("grachtwerk", "Senior Frontend Engineer", "recruitee", "global_remote",
            "Amsterdam, Netherlands", "hybrid", "NL", "Amsterdam", "senior", passed=False,
            fail_codes=("title_unmatched",)),
    Posting("sablecrest", "Security Engineer, Cloud", "greenhouse", "global_remote", "Berlin, Germany",
            "onsite", "DE", "Berlin", "senior", passed=False, fail_codes=("title_unmatched",)),
    Posting("kuzeyruzgari", "Junior Backend Developer", "kariyer_net", "tr_local", "Istanbul, Türkiye",
            "onsite", "TR", "Istanbul", "junior", passed=False, fail_codes=("seniority_low",)),
    Posting("halcyongrid", "Data Scientist, Forecasting", "greenhouse", "global_remote", "London, UK",
            "hybrid", "GB", "London", "mid", passed=False, fail_codes=("title_unmatched",)),
    Posting("kestrelhealth", "iOS Engineer", "lever", "global_remote", "Remote, United Kingdom",
            "remote", "GB", None, "mid", passed=False, fail_codes=("title_unmatched",)),
    Posting("contoso-cloud", "Site Reliability Engineer", "workable", "global_remote",
            "Amsterdam, Netherlands", "onsite", "NL", "Amsterdam", "mid"),
    Posting("tailspindata", "Backend Engineer, Ingestion", "greenhouse", "global_remote",
            "Remote (Europe)", "remote", None, None, "mid"),
    Posting("larkspur", "Software Engineer, Risk", "ashby", "global_remote", "London, UK", "hybrid",
            "GB", "London", "mid", passed=False, fail_codes=("seniority_low",),
            salary=(52000, 60000, "GBP")),
    Posting("ferrowlogistics", "Software Engineer, Backend", "smartrecruiters", "global_remote",
            "London, UK", "hybrid", "GB", "London", "mid"),
    Posting("fabrikam-robotics", "Embedded Software Engineer", "wwr", "global_remote",
            "Remote (Europe)", "remote", None, None, "senior", passed=False,
            fail_codes=("title_unmatched",)),
    Posting("copperline", "Java Developer", "linkedin", "global_remote", "London, UK", "onsite", "GB",
            "London", "mid", passed=False, fail_codes=("title_unmatched",)),
    Posting("lumenfield", "Machine Learning Engineer", "remoteok", "global_remote", "Remote",
            "remote", None, None, "senior"),
    Posting("quarrysystems", "Staff Backend Engineer", "recruitee", "global_remote",
            "Berlin, Germany", "onsite", "DE", "Berlin", "staff", passed=False,
            fail_codes=("auth_required",)),
    Posting("bramble-ai", "Product Designer", "ashby", "yc", "London, UK", "hybrid", "GB", "London",
            "mid", passed=False, fail_codes=("title_unmatched",)),
    Posting("galataledger", "DevOps Engineer", "kariyer_net", "tr_local", "Istanbul, Türkiye",
            "hybrid", "TR", "Istanbul", "mid"),
    Posting("ostwind", "Platform Engineer", "recruitee", "global_remote", "Berlin, Germany", "hybrid",
            "DE", "Berlin", "mid"),
    Posting("tidewell", "Backend Engineer, Trading", "smartrecruiters", "global_remote",
            "London, UK", "onsite", "GB", "London", "senior", passed=False,
            fail_codes=("field_mismatch",)),
    Posting("orrinlabs", "Senior Fullstack Engineer", "lever", "yc", "Remote (US)", "remote", "US",
            None, "senior", passed=False, fail_codes=("field_mismatch", "tz_overlap")),
    Posting("saltmarsh", "Analytics Engineer", "greenhouse", "global_remote", "London, UK", "hybrid",
            "GB", "London", "mid", passed=False, fail_codes=("title_unmatched",)),
]

# Boards per source the fake sync walks, and the source order on screen.
SYNC_BOARDS: list[tuple[str, int]] = [
    ("greenhouse", 12),
    ("ashby", 9),
    ("lever", 7),
    ("workable", 6),
    ("smartrecruiters", 5),
    ("recruitee", 4),
    ("remotive", 3),
    ("kariyer_net", 4),
]

# Stage-1 drop reasons, heaviest first, for a corpus of 18,412.
RANK_REASONS: list[tuple[str, int]] = [
    ("title_unmatched", 14930),
    ("field_mismatch", 6120),
    ("seniority_low", 2310),
    ("age", 1984),
    ("auth_required", 541),
    ("phrase_excluded", 407),
    ("tz_overlap", 219),
    ("company_blocked", 35),
]
CORPUS = 18412
PASSED_BY_MARKET = {"global_remote": 96, "yc": 27, "tr_local": 18}

# Gate batches this run: one per market, as `emit` groups them.
GATE_BATCHES: list[tuple[str, int]] = [("global_remote", 52), ("yc", 26), ("tr_local", 18)]

# Titles and companies for the verdicts on jobs that never reach the screen.
# Invented, like everything else here.
OTHER_TITLES = [
    "Backend Engineer", "Senior Software Engineer", "Platform Engineer", "Software Engineer II",
    "Senior Backend Developer", "Infrastructure Engineer", "Python Developer", "Cloud Engineer",
    "Senior Platform Engineer", "Backend Engineer, Billing", "Software Engineer, APIs",
    "Senior Engineer, Data Services", "Backend Engineer, Search", "Site Reliability Engineer",
    "Senior Go Engineer", "Software Engineer, Core Services", "Distributed Systems Engineer",
]
OTHER_COMPANIES = [
    "Brightwater Mobility", "Nimbleforge", "Ashgrove Health", "Rookery Finance", "Velmora",
    "Cindervale", "Driftmoor Energy", "Pebblestack", "Corvane", "Hartwell Freight",
    "Lindqvist & Moor", "Tamsin Cloud", "Bluefen", "Oakhaven Retail", "Quillstone",
    "Merrow Labs", "Fernhollow", "Zephyrine", "Ironbark Data", "Calloway Systems",
]
OTHER_REASONS = [
    "Mostly frontend work in React; the backend portion is small.",
    "Wants five years of Scala, which the CV does not show.",
    "On-site five days in a city outside his locations.",
    "Contract role through an agency with no stated rate.",
    "Java and Spring throughout; his Python and Go would not carry over.",
    "Heavy on-call for a 24/7 trading desk, with little design work.",
    "Requires an active security clearance.",
    "Junior scope and pay well below his current level.",
    "Data engineering in dbt and Snowflake rather than backend services.",
    "Reasonable stack match, but the team is building in Rust from scratch.",
    "Platform role on Azure and .NET; partial overlap at best.",
    "Good Python fit, but the posting is mostly maintenance of a legacy monolith.",
]

# Distribution of gate scores this run, ten buckets from 0.0 to 1.0.
SCORE_BUCKETS = [3, 9, 16, 19, 15, 12, 4, 0, 0, 0]


def other_verdicts(market_sizes: dict[str, int], taken: dict[str, int]) -> dict[str, list[dict]]:
    """Verdicts for the jobs this run gated that sit below the near misses.

    `taken` is how many verdicts per market the seeded jobs already account for.
    """
    rng = random.Random(7)
    pool = []
    for bucket, count in enumerate(SCORE_BUCKETS):
        for _ in range(count):
            pool.append(round(bucket / 10 + rng.uniform(0.005, 0.095), 2))
    rng.shuffle(pool)
    out: dict[str, list[dict]] = {}
    next_id = 5000
    for market, size in market_sizes.items():
        rows = []
        for _ in range(max(0, size - taken.get(market, 0))):
            score = pool.pop() if pool else round(rng.uniform(0.05, 0.55), 2)
            rows.append({
                "job_id": next_id,
                "title": rng.choice(OTHER_TITLES),
                "company": rng.choice(OTHER_COMPANIES),
                "source": rng.choice(["greenhouse", "ashby", "lever", "workable", "remotive"]),
                "market": market,
                "score": score,
                "reasoning": rng.choice(OTHER_REASONS),
                "red_flags": [],
            })
            next_id += 1
        out[market] = rows
    return out


def apply_url(posting: Posting, external_id: str) -> str:
    slug = COMPANIES[posting.co].slug
    words = "-".join(posting.title.lower().replace(",", "").replace("(", "").replace(")", "").split())
    return {
        "greenhouse": f"https://boards.greenhouse.io/{slug}/jobs/{external_id}",
        "ashby": f"https://jobs.ashbyhq.com/{slug}/{external_id}",
        "lever": f"https://jobs.lever.co/{slug}/{external_id}",
        "workable": f"https://apply.workable.com/{slug}/j/{external_id}/",
        "recruitee": f"https://{slug}.recruitee.com/o/{words}",
        "smartrecruiters": f"https://jobs.smartrecruiters.com/{slug}/{external_id}-{words}",
        "remotive": f"https://remotive.com/remote-jobs/software-dev/{words}-{external_id}",
        "remoteok": f"https://remoteok.com/remote-jobs/{external_id}-{words}",
        "wwr": f"https://weworkremotely.com/remote-jobs/{slug}-{words}",
        "linkedin": f"https://www.linkedin.com/jobs/view/{external_id}",
        "kariyer_net": f"https://www.kariyer.net/is-ilani/{slug}-{words}-{external_id}",
    }[posting.source]


def description(posting: Posting) -> str:
    co = COMPANIES[posting.co]
    return (
        f"## {posting.title} at {co.name}\n\n"
        f"{co.name} is hiring a {posting.title} to join a team of about {co.team_size or 20} people.\n\n"
        "### What you will do\n\n"
        "- Design, build and run backend services in Python or Go\n"
        "- Own APIs and data models on PostgreSQL, from schema to production\n"
        "- Keep event pipelines on Kafka fast and observable\n"
        "- Deploy on Kubernetes and improve the platform the team ships on\n\n"
        "### What we look for\n\n"
        "- Several years building production backend systems\n"
        "- Strong SQL and a feel for query performance\n"
        "- Experience with distributed systems and message queues\n"
        "- Clear written communication in a remote-friendly team\n"
    )


# Search preferences that read sensibly for Alex on the Filters panel.
FILTERS = {
    "titles": [
        "Backend Engineer",
        "Senior Backend Engineer",
        "Platform Engineer",
        "Backend Software Engineer",
        "Python Engineer",
        "AI Platform Engineer",
    ],
    "locations": ["United Kingdom", "Europe", "Worldwide"],
    "work_model": ["remote", "hybrid"],
    "job_types": ["full_time"],
    "experience_min": "mid",
    "experience_max": "staff",
    "min_salary": None,
    "currency": "GBP",
    "max_age": {"value": 30, "unit": "days"},
    "top_n": 15,
}

TITLE_GROUPS = {
    "Backend": ["Backend Engineer", "Senior Backend Engineer", "Python Engineer"],
    "Platform and AI": ["Platform Engineer", "AI Platform Engineer"],
}

# The person named on one posting, for the outreach drawer.
OUTREACH_CONTACT = {
    "full_name": "Priya Raman",
    "headline": "Engineering Manager, Platform at Halcyon Grid",
    "profile_url": "https://www.linkedin.com/in/example-priya-raman",
}
