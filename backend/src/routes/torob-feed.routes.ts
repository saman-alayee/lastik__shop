import { Router } from 'express';
import { asyncHandler } from '../utils/errors';
import { torobService } from '../services/torob.service';

const router = Router();

/**
 * Public Google Shopping XML feed for Torob seller panel (classic feed mode).
 * Submit this URL in panel.torob.com:
 *   https://rubberbazar.com/torob/feed.xml
 */
router.get(
  '/feed.xml',
  asyncHandler(async (_req, res) => {
    const xml = await torobService.buildXmlFeed();
    res.setHeader('Content-Type', 'application/xml; charset=utf-8');
    res.setHeader('Cache-Control', 'public, max-age=300, s-maxage=600');
    res.status(200).send(xml);
  })
);

export default router;
