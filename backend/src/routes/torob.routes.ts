import { Router } from 'express';
import { AppError } from '../utils/errors';
import { requireTorobAuth } from '../middleware/torobAuth';
import { torobService } from '../services/torob.service';

const router = Router();

/**
 * Torob Product API v3
 * Docs: https://github.com/torob/Torob-Sync/blob/main/product_api_v3.md
 *
 * Submit in Torob panel (API mode):
 *   https://rubberbazar.com/torob_api/v3/products
 */
router.post('/v3/products', requireTorobAuth, async (req, res) => {
  try {
    const result = await torobService.handleProductsRequest(req.body || {});
    res.status(200).json(result);
  } catch (error) {
    if (error instanceof AppError) {
      res.status(error.statusCode).json({ error: error.message });
      return;
    }
    console.error('Torob API error:', error);
    res.status(500).json({ error: 'internal server error' });
  }
});

export default router;
