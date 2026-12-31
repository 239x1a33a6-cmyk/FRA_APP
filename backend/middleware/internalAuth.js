const crypto = require("crypto");

const hash = (text) => crypto.createHash("sha256").update(text).digest();

// Only our AI service may call the internal routes. They have no user login.
const requireServiceKey = (req, res, next) => {
    const expected = process.env.AI_SERVICE_KEY;
    const received = req.get("X-Service-Key") || "";
    // Hashing makes both values the same length, which timingSafeEqual needs.
    if (!expected || !crypto.timingSafeEqual(hash(received), hash(expected))) {
        return res.status(401).json({ message: "Invalid service key" });
    }
    next();
};

module.exports = { requireServiceKey };
