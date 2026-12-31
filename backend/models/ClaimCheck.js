const mongoose = require("mongoose");

// One run of the AI Claim Checker: its draft, its steps and the officer's decision.
// It never changes the claim itself.
const claimCheckSchema = new mongoose.Schema(
    {
        claimId: { type: mongoose.Schema.Types.ObjectId, ref: "Claim", required: true },
        requestedBy: { type: mongoose.Schema.Types.ObjectId, ref: "User", required: true },

        status: {
            type: String,
            enum: ["RUNNING", "DRAFT", "FAILED", "ACCEPTED", "DISMISSED"],
            default: "RUNNING"
        },

        // Written by the agent through the internal route
        summary: { type: String, trim: true, default: "" },
        nextStep: { type: String, trim: true, default: "" },
        missingItems: [{ _id: false, key: String, label: String, detail: String, rule: String }],
        citations: [{
            _id: false, chunk_id: Number, document: String, page: Number, page_end: Number,
            section: String, text: String, url: String, official_url: String
        }],

        // What the agent did, for the officer to see
        steps: [{
            _id: false, tool: String, input: String, result: String, ok: Boolean,
            milliseconds: Number, tokens: Number
        }],
        error: { type: String, default: "" },

        decidedBy: { type: mongoose.Schema.Types.ObjectId, ref: "User", default: null },
        decidedAt: { type: Date, default: null }
    },
    { timestamps: true }
);

claimCheckSchema.index({ claimId: 1, createdAt: -1 });

// MongoDB itself allows only one RUNNING check per claim, even for two clicks at the same moment.
claimCheckSchema.index(
    { claimId: 1 },
    { name: "one_running_check", unique: true, partialFilterExpression: { status: "RUNNING" } }
);

module.exports = mongoose.model("ClaimCheck", claimCheckSchema);
