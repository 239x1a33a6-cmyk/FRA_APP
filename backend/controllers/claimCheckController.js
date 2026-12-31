const Claim = require("../models/Claim");
const ClaimCheck = require("../models/ClaimCheck");
const { postToAiService } = require("../utils/aiClient");
const { createAuditLog } = require("../utils/auditLogger");

const HISTORY_LIMIT = 10;
const RUN_TIME_LIMIT_MS = 2 * 60 * 1000;

const audit = (req, check, action, description) => createAuditLog({
    userId: req.user._id, action, entityType: "ClaimCheck", entityId: check._id, description
});

// A restart can leave a check RUNNING forever, which would block new ones.
const closeStaleChecks = (claimId) => ClaimCheck.updateMany(
    { claimId, status: "RUNNING", createdAt: { $lt: new Date(Date.now() - RUN_TIME_LIMIT_MS) } },
    { status: "FAILED", error: "This check was interrupted" }
);

// Returns null if another check of this claim is running. The unique index decides,
// because looking first and creating second would leave a gap between the two steps.
const startCheck = async (claimId, requestedBy) => {
    try {
        return await ClaimCheck.create({ claimId, requestedBy });
    } catch (error) {
        if (error.code === 11000) return null;
        throw error;
    }
};

// POST /api/ai/claims/:id/checks
const runClaimCheck = async (req, res, next) => {
    let check;
    try {
        const claim = await Claim.findById(req.params.id);
        if (!claim) return res.status(404).json({ message: "Claim not found" });

        await closeStaleChecks(claim._id);
        check = await startCheck(claim._id, req.user._id);
        if (!check) return res.status(409).json({ message: "This claim is already being checked" });

        const result = await postToAiService("/check-claim", {
            claim_id: claim._id.toString(), check_id: check._id.toString()
        });

        // The draft itself was already saved by the agent. Add the steps, and mark failures.
        const update = { steps: result.steps, error: result.error };
        if (!result.draft_saved) update.status = "FAILED";
        check = await ClaimCheck.findByIdAndUpdate(check._id, update, { returnDocument: "after" });

        await audit(req, check, "AI_CLAIM_CHECK", `AI check of claim ${claim.claimNumber}: ${check.status}`);
        res.status(201).json(check);
    } catch (error) {
        if (check) {
            await ClaimCheck.updateOne(
                { _id: check._id, status: "RUNNING" },
                { status: "FAILED", error: "The AI assistant was unavailable" }
            ).catch(() => {});
        }
        next(error);
    }
};

// GET /api/ai/claims/:id/checks
const getClaimChecks = async (req, res, next) => {
    try {
        const checks = await ClaimCheck.find({ claimId: req.params.id })
            .populate("requestedBy decidedBy", "name")
            .sort({ createdAt: -1 })
            .limit(HISTORY_LIMIT);
        res.json(checks);
    } catch (error) {
        next(error);
    }
};

// PATCH /api/ai/claim-checks/:id
const decideClaimCheck = async (req, res, next) => {
    try {
        const { decision } = req.body;
        if (!["ACCEPTED", "DISMISSED"].includes(decision)) {
            return res.status(400).json({ message: "decision must be ACCEPTED or DISMISSED" });
        }
        // Matching on DRAFT means a draft can be decided only once.
        const check = await ClaimCheck.findOneAndUpdate(
            { _id: req.params.id, status: "DRAFT" },
            { status: decision, decidedBy: req.user._id, decidedAt: new Date() },
            { returnDocument: "after" }
        ).populate("requestedBy decidedBy", "name");
        if (!check) return res.status(409).json({ message: "This draft was already decided or does not exist" });

        await audit(req, check, `AI_DRAFT_${decision}`, `Officer ${decision.toLowerCase()} an AI draft`);
        res.json(check);
    } catch (error) {
        next(error);
    }
};

module.exports = { runClaimCheck, getClaimChecks, decideClaimCheck };
