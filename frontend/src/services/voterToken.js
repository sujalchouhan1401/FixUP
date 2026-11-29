/**
 * Voter token utility for anonymous browser identification.
 * Generates and stores a unique UUID in localStorage to prevent
 * accidental duplicate voting while preserving 100% login-free access.
 */

const STORAGE_KEY = 'fixup_voter_token';

export function getVoterToken() {
  let token = localStorage.getItem(STORAGE_KEY);
  if (!token) {
    // Generate standard UUIDv4 or fallback
    if (typeof crypto !== 'undefined' && crypto.randomUUID) {
      token = crypto.randomUUID();
    } else {
      token = 'token-' + Math.random().toString(36).substring(2, 15) + '-' + Date.now();
    }
    localStorage.setItem(STORAGE_KEY, token);
  }
  return token;
}

export default getVoterToken;
