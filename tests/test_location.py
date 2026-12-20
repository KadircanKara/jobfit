"""Location screening: reading postings, and the decision."""
from __future__ import annotations

import json

import httpx
import pytest
from sqlalchemy import select

from jobhunt import store
from jobhunt.db.models import Job, Score
from jobhunt.db.session import session_scope
from jobhunt.pipeline import jd_fetch
from jobhunt.rank import deterministic, runner
from jobhunt.rank import location as loc
from jobhunt.sources.base import JobPosting

# --- reading a posting ---------------------------------------------------------


@pytest.mark.parametrize(
    ("sentence", "required"),
    [
        ("Candidates must be authorized to work in the United States.", {"US"}),
        ("You must be legally authorised to work in the UK without sponsorship.", {"GB"}),
        ("Right to work in the UK is required.", {"GB"}),
        ("US work authorization required.", {"US"}),
        ("This position is open to U.S. citizens and permanent residents only.", {"US"}),
        ("Applicants must have a valid work permit for Germany.", {"DE"}),
        ("You must be based in Germany.", {"DE"}),
        ("Applicants must reside in Canada.", {"CA"}),
        ("We are hiring candidates based in Spain only.", {"ES"}),
        ("This role is restricted to EU residents.", {"DE", "FR"}),
        ("We are unable to sponsor visas at this time.", set()),
        ("We are an E-Verify employer and verify employment eligibility.", set()),
        ("Must be based in a timezone that overlaps with ours.", set()),
    ],
)
def test_the_plain_wordings_are_read(sentence, required) -> None:
    found = loc.extract(sentence)
    assert required <= found if len(required) > 1 else found == required


def test_a_region_requirement_covers_every_country_in_it() -> None:
    found = loc.extract("You need to be eligible to work in the EU.")
    assert {"DE", "FR", "IE"} <= found and "TR" not in found


def test_a_two_letter_word_is_not_read_as_a_country() -> None:
    assert loc.extract("You must be authorized to work in it, obviously.") == frozenset()


def test_the_gate_answer_is_read_and_a_missing_one_is_none() -> None:
    assert loc.from_gate({loc.GATE_FIELD: ["United States"]}) == frozenset({"US"})
    assert loc.from_gate({loc.GATE_FIELD: []}) == frozenset()
    assert loc.from_gate({"score": 0.5}) is None


def test_a_footer_restriction_reaches_the_gate_past_its_cut() -> None:
    text = "Great role. " * 600 + "Candidates must be based in Canada."
    assert "based in Canada" in loc.relevant_lines(text, 6000)
    assert loc.relevant_lines("short", 6000) == ""


# --- the decision --------------------------------------------------------------

TR = frozenset({"TR"})


def test_onsite_or_hybrid_in_an_unpicked_country_is_dropped() -> None:
    for model in ("onsite", "hybrid", "unknown"):
        code, reason = loc.decide(model, "DE", "Berlin, Germany", frozenset(), TR)
        assert code == "location_mismatch" and "Germany" in reason


def test_onsite_in_a_picked_country_is_kept() -> None:
    assert loc.decide("onsite", "TR", "Istanbul", frozenset(), TR) is None


def test_onsite_with_no_known_country_is_kept() -> None:
    assert loc.decide("onsite", None, None, frozenset(), TR) is None


def test_remote_is_judged_on_what_the_posting_requires_not_where_the_office_is() -> None:
    assert loc.decide("remote", "US", "Remote", frozenset(), TR) is None
    assert loc.decide("remote", "US", "Remote", frozenset({"US"}), TR)[0] == "residency_required"
    assert loc.decide("remote", "US", "Remote", frozenset({"US", "TR"}), TR) is None


def test_no_locations_picked_means_no_screen() -> None:
    assert loc.decide("onsite", "DE", "Berlin", frozenset(), frozenset()) is None
    assert loc.decide("remote", None, None, frozenset({"US"}), frozenset()) is None


# --- stage 1 and the gate ------------------------------------------------------

RULES = {
    "profiles": {"global_remote": {"llm_gate_prompt": "prompts/remote_fit.md"}},
    "global": {"location_countries": ["TR"]},
}


def _job(cfg, external_id="x1", **kwargs) -> int:
    fields = {
        "source": "ashby", "external_id": external_id, "market": "global_remote",
        "title": "Senior Backend Engineer", "company_name": f"Acme {external_id}",
        "remote_type": "remote", "country": "US",
        "description_text": "We build things. " * 40, "jd_completeness": "full",
    } | kwargs
    with session_scope(cfg.db_path) as session:
        job, _ = store.upsert_posting(session, JobPosting(**fields))
        session.flush()
        return job.id


def _write_rules(cfg) -> None:
    path = cfg.home / deterministic.FILTERS_FILENAME
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(RULES))


def _codes(cfg, job_id, rules=RULES) -> list[str]:
    with session_scope(cfg.db_path) as session:
        job = session.get(Job, job_id)
        return deterministic.evaluate(job, job.company, rules).codes


def test_stage_one_drops_a_remote_posting_restricted_elsewhere(cfg) -> None:
    job_id = _job(cfg, description_text="Must be based in the US. " + "Work. " * 80)
    assert "residency_required" in _codes(cfg, job_id)


def test_stage_one_keeps_a_remote_posting_that_says_nothing(cfg) -> None:
    assert _codes(cfg, _job(cfg)) == []


def test_stage_one_drops_an_onsite_job_elsewhere(cfg) -> None:
    job_id = _job(cfg, remote_type="onsite", country="DE", location_raw="Berlin, Germany")
    assert _codes(cfg, job_id) == ["location_mismatch"]


