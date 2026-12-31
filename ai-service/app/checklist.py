"""The approved document checklist. Plain Python: no LLM decides what is missing."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

RULES = "Forest Rights Rules, 2007 (amended 2012)"
ACT = "Forest Rights Act, 2006"

ACRES_PER_HECTARE = 2.47105
MAX_HECTARES = 4
MIN_EVIDENCE_KINDS = 2

STAGES = [
    "GRAM_SABHA", "FRC_VERIFICATION", "GRAM_SABHA_DECISION", "SDLC_REVIEW", "DLC_REVIEW", "COMPLETED",
]

Status = Literal["ok", "missing", "not_applicable"]
Outcome = tuple[Status, str]


@dataclass(frozen=True)
class RuleSource:
    """Where the rule is written. The phrase finds the exact chunk."""

    document: str
    section: str
    page: int
    phrase: str


@dataclass(frozen=True)
class Check:
    key: str
    label: str
    rule: str
    source: RuleSource
    run: Callable[[dict], Outcome]


@dataclass(frozen=True)
class CheckResult:
    check: Check
    status: Status
    detail: str


def _reached(claim: dict, stage: str) -> bool:
    return STAGES.index(claim["stage"]) >= STAGES.index(stage)


def _has_document(claim: dict, kind: str) -> bool:
    return any(document["type"] == kind for document in claim["documents"])


def check_evidence(claim: dict) -> Outcome:
    kinds = {document["type"] for document in claim["documents"] if document["is_evidence"]}
    detail = f"{len(kinds)} of at least {MIN_EVIDENCE_KINDS} kinds of evidence listed"
    return ("ok" if len(kinds) >= MIN_EVIDENCE_KINDS else "missing"), detail


def check_st_certificate(claim: dict) -> Outcome:
    if claim["claim_type"] != "IFR" or claim["claimant_category"] != "ST":
        return "not_applicable", "Only for individual claims by Scheduled Tribe claimants"
    if _has_document(claim, "ST_CERTIFICATE"):
        return "ok", "Certificate listed"
    return "missing", "No Scheduled Tribe certificate is listed"


def check_forest_map(claim: dict) -> Outcome:
    if claim["claim_type"] != "CFR":
        return "not_applicable", "Only for community forest resource claims"
    if _has_document(claim, "COMMUNITY_FOREST_MAP"):
        return "ok", "Map listed"
    return "missing", "No map of the community forest resource is listed"


def check_member_list(claim: dict) -> Outcome:
    if claim["claim_type"] != "CFR":
        return "not_applicable", "Only for community forest resource claims"
    if _has_document(claim, "GRAM_SABHA_MEMBER_LIST"):
        return "ok", "Member list listed"
    return "missing", "No list of Gram Sabha members is listed"


def check_land_area(claim: dict) -> Outcome:
    if claim["claim_type"] != "IFR":
        return "not_applicable", "The four hectare limit is for individual land claims"
    acres = claim["land_area_acres"]
    if not acres:
        return "missing", "The land area is not recorded"
    hectares = acres / ACRES_PER_HECTARE
    detail = f"{acres:g} acres is {hectares:.2f} hectares; the limit is {MAX_HECTARES} hectares"
    return ("ok" if hectares <= MAX_HECTARES else "missing"), detail


def check_site_visit(claim: dict) -> Outcome:
    if not _reached(claim, "GRAM_SABHA_DECISION"):
        return "not_applicable", "The claim has not passed verification yet"
    if claim["verifications"] and claim["verifications"][0]["site_visited"]:  # newest first
        return "ok", "Site visit recorded"
    return "missing", "The latest verification does not record a site visit"


def check_resolution(claim: dict) -> Outcome:
    if not _reached(claim, "SDLC_REVIEW"):
        return "not_applicable", "The Gram Sabha has not decided yet"
    decisions = [item for item in claim["decisions"] if item["level"] == "GRAM_SABHA"]
    if decisions and decisions[0]["has_resolution_number"]:  # newest first
        return "ok", "Gram Sabha resolution number recorded"
    return "missing", "No Gram Sabha resolution number is recorded"


def check_rejection_reasons(claim: dict) -> Outcome:
    rejections = [
        item for item in claim["decisions"]
        if item["level"] in ("SDLC", "DLC") and item["decision"] in ("NOT_RECOMMENDED", "REJECTED")
    ]
    if not rejections:
        return "not_applicable", "No committee has rejected this claim"
    if all(item["has_written_reasons"] for item in rejections):
        return "ok", "Written reasons recorded"
    return "missing", "A committee rejected the claim without recording reasons"


# Approved checklist. Pages are PDF page numbers.
CHECKS = [
    Check("evidence", "At least two kinds of evidence", "Rule 11(1)(a)",
          RuleSource(RULES, "Rule 11", 26, "at least two of the evidences"), check_evidence),
    Check("st_certificate", "Scheduled Tribe certificate", "Form A, item 9(a)",
          RuleSource(RULES, "Annexure I, Form A", 33, "Attach authenticated copy of Certificate"),
          check_st_certificate),
    Check("forest_map", "Map of the community forest resource", "Form C",
          RuleSource(RULES, "Annexure I, Form C", 36, "Attach a map of the community forest resource"),
          check_forest_map),
    Check("member_list", "List of Gram Sabha members", "Form C, item 5",
          RuleSource(RULES, "Annexure I, Form C", 36, "Attach as separate sheet"), check_member_list),
    Check("land_area", "Land area within four hectares", "Section 4(6)",
          RuleSource(ACT, "Section 4", 8, "exceed an area of four hectares"), check_land_area),
    Check("site_visit", "Site visit by the Forest Rights Committee", "Rule 12(1)(a)",
          RuleSource(RULES, "Rule 12", 27, "visit the site and physically verify"), check_site_visit),
    Check("resolution", "Gram Sabha resolution", "Rule 11(5)",
          RuleSource(RULES, "Rule 11", 26, "pass appropriate resolutions"), check_resolution),
    Check("rejection_reasons", "Written reasons for rejection", "Rule 12A(10)",
          RuleSource(RULES, "Rule 12A", 29, "shall give detailed reasons"), check_rejection_reasons),
]


def run_checks(claim: dict) -> list[CheckResult]:
    return [CheckResult(check, *check.run(claim)) for check in CHECKS]
