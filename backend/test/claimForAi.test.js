const { test } = require("node:test");
const assert = require("node:assert/strict");
const { buildClaimForAi, redact } = require("../utils/claimForAi");

const claim = {
    claimType: "IFR", currentStage: "GRAM_SABHA", overallStatus: "SUBMITTED",
    claimNumber: "FRA-0001",
    beneficiaryId: {
        name: "Ravi Kumar", fatherOrMotherName: "Somaiah", contactNumber: "9876543210",
        address: "H.No 12, Kerameri", category: "ST"
    },
    submittedBy: { name: "Sita Devi (GS)" },
    claimDetails: { landArea: 3.2, landPurpose: "Farm of ravi" },
    evidenceSummary: "Ravi Kumar, son of Somaiah, call 98765 43210 or ravi@mail.com. Farmed since 1985.",
    remarks: "Private note"
};
const input = {
    claim,
    documents: [
        { documentType: "GOVERNMENT_ID", documentName: "Ravi voter card.pdf" },
        { documentType: "ration card of Ravi", documentName: "x" }
    ],
    verifications: [{ siteVisited: true, landVerified: true, findings: "Somaiah's old hut seen by Devi" }],
    decisions: []
};

test("no name, phone number, email, address or note reaches the AI", () => {
    const text = JSON.stringify(buildClaimForAi(input));
    for (const secret of ["Ravi", "ravi", "Kumar", "Somaiah", "Devi", "98765", "mail.com", "H.No", "Private"]) {
        assert.ok(!text.includes(secret), `found "${secret}"`);
    }
});

test("facts the checker needs are kept", () => {
    const result = buildClaimForAi(input);
    assert.equal(result.land_area_acres, 3.2);
    assert.equal(result.claimant_category, "ST");
    assert.match(result.evidence_summary, /Farmed since 1985/);
    assert.deepEqual(result.documents, [
        { type: "GOVERNMENT_ID", is_evidence: true },
        { type: "OTHER", is_evidence: false } // old free-text types are not passed on
    ]);
});

test("names are removed as whole words only", () => {
    assert.equal(redact("Ram lives near Ramgarh", ["Ram"]), "[removed] lives near Ramgarh");
});
