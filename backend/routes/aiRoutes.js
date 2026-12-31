const express = require("express");
const router = express.Router();
const { askTheLaw } = require("../controllers/aiController");
const { protect } = require("../middleware/auth");
const { authorizeRoles } = require("../middleware/authorize");
const { createAiLimiter } = require("../middleware/rateLimit");

router.post("/ask", protect, authorizeRoles("ADMIN", "OFFICER", "VIEWER"), createAiLimiter(), askTheLaw);

module.exports = router;
