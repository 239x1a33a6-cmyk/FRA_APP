// Tests who may use the Claim Checker routes, with fake database calls.
const { test, before, after, mock } = require("node:test");
const assert = require("node:assert/strict");
const express = require("express");
const cookieParser = require("cookie-parser");
const jwt = require("jsonwebtoken");

const AuditLog = require("../models/AuditLog");
const Claim = require("../models/Claim");
const ClaimCheck = require("../models/ClaimCheck");
const User = require("../models/User");
const errorHandler = require("../middleware/errorHandler");

process.env.JWT_SECRET = "test-secret";
process.env.AI_SERVICE_KEY = "test-service-key";

const ID = "a".repeat(24);
let server, url, claimLookup, checkUpdate;

const send = (method, path, { role, key, body } = {}) => fetch(`${url}${path}`, {
    method,
    headers: {
        "Content-Type": "application/json",
        ...(role && { Authorization: `Bearer ${jwt.sign({ id: role }, process.env.JWT_SECRET)}` }),
        ...(key && { "X-Service-Key": key })
    },
    body: body && JSON.stringify(body)
});

before(async () => {
    mock.method(User, "findById", (role) => ({
        select: () => ({ populate: async () => ({ _id: role, role, isActive: true, isApproved: true }) })
    }));
    mock.method(AuditLog, "create", async () => {});
    claimLookup = mock.method(Claim, "findById", async () => null);
    checkUpdate = mock.method(ClaimCheck, "findOneAndUpdate", () => ({ populate: async () => null }));

    const app = express();
    app.use(express.json(), cookieParser());
    app.use("/api/ai", require("../routes/aiRoutes"));
    app.use("/api/internal", require("../routes/internalRoutes"));
    app.use(errorHandler);
    await new Promise((resolve) => { server = app.listen(0, "127.0.0.1", resolve); });
    url = `http://127.0.0.1:${server.address().port}`;
});

after(() => { server.closeAllConnections(); server.close(); });

test("viewers and visitors cannot use the Claim Checker", async () => {
    const calls = [["POST", `/api/ai/claims/${ID}/checks`], ["GET", `/api/ai/claims/${ID}/checks`],
        ["PATCH", `/api/ai/claim-checks/${ID}`]];
    for (const [method, path] of calls) {
        assert.equal((await send(method, path, { role: "VIEWER" })).status, 403);
        assert.equal((await send(method, path)).status, 401);
    }
    assert.equal(claimLookup.mock.callCount(), 0);
});

test("officers get past the role check", async () => {
    assert.equal((await send("POST", `/api/ai/claims/${ID}/checks`, { role: "OFFICER" })).status, 404);
});

test("a claim that is being checked cannot be checked twice at once", async () => {
    claimLookup.mock.mockImplementationOnce(async () => ({ _id: ID, claimNumber: "FRA-1" }));
    mock.method(ClaimCheck, "updateMany", async () => {});
    // What MongoDB answers when the "one_running_check" index refuses a second one
    mock.method(ClaimCheck, "create", async () => { throw Object.assign(new Error("duplicate"), { code: 11000 }); });
    assert.equal((await send("POST", `/api/ai/claims/${ID}/checks`, { role: "OFFICER" })).status, 409);
});

test("only ACCEPTED or DISMISSED can be saved", async () => {
    const response = await send("PATCH", `/api/ai/claim-checks/${ID}`, { role: "OFFICER", body: { decision: "APPROVED" } });
    assert.equal(response.status, 400);
    assert.equal(checkUpdate.mock.callCount(), 0);
});

test("a draft can be decided only once", async () => {
    const response = await send("PATCH", `/api/ai/claim-checks/${ID}`, { role: "OFFICER", body: { decision: "ACCEPTED" } });
    assert.equal(response.status, 409);
    assert.deepEqual(checkUpdate.mock.calls.at(-1).arguments[0], { _id: ID, status: "DRAFT" });
});

test("internal routes need the service key, and a user login is not enough", async () => {
    for (const options of [{}, { key: "wrong" }, { role: "ADMIN" }]) {
        assert.equal((await send("GET", `/api/internal/claims/${ID}`, options)).status, 401);
        assert.equal((await send("POST", `/api/internal/claim-checks/${ID}/draft`, options)).status, 401);
    }
});
