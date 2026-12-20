"""Serve the real jobhunt web UI against a synthetic demo dataset.

Used to record the landing-page hero video and product stills. It wipes and
rebuilds `data/demo/` (gitignored), seeds a made-up candidate (the packaged
sample profile, Alex Morgan) and made-up companies, and serves the app on
127.0.0.1:8790 with every network- and model-facing step replaced by a timed
fake. The owner's own data in ~/.jobhunt and ~/Career is never touched: HOME
itself is pointed at data/demo/home for this process, so even a default path
resolves inside the demo folder.

    .venv/bin/python scripts/demo/serve.py            # rebuild everything, then serve
    .venv/bin/python scripts/demo/serve.py --no-build # keep the built UI in data/demo/static

Detached, the way the recorder expects it:

    nohup .venv/bin/python scripts/demo/serve.py > data/demo/serve.log 2>&1 &

Needs Node 20+ on PATH (or nvm's v24.14.1) to build the UI, and LaTeX for the
master CV and template thumbnails.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import pathlib
import shutil
import socket
import subprocess
import sys
import threading

REPO = pathlib.Path(__file__).resolve().parents[2]
DEMO = REPO / "data" / "demo"
HOME = DEMO / "home"
JOBHUNT_HOME = HOME / ".jobhunt"
STATIC = DEMO / "static"
CAREER = HOME / "Career" / "Job_Applications"
PORT = 8790

# The real home, only to find nvm's node for the UI build.
REAL_HOME = pathlib.Path(os.environ.get("HOME", str(pathlib.Path.home())))
# Before any jobhunt import: config.py reads both once, at import.
os.environ["HOME"] = str(HOME)
os.environ["JOBHUNT_HOME"] = str(JOBHUNT_HOME)
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))


# --- nothing leaves this machine -------------------------------------------------

_LOOPBACK = {"127.0.0.1", "::1", "localhost", "0.0.0.0", "::"}


def _is_loopback(host: object) -> bool:
    return host is None or str(host) in _LOOPBACK or str(host).startswith("127.")


def guard_network() -> None:
    """Refuse every outbound connection that is not to this machine.

    The fakes below replace every step that would fetch a job board, an FX
    rate or a model, so this should never fire. It is here so a missed path
    fails loudly instead of quietly reaching the internet.
    """
    real_connect = socket.socket.connect
    real_connect_ex = socket.socket.connect_ex
    real_getaddrinfo = socket.getaddrinfo

    def connect(self, address):  # noqa: ANN001
        host = address[0] if isinstance(address, tuple) else None
        if self.family in (socket.AF_INET, socket.AF_INET6) and not _is_loopback(host):
            raise ConnectionRefusedError(f"demo: outbound connection to {host} blocked")
        return real_connect(self, address)

    def connect_ex(self, address):  # noqa: ANN001
        host = address[0] if isinstance(address, tuple) else None
        if self.family in (socket.AF_INET, socket.AF_INET6) and not _is_loopback(host):
            raise ConnectionRefusedError(f"demo: outbound connection to {host} blocked")
        return real_connect_ex(self, address)

    def getaddrinfo(host, *args, **kwargs):  # noqa: ANN001
        if not _is_loopback(host if not isinstance(host, bytes) else host.decode()):
            raise socket.gaierror(f"demo: lookup of {host} blocked")
        return real_getaddrinfo(host, *args, **kwargs)

    socket.socket.connect = connect
    socket.socket.connect_ex = connect_ex
    socket.getaddrinfo = getaddrinfo


# --- the scratch folder ---------------------------------------------------------


def reset(build: bool) -> None:
    DEMO.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(HOME, ignore_errors=True)
    HOME.mkdir(parents=True)
    if build or not (STATIC / "index.html").exists():
        build_ui()


def build_ui() -> None:
    """Build the interface into data/demo/static, never into jobhunt/web/static."""
    env = dict(os.environ, NPM_CONFIG_UPDATE_NOTIFIER="false")
    node_bin = REAL_HOME / ".nvm/versions/node/v24.14.1/bin"
    if node_bin.is_dir():
        env["PATH"] = f"{node_bin}:{env.get('PATH', '')}"
    subprocess.run(
        ["npx", "vite", "build", "--outDir", str(STATIC), "--emptyOutDir"],
        cwd=REPO / "ui",
        env=env,
        check=True,
    )


def write_config() -> pathlib.Path:
    import yaml

    from jobhunt import config as config_module

    path = config_module.write_default()
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    raw["tailoring"]["applications_root"] = str(CAREER / "Tailored CVs")
    raw["tailoring"]["master_tex"] = str(CAREER / "CV_Source" / "master.tex")
    raw["tailoring"]["profile_json"] = str(CAREER / "CV_Source" / "profile.json")
    raw["http"]["user_agent"] = "jobhunt-demo/0.2"
    raw.setdefault("outreach", {})["provider"] = "stub"
    path.write_text(yaml.safe_dump(raw, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return path


def check_paths(cfg) -> None:  # noqa: ANN001
    """Every path the app will write must sit under data/demo."""
    from jobhunt.cv import store as cvstore

    paths = [
        cfg.path, cfg.db_path, cfg.data_dir,
        pathlib.Path(str(cfg.get("ranking", "batch_path"))),
        pathlib.Path(str(cfg.get("tailoring", "applications_root"))),
        cvstore.master_path(cfg), cvstore.profile_path(cfg),
    ]
    for path in paths:
        resolved = pathlib.Path(path).expanduser().resolve()
        if DEMO.resolve() not in resolved.parents:
            raise SystemExit(f"demo: refusing to run, {resolved} is outside {DEMO}")


# --- seeding --------------------------------------------------------------------


def seed(cfg) -> None:  # noqa: ANN001
    import yaml

    from jobhunt import preferences as prefs_module
    from jobhunt.db.session import upgrade_to_head
    from jobhunt.discovery import feeds as feeds_module
    from jobhunt.rank import deterministic
    from jobhunt.web import filters as webfilters

    cfg.data_dir.mkdir(parents=True, exist_ok=True)
    cfg.raw_dir.mkdir(parents=True, exist_ok=True)
    upgrade_to_head(cfg.db_path)
    deterministic.install_user_copies(cfg)
    feeds_module.seed(cfg)

    import demo_data as data

    # One bar for every market. See demo_data.BAR.
    filters_file = prefs_module.filters_path(cfg)
    document = yaml.safe_load(filters_file.read_text(encoding="utf-8"))
    for profile in (document.get("profiles") or {}).values():
        if isinstance(profile, dict):
            profile["min_score_to_surface"] = data.BAR
    filters_file.write_text(yaml.safe_dump(document, sort_keys=False, allow_unicode=True), encoding="utf-8")

    prefs, _ = prefs_module.load(cfg)
    prefs = webfilters.apply(prefs, data.FILTERS)
    prefs.title_groups = dict(data.TITLE_GROUPS)
    prefs_module.save(cfg, prefs)

    seed_jobs(cfg)
    seed_fx(cfg)
    seed_profile(cfg)
    seed_outreach(cfg)
    seed_past_run(cfg)


def seed_jobs(cfg) -> None:  # noqa: ANN001
    import random

    import demo_data as data

    from jobhunt import store
    from jobhunt.db.models import Board, Company, Job, Score, utcnow
    from jobhunt.db.session import session_scope
    from jobhunt.rank import deterministic

    now = utcnow()
    rng = random.Random(11)
    board_sources = {"greenhouse", "ashby", "lever", "workable", "recruitee", "smartrecruiters"}
    feeds = {"remotive", "remoteok", "wwr"}
    filler_reasons = [
        "A reasonable stack match, but the scope is mostly maintenance of an older service.",
        "Backend work is a small part of a role that is mainly data engineering.",
        "Good Python fit at a lower level than his current role.",
        "Platform work on a cloud he has not used, with little API design.",
    ]

    with session_scope(cfg.db_path) as session:
        companies: dict[str, Company] = {}
        for slug, co in data.COMPANIES.items():
            company = Company(
                name=co.name, normalized_name=co.name.lower(), domain=f"{slug}.example",
                yc_batch=co.yc_batch, team_size=co.team_size, country=co.country,
            )
            session.add(company)
            companies[slug] = company
        session.flush()

        boards: dict[tuple[str, str], Board] = {}

        def board_for(source: str, slug: str, market: str) -> Board | None:
            if source in feeds:
                token = "remote-programming-jobs" if source == "wwr" else "all"
                return session.query(Board).filter_by(provider=source, token=token).first()
            if source not in board_sources:
                return None
            key = (source, slug)
            if key not in boards:
                board = Board(
                    provider=source, token=slug, company_id=companies[slug].id,
                    discovered_via="apply_url", status="validated", tier="hot", market=market,
                    last_fetched_at=now - dt.timedelta(hours=20), last_job_count=rng.randint(4, 30),
                )
                session.add(board)
                session.flush()
                boards[key] = board
            return boards[key]

        for index, posting in enumerate(data.POSTINGS):
            co = data.COMPANIES[posting.co]
            external = str(4100000 + index * 7919) if posting.source != "ashby" else (
                f"{rng.getrandbits(32):08x}-{rng.getrandbits(16):04x}-4{rng.getrandbits(12):03x}"
            )
            board = board_for(posting.source, posting.co, posting.market)
            text = data.description(posting)
            salary = posting.salary
            job = Job(
                external_id=external, source=posting.source, market=posting.market,
                company_id=companies[posting.co].id, board_id=board.id if board else None,
                title=posting.title, title_normalized=posting.title.lower(),
                seniority=posting.seniority, role_family="backend",
                location_raw=posting.location, country=posting.country, city=posting.city,
                remote_type=posting.remote, employment_type="full_time",
                salary_min=salary[0] if salary else None, salary_max=salary[1] if salary else None,
                salary_currency=salary[2] if salary else None,
                salary_period="year" if salary else None, salary_is_stated=bool(salary),
                description_md=text, description_text=text, description_lang="en",
                jd_completeness="full", jd_source="ats",
                posted_at=now - dt.timedelta(days=posting.posted_days, hours=rng.randint(1, 20)),
                apply_url=data.apply_url(posting, external),
                source_url=data.apply_url(posting, external),
                poster_name=posting.poster,
                first_seen_at=now - dt.timedelta(days=posting.posted_days),
                last_seen_at=now - dt.timedelta(hours=rng.randint(1, 12)),
                missed_runs=0, is_active=True,
            )
            session.add(job)
            session.flush()

            score_value = posting.score
            reasoning = posting.reasoning
            if posting.passed and score_value is None:
                # Gated in an earlier run, well below the near misses.
                score_value = round(rng.uniform(0.28, 0.52), 2)
                reasoning = rng.choice(filler_reasons)
            codes = list(posting.fail_codes)
            notes = {
                "passed": posting.passed,
                "reasons": [deterministic.REASON_LABELS.get(code, code) for code in codes],
                "codes": codes,
                "boost": 1.0,
                "tz_overlap_hours": None,
            }
            session.add(Score(
                job_id=job.id, profile=posting.market, deterministic_pass=posting.passed,
                deterministic_notes=notes,
                llm_score=score_value if posting.passed else None,
                llm_reasoning=reasoning if posting.passed else None,
                llm_model="claude-code-print" if posting.passed else None,
                scored_at=now - dt.timedelta(hours=rng.randint(2, 30)),
            ))
        store.meta_set(session, "demo.seeded_at", now.isoformat())


def seed_fx(cfg) -> None:  # noqa: ANN001
    from jobhunt.web import fx

    rates = {"USD": 1.0, "EUR": 0.918, "GBP": 0.784, "TRY": 48.02, "CHF": 0.86, "PLN": 3.94}
    path = fx.cache_path(cfg)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"rates": rates, "fetched_at": dt.datetime.now(dt.UTC).isoformat()}),
        encoding="utf-8",
    )


def seed_profile(cfg) -> None:  # noqa: ANN001
    from jobhunt.cv import master, model, templates
    from jobhunt.cv import store as cvstore

    sample = templates.BUILTIN_DIR / templates.SAMPLE_NAME
    profile = model.parse(json.loads(sample.read_text(encoding="utf-8")))
    cvstore.write(cfg, profile)
    outcome = master.generate(cfg)
    print(f"demo: master CV generated: {getattr(outcome, 'ok', outcome)}", flush=True)


def seed_outreach(cfg) -> None:  # noqa: ANN001
    import demo_data as data

    from jobhunt.db.models import Job
    from jobhunt.db.session import session_scope
    from jobhunt.outreach import service, stub

    with session_scope(cfg.db_path) as session:
        job = session.query(Job).filter(Job.poster_name.is_not(None)).first()
        job_id = job.id
    added = service.add_contact(cfg, job_id, origin="job_poster", **data.OUTREACH_CONTACT)
    contact_id = added["contact_id"]
    service.set_status(cfg, contact_id, is_connection=False, can_send_inmail=True)
    service.draft(cfg, job_id, contact_id, stub.StubProvider(cfg))


def seed_past_run(cfg) -> None:  # noqa: ANN001
    """One finished run from yesterday morning, so the run list has history."""
    import dataclasses

    import fakes

    from jobhunt.web import app as app_module
    from jobhunt.web import history
    from jobhunt.web.runs import GateBatch, GatePlan, GateReport

    when = dt.datetime.now(dt.UTC).replace(tzinfo=None) - dt.timedelta(days=1)
    started = when.replace(hour=7, minute=14, second=52, microsecond=0)
    finished = started + dt.timedelta(minutes=6, seconds=41)
    run_id = started.strftime(history.ID_FORMAT)
    # The same list the corpus holds now, so the idle Run page agrees with
    # itself before the next run starts.
    results = app_module._last_shortlist(cfg)
    rank = fakes.rank_report(1.0)
    rank.corpus, rank.scored, rank.passed = 17_906, 2_461, 118
    rank.failed = rank.scored - rank.passed
    rank.skipped = 15_445
    rank.reasons = [
        dataclasses.replace(reason, count=max(1, int(reason.count * 0.134))) for reason in rank.reasons
    ]
    rank.by_market = {"global_remote": 79, "yc": 24, "tr_local": 15}
    gate = GateReport(
        plan=GatePlan(
            batches=[
                GateBatch(label="global_remote", size=41, status="done"),
                GateBatch(label="yc", size=19, status="done"),
                GateBatch(label="tr_local", size=12, status="done"),
            ],
            jobs=72, held_by_company_cap=2, bar=0.70,
        ),
        rounds=1, scored=72,
        verdicts=[],
    )
    payload = {
        "phase": "done", "running": False, "outcome": "completed", "error": None, "degraded": [],
        "counters": {"boards_done": 46, "jobs_total": 2_874, "passed": rank.passed},
        "run_id": run_id, "started_at": started.isoformat(), "finished_at": finished.isoformat(),
        "resumable": False, "paused": False,
        "rank": dataclasses.asdict(rank),
        "gate": dataclasses.asdict(gate),
        "results": results, "last_seq": 0,
    }
    history.save(cfg, run_id, payload)


# --- the app ------------------------------------------------------------------------


def patch_app(cfg) -> None:  # noqa: ANN001
    import fakes

    from jobhunt.web import agent, fx
    from jobhunt.web import app as app_module
    from jobhunt.web import tailor as tailor_module

    app_module.STATIC_DIR = STATIC

    def build_pipeline(config, state):  # noqa: ANN001
        return fakes.DemoPipeline(config, state)

    app_module.build_pipeline = build_pipeline
    tailor_module.ClaudeSteps = lambda config, runner=None: fakes.DemoSteps(config, HOME)  # noqa: ARG005

    def no_model(*args, **kwargs):  # noqa: ANN002, ANN003
        raise RuntimeError("demo: model calls are disabled")

    agent.run = no_model

    def no_fx(base):  # noqa: ANN001
        return json.loads(fx.cache_path(cfg).read_text(encoding="utf-8"))["rates"]

    fx._http_fetch = no_fx


def warm_previews(cfg) -> None:  # noqa: ANN001
    """Build every template's preview once, so thumbnails load at once on screen."""
    from jobhunt.cv import preview, templates

    for template in templates.all_templates(cfg):
        try:
            preview.preview(cfg, template.id)
        except Exception as exc:  # noqa: BLE001
            print(f"demo: preview of {template.id} failed: {exc}", flush=True)
    print("demo: template previews ready", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--no-build", action="store_true", help="Reuse data/demo/static if it exists.")
    parser.add_argument("--port", type=int, default=PORT)
    args = parser.parse_args()
    if args.port in (8765, 5173):
        raise SystemExit("demo: ports 8765 and 5173 belong to the real app")

    reset(build=not args.no_build)
    guard_network()

    from jobhunt import config as config_module

    if config_module.HOME_DIR != JOBHUNT_HOME:
        raise SystemExit(f"demo: jobhunt resolved its home to {config_module.HOME_DIR}")
    write_config()
    cfg = config_module.load()
    check_paths(cfg)
    seed(cfg)
    patch_app(cfg)
    warm_previews(cfg)

    import uvicorn

    from jobhunt.web.app import create_app

    os.chdir(HOME)
    application = create_app(config=cfg)
    print(f"demo: serving http://127.0.0.1:{args.port}", flush=True)
    # No idle watch: the demo server stays up until it is killed.
    uvicorn.run(application, host="127.0.0.1", port=args.port, log_level="warning")


if __name__ == "__main__":
    threading.current_thread().name = "demo"
    main()
