const express = require('express');
const path = require('path');
const bodyParser = require('body-parser');
const cookieSession = require('cookie-session');
const base64url = require('base64url');
const { v4: uuidv4 } = require('uuid');

const {
    generateRegistrationOptions,
    verifyRegistrationResponse,
    generateAuthenticationOptions,
    verifyAuthenticationResponse,
    } = require('@simplewebauthn/server');
const app = express();
app.use(bodyParser.json());
app.use(cookieSession({ name: 'session', keys: ['dev-secret-1'], maxAge: 24 * 60 * 60 * 1000 }));
app.use(express.static(path.join(__dirname, 'public')));
app.use('/vendor/simplewebauthn', express.static(
    path.join(__dirname, 'node_modules/@simplewebauthn/browser/dist/bundle')
  ));
// Simple in-memory user store (development only)
const USERS = {}; // username -> { id, username, credentials: [], currentChallenge }


const rpName = 'Locker App';
const rpID = 'localhost';
const origin = 'http://localhost:3000'; // make sure to visit this exact origin in your browser


function getUser(username) {
if (!USERS[username]) {
USERS[username] = { id: uuidv4(), username, credentials: [], currentChallenge: undefined };
}
return USERS[username];
}
app.post('/register/options', (req, res) => {
    const { username } = req.body;
    if (!username) return res.status(400).json({ error: 'Missing username' });
  
    const user = getUser(username);
  
    const options = generateRegistrationOptions({
      rpName,
      rpID,
      userID: Buffer.from(user.id), // ✅ fixed binary ID
      userName: user.username,
      timeout: 60000,
      attestationType: 'none',
      authenticatorSelection: {
        userVerification: 'preferred',
      },
      excludeCredentials: user.credentials.map((cred) => ({
        id: base64url.toBuffer(cred.credentialID),
        type: 'public-key',
      })),
    });
  
    console.log('✅ Generated registration options for', username);
    console.log(options);
  
    user.currentChallenge = options.challenge;
  
    return res.json(options);
  });
  
app.post('/register/verify', async (req, res) => {
    const { username, attestation } = req.body;
    if (!username || !attestation) return res.status(400).json({ error: 'Missing fields' });
    
    
    const user = getUser(username);
    try {
    const expectedChallenge = user.currentChallenge;
    const verification = await verifyRegistrationResponse({
    response: attestation,
    expectedChallenge,
    expectedOrigin: origin,
    expectedRPID: rpID,
    });
    
    
    const { verified, registrationInfo } = verification;
    if (verified && registrationInfo) {
    const { credentialPublicKey, credentialID, counter } = registrationInfo;
    
    
    // store credential (we store credentialID and public key as base64url for simplicity)
    user.credentials.push({
    credentialID: base64url.encode(credentialID),
    credentialPublicKey: base64url.encode(credentialPublicKey),
    counter,
    });
    
    
    return res.json({ ok: true });
    }
    
    
    return res.status(400).json({ ok: false, error: 'Registration not verified' });
    } catch (err) {
    console.error(err);
    return res.status(500).json({ error: err.message || String(err) });
    }
});
app.post('/login/options', (req, res) => {
    const { username } = req.body;
    if (!username) return res.status(400).json({ error: 'Missing username' });
  
    const user = USERS[username];
    if (!user) {
      return res.status(404).json({ error: 'User not found. Please register first.' });
    }
  
    if (!user.credentials || user.credentials.length === 0) {
      return res.status(400).json({ error: 'No credentials registered for this user.' });
    }
  
    const options = generateAuthenticationOptions({
      allowCredentials: user.credentials.map((cred) => ({
        id: base64url.toBuffer(cred.credentialID),
        type: 'public-key',
      })),
      userVerification: 'preferred',
      timeout: 60000,
      rpID,
    });
  
    user.currentChallenge = options.challenge;
    return res.json(options);
  });
  
app.post('/login/verify', async (req, res) => {
    const { username, assertion } = req.body;
    if (!username || !assertion) return res.status(400).json({ error: 'Missing fields' });
    
    
    const user = getUser(username);
    try {
    const expectedChallenge = user.currentChallenge;
    
    
    // find matching credential record
    const cred = user.credentials.find((c) => c.credentialID === assertion.id || c.credentialID === (assertion.rawId || ''));
    
    
    const dbAuthenticator = cred
    ? {
    credentialID: base64url.toBuffer(cred.credentialID),
    credentialPublicKey: base64url.toBuffer(cred.credentialPublicKey),
    counter: cred.counter || 0,
    }
    : undefined;
    
    
    const verification = await verifyAuthenticationResponse({
    response: assertion,
    expectedChallenge,
    expectedOrigin: origin,
    expectedRPID: rpID,
    authenticator: dbAuthenticator,
    });
    
    
    const { verified, authenticationInfo } = verification;
    if (verified && authenticationInfo) {
    // update counter
    if (cred) cred.counter = authenticationInfo.newCounter;
    return res.json({ ok: true });
    }
    
    
    return res.status(400).json({ ok: false, error: 'Authentication not verified' });
    } catch (err) {
    console.error(err);
    return res.status(500).json({ error: err.message || String(err) });
    }
});
app.get('/users', (req, res) => {
    // debug helper to inspect in-memory users while developing
    res.json(USERS);
    });
    
    
const PORT = 3000;
app.listen(PORT, () => console.log(`Server running on http://localhost:${PORT}`));