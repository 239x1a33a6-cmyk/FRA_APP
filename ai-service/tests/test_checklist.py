from app.checklist import run_checks


def claim(**changes):
    base = {
        "claim_type": "IFR", "stage": "GRAM_SABHA", "claimant_category": "ST",
        "land_area_acres": 3, "decisions": [], "verifications": [],
        "documents": documents("GOVERNMENT_ID", "ELDER_STATEMENT") + documents("ST_CERTIFICATE", evidence=False),
    }
    return base | changes


def documents(*kinds, evidence=True):
    return [{"type": kind, "is_evidence": evidence} for kind in kinds]


def missing(value):
    return [result.check.key for result in run_checks(value) if result.status == "missing"]


def decision(level, choice, number=True, reasons=True):
    return {"level": level, "decision": choice, "has_resolution_number": number, "has_written_reasons": reasons}


def test_complete_claim_has_nothing_missing():
    assert missing(claim()) == []


def test_two_documents_of_one_kind_count_once():
    certificate = documents("ST_CERTIFICATE", evidence=False)
    assert missing(claim(documents=documents("GOVERNMENT_ID", "GOVERNMENT_ID") + certificate)) == ["evidence"]


def test_st_certificate_is_only_for_st_claimants():
    evidence = documents("GOVERNMENT_ID", "ELDER_STATEMENT")
    assert missing(claim(documents=evidence)) == ["st_certificate"]
    assert missing(claim(documents=evidence, claimant_category="OBC")) == []


def test_community_forest_claim_needs_map_and_member_list():
    evidence = documents("COMMUNITY_USE_RECORD", "COMMUNITY_STRUCTURE")
    assert missing(claim(claim_type="CFR", documents=evidence)) == ["forest_map", "member_list"]


def test_land_limit_is_four_hectares_in_acres():
    assert missing(claim(land_area_acres=9.88)) == []
    assert missing(claim(land_area_acres=9.89)) == ["land_area"]
    assert missing(claim(land_area_acres=None)) == ["land_area"]


def test_later_stages_need_site_visit_and_resolution():
    assert missing(claim(stage="GRAM_SABHA_DECISION")) == ["site_visit"]
    visited = [{"site_visited": True}]
    no_number = [decision("GRAM_SABHA", "RECOMMENDED", number=False)]
    assert missing(claim(stage="SDLC_REVIEW", verifications=visited, decisions=no_number)) == ["resolution"]


def test_rejection_needs_written_reasons():
    done = {"stage": "COMPLETED", "verifications": [{"site_visited": True}]}
    resolution = decision("GRAM_SABHA", "RECOMMENDED")
    assert missing(claim(**done, decisions=[decision("DLC", "REJECTED", reasons=False), resolution])) == [
        "rejection_reasons"
    ]
    assert missing(claim(**done, decisions=[decision("DLC", "REJECTED"), resolution])) == []
