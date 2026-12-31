// The decision must suit the committee's level. Before this check, a DLC
// "RECOMMENDED" was saved as REJECTED, and a Gram Sabha "REJECTED" moved the claim forward.
const { test, beforeEach, mock } = require("node:test");
const assert = require("node:assert/strict");

const AuditLog = require("../models/AuditLog");
const Claim = require("../models/Claim");
const ClaimDecision = require("../models/ClaimDecision");
const ClaimHistory = require("../models/ClaimHistory");
const { submitDecision } = require("../controllers/claimController");

const STAGES = { GRAM_SABHA: "GRAM_SABHA_DECISION", SDLC: "SDLC_REVIEW", DLC: "DLC_REVIEW" };
let claim;

beforeEach(() => {
    mock.restoreAll();
    for (const model of [AuditLog, ClaimDecision, ClaimHistory]) mock.method(model, "create", async (data) => data);
    mock.method(Claim, "findById", async () => claim);
});

const decide = async (decisionLevel, decision) => {
    claim = { _id: "claim", currentStage: STAGES[decisionLevel], overallStatus: "IN_PROCESS", save: async () => {} };
    const req = {
        params: { id: "claim" }, body: { decisionLevel, decision },
        user: { _id: "user", role: "OFFICER", authorityId: { _id: "authority", type: decisionLevel } }
    };
    const res = { status(code) { this.code = code; return this; }, json() {} };
    await submitDecision(req, res, (error) => { throw error; });
    return res.code;
};

test("decisions that do not suit the level are refused and change nothing", async () => {
    for (const [level, decision] of [["DLC", "RECOMMENDED"], ["GRAM_SABHA", "REJECTED"], ["SDLC", "APPROVED"]]) {
        assert.equal(await decide(level, decision), 400, `${level} ${decision}`);
        assert.equal(claim.currentStage, STAGES[level]);
        assert.equal(claim.overallStatus, "IN_PROCESS");
    }
    assert.equal(ClaimDecision.create.mock.callCount(), 0);
});

test("valid decisions still move the claim as before", async () => {
    const cases = [
        ["GRAM_SABHA", "RECOMMENDED", "SDLC_REVIEW", "IN_PROCESS"],
        ["SDLC", "RECOMMENDED", "DLC_REVIEW", "IN_PROCESS"],
        ["SDLC", "NOT_RECOMMENDED", "SDLC_REVIEW", "RETURNED"],
        ["DLC", "APPROVED", "COMPLETED", "APPROVED"],
        ["DLC", "REJECTED", "COMPLETED", "REJECTED"],
        ["DLC", "RETURNED", "GRAM_SABHA", "RETURNED"]
    ];
    for (const [level, decision, stage, status] of cases) {
        assert.equal(await decide(level, decision), 201);
        assert.deepEqual([claim.currentStage, claim.overallStatus], [stage, status], `${level} ${decision}`);
    }
});
