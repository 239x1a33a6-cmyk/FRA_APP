// Tests the /api/ai routes with a fake user lookup and a fake AI service.
const { test, before, after, beforeEach, mock } = require("node:test");
const assert = require("node:assert/strict");
const http = require("node:http");
const express = require("express");
const cookieParser = require("cookie-parser");
const jwt = require("jsonwebtoken");

const User = require("../models/User");
const errorHandler = require("../middleware/errorHandler");

process.env.JWT_SECRET = "test-secret";
process.env.AI_SERVICE_KEY = "test-service-key";

const users = {
    viewer: { _id: "viewer", role: "VIEWER", isActive: true, isApproved: true },
    officer: { _id: "officer", role: "OFFICER", isActive: true, isApproved: true },
    pending: { _id: "pending", role: "VIEWER", isActive: true, isApproved: false }
};

let aiServer, apiServer, apiUrl, aiRequests, aiReply;

const listen = (server) => new Promise((resolve) => {
    server.listen(0, "127.0.0.1", () => resolve(`http://127.0.0.1:${server.address().port}`));
});

const ask = (user, body = { question: "What is the quorum?" }) => fetch(`${apiUrl}/api/ai/ask`, {
    method: "POST",
    headers: {
        "Content-Type": "application/json",
        ...(user && { Authorization: `Bearer ${jwt.sign({ id: user }, process.env.JWT_SECRET)}` })
    },
    body: JSON.stringify(body)
});

before(async () => {
    mock.method(console, "error", () => {});
    mock.method(User, "findById", (id) => ({
        select: () => ({ populate: async () => users[id] || null })
    }));
    aiServer = http.createServer((req, res) => {
        aiRequests.push(req);
        if (aiReply.hang) return;
        res.writeHead(aiReply.status, { "Content-Type": "application/json" });
        res.end(JSON.stringify(aiReply.body));
    });
    process.env.AI_SERVICE_URL = await listen(aiServer);
});

beforeEach(async () => {
    aiRequests = [];
    aiReply = {
        status: 200,
        body: { answer: "One-half.", found: true, citations: [{ page: 22 }], input_tokens: 9 }
    };
    // A new app for every test, so rate limit counts start at zero.
    apiServer?.close();
    delete require.cache[require.resolve("../routes/aiRoutes")];
    const app = express();
    app.use(express.json(), cookieParser());
    app.use("/api/ai", require("../routes/aiRoutes"));
    app.use(errorHandler);
    apiServer = http.createServer(app);
    apiUrl = await listen(apiServer);
});

after(() => {
    for (const server of [apiServer, aiServer]) {
        server.closeAllConnections();
        server.close();
    }
});

test("a logged-in viewer gets an answer, without internal fields", async () => {
    const response = await ask("viewer");
    assert.equal(response.status, 200);
    assert.deepEqual(await response.json(), {
        answer: "One-half.", found: true, citations: [{ page: 22 }]
    });
    assert.equal(aiRequests[0].headers["x-service-key"], "test-service-key");
});

test("users without a valid, approved login never reach the AI service", async () => {
    assert.equal((await ask(null)).status, 401);
    assert.equal((await ask("unknown")).status, 401);
    assert.equal((await ask("pending")).status, 403);
    assert.equal(aiRequests.length, 0);
});

test("bad questions are rejected before the AI service is called", async () => {
    for (const question of [undefined, "", "  a  ", "x".repeat(501), { $ne: null }]) {
        assert.equal((await ask("viewer", { question })).status, 400);
    }
    assert.equal(aiRequests.length, 0);
});

test("viewers are limited to 10 questions, and other users are not affected", async () => {
    for (let i = 0; i < 10; i++) assert.equal((await ask("viewer")).status, 200);
    const blocked = await ask("viewer");
    assert.equal(blocked.status, 429);
    assert.match((await blocked.json()).message, /Too many AI requests/);
    assert.equal((await ask("officer")).status, 200);
});

test("AI service errors become a clean 503 without details", async () => {
    aiReply = { status: 500, body: { detail: "secret stack trace" } };
    const response = await ask("viewer");
    assert.equal(response.status, 503);
    assert.doesNotMatch(await response.text(), /secret/);
});

test("a used-up AI limit is explained to the user", async () => {
    aiReply = { status: 429, body: {} };
    const response = await ask("viewer");
    assert.equal(response.status, 429);
    assert.match((await response.json()).message, /free AI limit/);
});

test("a slow AI service gives a 504", async () => {
    aiReply = { hang: true };
    process.env.AI_SERVICE_TIMEOUT_MS = "100";
    assert.equal((await ask("viewer")).status, 504);
    delete process.env.AI_SERVICE_TIMEOUT_MS;
});
