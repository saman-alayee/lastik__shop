import type { NextFunction, Request, Response } from 'express';
import { importSPKI, jwtVerify, type KeyLike } from 'jose';
import { AppError } from '../utils/errors';

/** Official Torob public key (Ed25519) — https://github.com/torob/Torob-Sync */
const TOROB_PUBLIC_KEY_PEM = `-----BEGIN PUBLIC KEY-----
MCowBQYDK2VwAyEAt6Mu4T0pBORY11W+QeM35UsmLO3vsf+6yKpFDEImFk0=
-----END PUBLIC KEY-----`;

let verifierKeyPromise: Promise<KeyLike> | null = null;

async function getTorobPublicKey() {
  if (!verifierKeyPromise) {
    verifierKeyPromise = importSPKI(TOROB_PUBLIC_KEY_PEM, 'EdDSA');
  }
  return verifierKeyPromise;
}

function expectedAudience(req: Request): string {
  const host = String(req.headers['x-forwarded-host'] || req.headers.host || '')
    .split(',')[0]
    .trim()
    .toLowerCase();
  if (!host) return 'rubberbazar.com';
  return host;
}

/**
 * Validates Torob JWT (X-Torob-Token) with EdDSA.
 * Set TOROB_SKIP_AUTH=true only for local smoke tests (never in production).
 */
export async function requireTorobAuth(req: Request, res: Response, next: NextFunction) {
  try {
    if (process.env.TOROB_SKIP_AUTH === 'true' && process.env.NODE_ENV !== 'production') {
      return next();
    }

    const token = String(req.header('X-Torob-Token') || '').trim();
    const version = String(req.header('X-Torob-Token-Version') || '').trim();
    if (!token) {
      return res.status(401).json({ error: 'X-Torob-Token is required' });
    }
    if (version && version !== '1') {
      return res.status(401).json({ error: 'Unsupported X-Torob-Token-Version' });
    }

    const key = await getTorobPublicKey();
    const audience = expectedAudience(req);
    await jwtVerify(token, key, {
      algorithms: ['EdDSA'],
      audience,
      clockTolerance: 30,
    });
    return next();
  } catch (error) {
    if (error instanceof AppError) {
      return res.status(error.statusCode).json({ error: error.message });
    }
    return res.status(401).json({ error: 'Invalid Torob token' });
  }
}