def test_nothing_picked_drops_nothing_on_location(cfg) -> None:
    job_id = _job(cfg, description_text="Must be based in the US. " + "Work. " * 80)
    assert _codes(cfg, job_id, {"profiles": {}, "global": {}}) == []


def test_the_gate_reading_is_stored_and_drops_the_job_at_once(cfg, tmp_path) -> None:
    _write_rules(cfg)
    job_id = _job(cfg)
    runner.run_deterministic(cfg)
    path = tmp_path / "v.json"
    path.write_text(json.dumps([{
        "job_id": job_id, "score": 0.9, "reasoning": "strong",
        loc.GATE_FIELD: ["United States"],
    }]))

    runner.ingest(cfg, path)

    with session_scope(cfg.db_path) as session:
        job = session.get(Job, job_id)
        assert job.residency_required == ["US"] and job.residency_checked_at is not None
        score = session.scalars(select(Score).where(Score.job_id == job_id)).one()
        assert score.deterministic_pass is False
        assert "residency_required" in score.deterministic_notes["codes"]


def test_a_gate_verdict_without_the_field_still_marks_the_job_read(cfg, tmp_path) -> None:
    _write_rules(cfg)
    job_id = _job(cfg)
    runner.run_deterministic(cfg)
    path = tmp_path / "v.json"
    path.write_text(json.dumps([{"job_id": job_id, "score": 0.9, "reasoning": "ok"}]))
    runner.ingest(cfg, path)
    with session_scope(cfg.db_path) as session:
        assert session.get(Job, job_id).residency_checked_at is not None


def test_a_high_scorer_read_before_this_existed_is_read_once_more(cfg, tmp_path) -> None:
    _write_rules(cfg)
    high, low = _job(cfg, "hi"), _job(cfg, "lo")
    runner.run_deterministic(cfg)
    with session_scope(cfg.db_path) as session:
        for job_id, value in ((high, 0.8), (low, 0.2)):
            session.scalars(select(Score).where(Score.job_id == job_id)).one().llm_score = value

    runner.emit(cfg, tmp_path / "b.json")

    payload = json.loads((tmp_path / "b.json").read_text())
    ids = [job["job_id"] for batch in payload["batches"] for job in batch["jobs"]]
    assert ids == [high]


def test_the_gate_prompt_asks_for_the_field_and_not_to_score_on_location(cfg) -> None:
    text = runner._prompt_text(cfg, RULES, "global_remote", "CANDIDATE")
    assert f'"{loc.GATE_FIELD}"' in text
    assert "never lower a score for where a job is" in text
    assert "sponsorship" not in text


def test_emit_hands_thin_jobs_to_the_fetcher_before_building_records(cfg, tmp_path) -> None:
    _write_rules(cfg)
    thin = _job(cfg, "thin", description_text="Short.", jd_completeness="snippet")
    _job(cfg, "full")
    runner.run_deterministic(cfg)
    seen: list[list[int]] = []

    def fetch(ids: list[int]) -> None:
        seen.append(ids)
        with session_scope(cfg.db_path) as session:
            session.get(Job, thin).description_text = "Fetched body. " * 60

    runner.emit(cfg, tmp_path / "b.json", fetch_missing=fetch)

    assert seen == [[thin]]
    payload = json.loads((tmp_path / "b.json").read_text())
    bodies = {job["job_id"]: job["description"] for b in payload["batches"] for job in b["jobs"]}
    assert bodies[thin].startswith("Fetched body.")


# --- fetching a posting's page -------------------------------------------------


@pytest.mark.parametrize(
    "url",
    ["file:///etc/passwd", "http://127.0.0.1/", "http://localhost:8765/api", "http://10.0.0.5/x",
     "http://169.254.169.254/latest/meta-data", "ftp://example.com/"],
)
def test_an_internal_or_odd_address_is_refused(url) -> None:
    with pytest.raises(jd_fetch.Unsafe):
        jd_fetch.check(url)


def _client(handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=False)


def test_a_page_fills_a_missing_description(cfg, monkeypatch) -> None:
    monkeypatch.setattr(jd_fetch, "check", lambda url: None)
    job_id = _job(cfg, source="personio", description_text=None, jd_completeness="none",
                  source_url="https://acme.jobs.personio.de/job/1")
    body = "<html><body><main><p>" + "Build APIs in Python. " * 40 + "</p></main></body></html>"

    filled = jd_fetch.fill(cfg, [job_id], client=_client(
        lambda request: httpx.Response(200, html=body)
    ))

    assert filled == 1
    with session_scope(cfg.db_path) as session:
        job = session.get(Job, job_id)
        assert job.jd_completeness == "full" and job.jd_source == "page"
        assert "Build APIs in Python." in job.description_text


def test_a_redirect_to_an_internal_address_is_not_followed(cfg, monkeypatch) -> None:
    real = jd_fetch.check
    monkeypatch.setattr(
        jd_fetch, "check", lambda url: None if "example" in url else real(url)
    )
    job_id = _job(cfg, source="personio", description_text=None, jd_completeness="none",
                  source_url="https://example.com/j")
    calls: list[str] = []

    def handler(request):
        calls.append(str(request.url))
        return httpx.Response(302, headers={"location": "http://127.0.0.1:8765/api/cv/profile"})

    assert jd_fetch.fill(cfg, [job_id], client=_client(handler)) == 0
    assert calls == ["https://example.com/j"]


def test_linkedin_pages_are_never_fetched_here(cfg) -> None:
    job_id = _job(cfg, source="linkedin", description_text=None, jd_completeness="none",
                  source_url="https://www.linkedin.com/jobs/view/1")

    def handler(request):
        raise AssertionError("fetched a LinkedIn page")

    assert jd_fetch.fill(cfg, [job_id], client=_client(handler)) == 0
