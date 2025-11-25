const output = (s) => { document.getElementById('output').textContent = JSON.stringify(s, null, 2); };
const { startRegistration, startAuthentication } = SimpleWebAuthnBrowser;

document.getElementById('registerBtn').addEventListener('click', async () => {
    const username = document.getElementById('username').value.trim();
    if (!username) return alert('Enter a username first');
  
    // ✅ send POST with username
    const resp = await fetch('/register/options', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username }),
    });
  
    const options = await resp.json();
    console.log('Server registration options:', options);
  
    if (!options.challenge) {
      alert('Failed to get challenge from server.');
      return;
    }
  
    const attestation = await SimpleWebAuthnBrowser.startRegistration(options);
  
    const verifyResp = await fetch('/register/verify', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, attestation }),
    });
  
    const verificationJSON = await verifyResp.json();
    console.log('Verification response:', verificationJSON);
    alert('Registration done!');
  });
  