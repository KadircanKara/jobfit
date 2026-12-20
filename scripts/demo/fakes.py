"""Stand-ins for the parts of a run that would reach the network or a model.

`DemoPipeline` drives the real RunSupervisor through every phase on a timer,
the way tests/test_web_runs.py `FakePipeline` does, and `DemoSteps` drives the
real TailorBatch the way tests/test_web_tailor.py `FakeSteps` does. Everything
else the browser sees (the supervisor, the event log, the shortlist query, the
batch loop) is the app's own code.
"""
from __future__ import annotations

import pathlib
import threading
import time
from typing import Any

import demo_data as data

from jobhunt.config import Config
from jobhunt.db.models import Company, Job, Score
from jobhunt.db.session import session_scope
from jobhunt.rank import deterministic
from jobhunt.web.runs import DropReason, GateBatch, GatePlan, RankReport

# How long each phase takes on screen, in seconds.
SYNC_SECONDS = 5.0
RANK_SECONDS = 1.8
GATE_SECONDS = 3.2
SHORTLIST_SECONDS = 0.7


def rank_report(fraction: float = 1.0) -> RankReport:
    """Stage 1 as it stands `fraction` of the way through the corpus."""
    scored = int(data.CORPUS * fraction)
    passed = int(sum(data.PASSED_BY_MARKET.values()) * fraction)
    reasons = [
        DropReason(
            code=code,
            label=deterministic.REASON_LABELS.get(code, code),
            count=int(count * fraction),
            tunable=code in deterministic.TUNABLE_REASONS,
        )
        for code, count in data.RANK_REASONS
    ]
    reasons.sort(key=lambda reason: (reason.count, reason.code), reverse=True)
    return RankReport(
        corpus=data.CORPUS,
        scored=scored,
        passed=passed,
        failed=scored - passed,
        skipped=0,
        by_market={market: int(count * fraction) for market, count in data.PASSED_BY_MARKET.items()},
        reasons=reasons,
        fx_source="cache",
        fx_age_hours=0.2,
    )


def board_jobs(source: str, index: int) -> int:
    """A plausible new-or-updated count for one board, stable across runs."""
    base = {"greenhouse": 46, "ashby": 31, "lever": 27, "workable": 38, "smartrecruiters": 52,
            "recruitee": 19, "remotive": 140, "kariyer_net": 88}.get(source, 25)
    wobble = ((index * 37 + len(source) * 11) % 23) - 11
    return max(3, base + wobble)


def gated_jobs(config: Config) -> dict[str, list[dict[str, Any]]]:
    """The seeded jobs that carry a gate verdict, as verdict rows, by market."""
    out: dict[str, list[dict[str, Any]]] = {}
    with session_scope(config.db_path) as session:
        found = (
            session.query(Job, Company, Score)
            .join(Company, Job.company_id == Company.id)
            .join(Score, (Score.job_id == Job.id) & (Score.profile == Job.market))
            .filter(Score.llm_score.is_not(None))
            .all()
        )
        for job, company, score in found:
            out.setdefault(job.market, []).append({
                "job_id": job.id,
                "title": job.title,
                "company": company.name,
                "source": job.source,
                "market": job.market,
                "score": score.llm_score,
                "reasoning": score.llm_reasoning or "",
                "red_flags": [],
            })
    return out


class DemoPipeline:
    """The supervisor's Pipeline protocol, on a timer and against the seeded DB."""

    def __init__(self, config: Config, state: Any) -> None:
        self.config = config
        self.state = state
        self._boards = dict(data.SYNC_BOARDS)
        total_boards = sum(self._boards.values())
        self._per_board = SYNC_SECONDS / total_boards
        seeded = gated_jobs(config)
        sizes = dict(data.GATE_BATCHES)
        others = data.other_verdicts(sizes, {market: len(rows) for market, rows in seeded.items()})
        # Each market's batch: the seeded jobs, spread among the rest.
        self._verdicts: dict[str, list[dict[str, Any]]] = {}
        for market, _ in data.GATE_BATCHES:
            rows = list(others.get(market, []))
            for offset, row in enumerate(seeded.get(market, [])):
                rows.insert(min(len(rows), offset * 3 + 1), row)
            self._verdicts[market] = rows

    # --- sync ---------------------------------------------------------------

    def sources(self) -> list[str]:
        return [source for source, _ in data.SYNC_BOARDS]

    def boards_for(self, source: str) -> list[int]:
        return list(range(self._boards[source]))

    def fetch_board(self, source: str, board: int) -> int:
        time.sleep(self._per_board)
        return board_jobs(source, board)

    # --- rank ---------------------------------------------------------------

    def rank(self) -> RankReport:
        steps = 5
        for step in range(1, steps):
            time.sleep(RANK_SECONDS / steps)
            partial = rank_report(step / steps)
            # The same place the real on_rank hook writes a partial report.
            if self.state.supervisor is not None:
                self.state.supervisor.state.rank = partial
            # The page pulls the run state whenever a rank event arrives, so a
            # line per step keeps the panel filling at the pace it ranks.
            self.state.log.emit(
                phase="rank",
                message=f"ranking · {partial.scored:,} of {partial.corpus:,} scored",
            )
        time.sleep(RANK_SECONDS / steps)
        return rank_report(1.0)

    # --- the fit gate -------------------------------------------------------

    def gate_batches(self) -> GatePlan:
        if getattr(self, "_gated", False):
            return GatePlan()
        self._gated = True
        return GatePlan(
            batches=[
                GateBatch(label=market, size=size, payload={"jobs": [
                    {"job_id": row["job_id"]} for row in self._verdicts[market]
                ]})
                for market, size in data.GATE_BATCHES
            ],
            jobs=sum(size for _, size in data.GATE_BATCHES),
            held_by_company_cap=4,
            bar=data.BAR,
        )

    def gate(self, batch: GateBatch) -> list[dict[str, Any]]:
        self.state.log.emit(phase="gate", message=f"{batch.label} · scoring {batch.size} jobs")
        share = batch.size / sum(size for _, size in data.GATE_BATCHES)
        time.sleep(GATE_SECONDS * share)
        return list(self._verdicts[batch.label])

    # --- shortlist ----------------------------------------------------------

    def shortlist(self) -> list[dict[str, Any]]:
        """The same rows the app rebuilds from the DB, without the liveness
        check, which would fetch every posting."""
        from jobhunt import preferences as prefs_module
        from jobhunt.render import review
        from jobhunt.web.engine import NEAR_MISSES, row_from_card

        time.sleep(SHORTLIST_SECONDS)
        wanted, _ = prefs_module.load(self.config)
        rows = [row_from_card(card) for card in review.shortlist(self.config, limit=wanted.top_n)]
        rows += [
            row_from_card(card) | {"below_bar": True}
            for card in review.near_misses(self.config, limit=NEAR_MISSES)
        ]
        return rows


