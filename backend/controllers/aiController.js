const { postToAiService } = require("../utils/aiClient");

const MIN_QUESTION_LENGTH = 3;
const MAX_QUESTION_LENGTH = 500;

// POST /api/ai/ask
const askTheLaw = async (req, res, next) => {
    try {
        const question = typeof req.body?.question === "string" ? req.body.question.trim() : "";
        if (question.length < MIN_QUESTION_LENGTH || question.length > MAX_QUESTION_LENGTH) {
            return res.status(400).json({
                message: `Question must be ${MIN_QUESTION_LENGTH} to ${MAX_QUESTION_LENGTH} characters long`
            });
        }

        // Pass on only what the page needs, not token counts or internal flags.
        const { answer, found, citations } = await postToAiService("/ask", { question });
        res.json({ answer, found, citations });
    } catch (error) {
        next(error);
    }
};

module.exports = { askTheLaw };
