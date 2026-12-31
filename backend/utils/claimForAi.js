// Builds the only version of a claim that may leave our server for the AI.
const documentTypes = require("../config/documentTypes.json");

const evidenceKeys = new Set(documentTypes.filter((type) => type.isEvidence).map((type) => type.key));
const knownKeys = new Set(documentTypes.map((type) => type.key));

const escapeRegExp = (text) => text.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

// Free text can contain personal data. Remove names we know, emails and long numbers.
// This lowers the risk but cannot catch a name that is not in our records.
const redact = (text, names = []) => {
    if (!text) return "";
    let result = text
        .replace(/\S+@\S+\.\S+/g, "[removed]")
        .replace(/\+?\d(?:[\s-]?\d){5,}/g, "[removed]");
    const words = names.filter(Boolean).flatMap((name) => name.split(/\s+/))
        .map((word) => word.replace(/[^\p{L}\p{M}]/gu, ""))
        .filter((word) => word.length >= 3);
    for (const word of new Set(words)) {
        result = result.replace(new RegExp(`(?<!\\p{L})${escapeRegExp(word)}(?!\\p{L})`, "giu"), "[removed]");
    }
    return result;
};

// An allow list: a field added to the models later stays private until it is added here.
const buildClaimForAi = ({ claim, documents, verifications, decisions }) => {
    const beneficiary = claim.beneficiaryId || {};
    const names = [
        beneficiary.name, beneficiary.fatherOrMotherName, claim.submittedBy?.name,
        ...verifications.map((item) => item.verifiedBy?.name),
        ...decisions.map((item) => item.decidedBy?.name)
    ];
    const details = claim.claimDetails || {};

    return {
        claim_type: claim.claimType,
        stage: claim.currentStage,
        status: claim.overallStatus,
        claimant_category: beneficiary.category || "",
        land_area_acres: details.landArea ?? null,
        community_forest_area_acres: details.communityForestArea ?? null,
        disputed_land: Boolean(details.disputedLand),
        land_purpose: redact(details.landPurpose, names),
        evidence_summary: redact(claim.evidenceSummary, names),
        documents: documents.map(({ documentType }) => ({
            type: knownKeys.has(documentType) ? documentType : "OTHER",
            is_evidence: evidenceKeys.has(documentType)
        })),
        verifications: verifications.map((item) => ({
            site_visited: item.siteVisited,
            land_verified: item.landVerified,
            claimed_area_acres: item.claimedArea ?? null,
            verified_area_acres: item.verifiedArea ?? null,
            findings: redact(item.findings, names)
        })),
        decisions: decisions.map((item) => ({
            level: item.decisionLevel,
            decision: item.decision,
            has_resolution_number: Boolean(item.resolutionNumber),
            has_written_reasons: Boolean(item.remarks)
        }))
    };
};

module.exports = { buildClaimForAi, redact };