# --- tailoring ----------------------------------------------------------------

PREPARE_SECONDS = 0.5
TAILOR_SECONDS = 1.5
REVIEW_SECONDS = 0.8

# The job whose first cut the reviewer sends back, when it is in the batch.
CAUGHT_AT = "Bramble AI"

# The reviewer's finding on that job's first cut, in the shape the real
# cv-jd-reviewer returns and tailor._finding_line reads. The sample profile
# lists AWS but never Terraform, so the claim is an embellishment.
FINDING = {
    "claim": "Ran the Terraform setup behind the team's AWS platform",
    "location": "Experience, Northwind Analytics",
    "master_says": "nothing about Terraform",
    "why": "not in the master CV",
}
CAUGHT_FIT = 0.84


class DemoSteps:
    """The tailoring steps: a real folder and a real cv.tex, no model calls."""

    def __init__(self, config: Config, home: pathlib.Path) -> None:
        self.config = config
        self.home = home
        self._score: dict[str, float] = {}
        self._reviews: dict[str, int] = {}
        self._lock = threading.Lock()

    def _folder_name(self, job_id: int) -> tuple[str, float | None]:
        with session_scope(self.config.db_path) as session:
            job = session.get(Job, job_id)
            company = session.get(Company, job.company_id) if job and job.company_id else None
            score = session.query(Score).filter(Score.job_id == job_id).first()
            name = f"{company.name if company else 'Unknown'} - {job.title if job else job_id}"
            return name.replace("/", "-"), (score.llm_score if score else None)

    def prepare(self, job_id: int, template_id: str | None) -> str:
        time.sleep(PREPARE_SECONDS)
        name, _ = self._folder_name(job_id)
        root = pathlib.Path(str(self.config.get("tailoring", "applications_root")))
        folder = root / name
        folder.mkdir(parents=True, exist_ok=True)
        with session_scope(self.config.db_path) as session:
            job = session.get(Job, job_id)
            (folder / "jd.txt").write_text(job.description_md or job.title, encoding="utf-8")
        display = "~/" + str(folder.relative_to(self.home))
        _, score = self._folder_name(job_id)
        with self._lock:
            self._score[display] = score or 0.87
            self._template = template_id
        return display

    def _real(self, folder: str) -> pathlib.Path:
        return pathlib.Path(folder).expanduser()

    def tailor(self, folder: str, findings: list[str]) -> str:
        time.sleep(TAILOR_SECONDS)
        from jobhunt.cv import builds, templates
        from jobhunt.cv import store as cvstore

        saved = cvstore.read(self.config)
        template = templates.get(self.config, getattr(self, "_template", None) or "classic")
        tex = builds.fill(template.text(), saved.profile, trusted=True)
        (self._real(folder) / "cv.tex").write_text(tex, encoding="utf-8")
        return "verify_cv: ALL HARD CHECKS PASSED"

    def delivered(self, folder: str) -> bool:
        return True

    def review(self, folder: str, verifier: str) -> dict[str, Any]:
        time.sleep(REVIEW_SECONDS)
        with self._lock:
            seen = self._reviews.get(folder, 0)
            self._reviews[folder] = seen + 1
        # One job has a claim the reviewer catches in round one, fixed in round two.
        caught = pathlib.Path(folder).name.startswith(CAUGHT_AT)
        if caught and seen == 0:
            return {
                "verdict": "revise",
                "fit": {"score": CAUGHT_FIT},
                "fabrication": {"passed": False, "findings": [FINDING]},
            }
        # The reviewer's fit sits just under the gate's score for the posting.
        fit = CAUGHT_FIT if caught else round(self._score.get(folder, 0.87) - 0.02, 2)
        return {"verdict": "approve", "fit": {"score": fit}, "fabrication": {"passed": True, "findings": []}}

    def mark(self, job_id: int, status: str) -> None:
        return None

    def pages(self, folder: str) -> int | None:
        return 1
