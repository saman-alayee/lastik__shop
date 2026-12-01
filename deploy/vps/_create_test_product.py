"""Create a 1000-toman test product on production."""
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

(async () => {
  const slug = 'test-payment-1000';
  const existing = await prisma.product.findUnique({ where: { slug } });
  if (existing) {
    const updated = await prisma.product.update({
      where: { slug },
      data: {
        name: 'محصول تست پرداخت ۱۰۰۰ تومان',
        price: 1000,
        discountPrice: null,
        stock: 50,
        isActive: true,
        description: 'محصول تستی برای بررسی درگاه پرداخت — قابل حذف بعد از تست',
      },
    });
    console.log('UPDATED', JSON.stringify({ id: updated.id, slug: updated.slug, price: updated.price, stock: updated.stock }));
    console.log('URL', 'https://rubberbazar.com/products/' + updated.slug);
    console.log('TEST_PRODUCT_OK');
    return;
  }

  let category = await prisma.category.findFirst({ orderBy: { createdAt: 'asc' } });
  if (!category) {
    category = await prisma.category.create({
      data: {
        name: 'تست',
        slug: 'test',
        isActive: true,
      },
    });
  }

  const created = await prisma.product.create({
    data: {
      name: 'محصول تست پرداخت ۱۰۰۰ تومان',
      slug,
      description: 'محصول تستی برای بررسی درگاه پرداخت — قابل حذف بعد از تست',
      price: 1000,
      discountPrice: null,
      stock: 50,
      isActive: true,
      isNew: true,
      unit: 'حلقه',
      categoryId: category.id,
      tireBrand: 'تست',
      tireSizeLabel: 'تست',
      image: '/images/placeholder-product.svg',
    },
  });

  console.log('CREATED', JSON.stringify({ id: created.id, slug: created.slug, price: created.price, stock: created.stock, categoryId: created.categoryId }));
  console.log('URL', 'https://rubberbazar.com/products/' + created.slug);
  console.log('TEST_PRODUCT_OK');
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

code, out, err = run(cmd, timeout=90)
sys.stdout.write(out)
if err.strip():
    sys.stderr.write(err)
raise SystemExit(code)
