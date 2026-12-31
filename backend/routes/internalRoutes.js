const express = require("express");
const router = express.Router();
const { getClaimForAi, saveDraft } = require("../controllers/internalController");
const { requireServiceKey } = require("../middleware/internalAuth");

router.use(requireServiceKey);
router.get("/claims/:id", getClaimForAi);
router.post("/claim-checks/:id/draft", saveDraft);

module.exports = router;
