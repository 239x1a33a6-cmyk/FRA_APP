const Claim = require("../models/Claim");
const ClaimCheck = require("../models/ClaimCheck");
const ClaimDecision = require("../models/ClaimDecision");
const ClaimDocument = require("../models/ClaimDocument");
const ClaimVerification = require("../models/ClaimVerification");
const { buildClaimForAi } = require("../utils/claimForAi");

// GET /api/internal/claims/:id
const getClaimForAi = async (req, res, next) => {
    try {
        const claimId = req.params.id;
        const [claim, documents, verifications, decisions] = await Promise.all([
            Claim.findById(claimId).populate("beneficiaryId").populate("submittedBy", "name"),
            ClaimDocument.find({ claimId }),
            ClaimVerification.find({ claimId }).populate("verifiedBy", "name").sort({ createdAt: -1 }),
            ClaimDecision.find({ claimId }).populate("decidedBy", "name").sort({ createdAt: -1 })
        ]);
        if (!claim) return res.status(404).json({ message: "Claim not found" });
        res.json(buildClaimForAi({ claim, documents, verifications, decisions }));
    } catch (error) {
        next(error);
    }
};

// POST /api/internal/claim-checks/:id/draft
// The only thing the AI service can write. It cannot touch the claim.
const saveDraft = async (req, res, next) => {
    try {
        const { claimId, summary, missingItems, nextStep, citations } = req.body;
        const check = await ClaimCheck.findOneAndUpdate(
            { _id: req.params.id, claimId, status: "RUNNING" },
            { status: "DRAFT", summary, missingItems, nextStep, citations },
            { returnDocument: "after", runValidators: true }
        );
        if (!check) return res.status(409).json({ message: "This check is not waiting for a draft" });
        res.status(201).json({ id: check._id });
    } catch (error) {
        next(error);
    }
};

module.exports = { getClaimForAi, saveDraft };
