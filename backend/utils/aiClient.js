// The only file that calls the Python AI service.

// Render's free plan can need about a minute to wake a sleeping service.
const DEFAULT_TIMEOUT_MS = 90 * 1000;

const createError = (statusCode, message) => Object.assign(new Error(message), { statusCode });

const postToAiService = async (path, body) => {
    // Read here, not at the top: server.js loads .env after its require() calls.
    const { AI_SERVICE_URL, AI_SERVICE_KEY, AI_SERVICE_TIMEOUT_MS } = process.env;
    if (!AI_SERVICE_URL || !AI_SERVICE_KEY) {
        throw createError(503, "The AI assistant is not set up on this server");
    }

    let response;
    try {
        response = await fetch(`${AI_SERVICE_URL}${path}`, {
            method: "POST",
            headers: { "Content-Type": "application/json", "X-Service-Key": AI_SERVICE_KEY },
            body: JSON.stringify(body),
            signal: AbortSignal.timeout(Number(AI_SERVICE_TIMEOUT_MS) || DEFAULT_TIMEOUT_MS)
        });
        if (response.ok) return await response.json();
    } catch (error) {
        if (error.name === "TimeoutError") {
            throw createError(504, "The AI assistant took too long. Please try again.");
        }
        console.error("AI service unreachable:", error.message);
        throw createError(503, "The AI assistant is unavailable. Please try again in a minute.");
    }

    if (response.status === 429) {
        throw createError(429, "The free AI limit has been reached. Please try again later.");
    }

    // Log the real status for us. The user gets a general message.
    console.error(`AI service returned ${response.status} for ${path}`);
    throw createError(503, "The AI assistant is unavailable. Please try again in a minute.");
};

module.exports = { postToAiService };
