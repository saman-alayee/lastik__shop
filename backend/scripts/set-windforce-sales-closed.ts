/**
 * Mark all Windforce products as salesClosed (visible, not purchasable).
 * Run: npx tsx scripts/set-windforce-sales-closed.ts
 * Re-open later: SALES_CLOSED=0 npx tsx scripts/set-windforce-sales-closed.ts
 */
import { PrismaClient, Prisma } from '@prisma/client';

const prisma = new PrismaClient();
const closed = process.env.SALES_CLOSED !== '0';

async function main() {
  const products = await prisma.product.findMany({
    where: {
      OR: [
        { tireBrand: 'ویندفورس' },
        { category: { slug: 'windforce' } },
        { slug: { startsWith: 'windforce-' } },
      ],
    },
    select: { id: true, name: true, tireMeta: true, barcode: true },
  });

  let updated = 0;
  for (const product of products) {
    const meta =
      product.tireMeta && typeof product.tireMeta === 'object' && !Array.isArray(product.tireMeta)
        ? { ...(product.tireMeta as Record<string, unknown>) }
        : {};

    if (closed) meta.salesClosed = true;
    else delete meta.salesClosed;

    await prisma.product.update({
      where: { id: product.id },
      data: { tireMeta: meta as Prisma.InputJsonValue, isActive: true },
    });
    updated += 1;
    console.log(`${closed ? 'CLOSE' : 'OPEN'} ${product.barcode || product.id} ${product.name}`);
  }

  const cartPurge = await prisma.cartItem.deleteMany({
    where: { productId: { in: products.map((p) => p.id) } },
  });

  console.log(`DONE products=${updated} salesClosed=${closed} cartLinesRemoved=${cartPurge.count}`);
}

main()
  .catch((err) => {
    console.error(err);
    process.exit(1);
  })
  .finally(async () => {
    await prisma.$disconnect();
  });
