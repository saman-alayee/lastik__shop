"""Raise all product price + discountPrice by 10% on production SQLite."""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from ubuntu_ssh import run

cmd = r"""
set -euo pipefail
cd /opt/rubberbazar/backend
node <<'NODE'
const { PrismaClient } = require('@prisma/client');
const prisma = new PrismaClient();

function bump(n) {
  if (n == null) return null;
  return Math.round(Number(n) * 1.1);
}

(async () => {
  const products = await prisma.product.findMany({
    select: { id: true, name: true, price: true, discountPrice: true },
  });
  console.log('BEFORE_COUNT', products.length);
  if (products[0]) {
    console.log('SAMPLE_BEFORE', JSON.stringify(products[0]));
  }

  let updated = 0;
  for (const p of products) {
    const price = bump(p.price);
    const discountPrice = p.discountPrice == null ? null : bump(p.discountPrice);
    await prisma.product.update({
      where: { id: p.id },
      data: { price, discountPrice },
    });
    updated += 1;
  }

  const after = await prisma.product.findMany({
    select: { id: true, name: true, price: true, discountPrice: true },
    take: 3,
  });
  console.log('UPDATED', updated);
  console.log('SAMPLE_AFTER', JSON.stringify(after));
  const agg = await prisma.product.aggregate({
    _avg: { price: true },
    _min: { price: true },
    _max: { price: true },
  });
  console.log('AGG', JSON.stringify(agg));
  console.log('PRICE_BUMP_10_OK');
})()
  .catch((e) => {
    console.error(e);
    process.exit(1);
  })
  .finally(async () => {
    await prisma.$disconnect();
  });
NODE
"""

code, out, err = run(cmd, timeout=180)
sys.stdout.write(out)
if err.strip():
    sys.stderr.write(err)
raise SystemExit(code)
