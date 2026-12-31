const express = require("express");
const router = express.Router();
const { askTheLaw } = require("../controllers/aiController");
const { runClaimCheck, getClaimChecks, decideClaimCheck } = require("../controllers/claimCheckController");
const { protect } = require("../middleware/auth");
const { authorizeRoles } = require("../middleware/authorize");
const { createAskLimiter, createCheckLimiter } = require("../middleware/rateLimit");

const staffOnly = authorizeRoles("ADMIN", "OFFICER");

router.post("/ask", protect, authorizeRoles("ADMIN", "OFFICER", "VIEWER"), createAskLimiter(), askTheLaw);

// Claim Checker
router.post("/claims/:id/checks", protect, staffOnly, createCheckLimiter(), runClaimCheck);
router.get("/claims/:id/checks", protect, staffOnly, getClaimChecks);
router.patch("/claim-checks/:id", protect, staffOnly, decideClaimCheck);

module.exports = router;
