const { rateLimit } = require("express-rate-limit");

const WINDOW_MINUTES = 10;
const VIEWER_LIMIT = 10;
const STAFF_LIMIT = 20;

// Limits each logged-in user, so it must run after "protect".
// Counts are kept in memory: they reset on restart and are not shared between servers.
const createAiLimiter = () => rateLimit({
    windowMs: WINDOW_MINUTES * 60 * 1000,
    limit: (req) => (req.user.role === "VIEWER" ? VIEWER_LIMIT : STAFF_LIMIT),
    keyGenerator: (req) => req.user._id.toString(),
    standardHeaders: "draft-8",
    legacyHeaders: false,
    message: { message: `Too many questions. Please wait up to ${WINDOW_MINUTES} minutes and try again.` }
});

module.exports = { createAiLimiter };
