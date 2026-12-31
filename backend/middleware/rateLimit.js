const { rateLimit } = require("express-rate-limit");

const WINDOW_MINUTES = 10;

// Limits each logged-in user, so it must run after "protect".
// Counts are kept in memory: they reset on restart and are not shared between servers.
const createUserLimiter = ({ viewerLimit = 0, staffLimit }) => rateLimit({
    windowMs: WINDOW_MINUTES * 60 * 1000,
    limit: (req) => (req.user.role === "VIEWER" ? viewerLimit : staffLimit),
    keyGenerator: (req) => req.user._id.toString(),
    standardHeaders: "draft-8",
    legacyHeaders: false,
    message: { message: `Too many AI requests. Please wait up to ${WINDOW_MINUTES} minutes and try again.` }
});

const createAskLimiter = () => createUserLimiter({ viewerLimit: 10, staffLimit: 20 });
const createCheckLimiter = () => createUserLimiter({ staffLimit: 5 }); // each check makes several LLM calls

module.exports = { createAskLimiter, createCheckLimiter };
