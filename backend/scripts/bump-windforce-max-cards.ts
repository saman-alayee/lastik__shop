/**
 * Point Windforce ADVANFORS MAX product images to recomposed cards with cache bust.
 * Run: npx tsx scripts/bump-windforce-max-cards.ts
 */
import { PrismaClient } from '@prisma/client';

const prisma = new PrismaClient();
const VERSION = 'v8';

async function main() {
  const products = await prisma.product.findMany({
    where: {
      isActive: true,
      tireBrand: 'ویندفورس',
      OR: [
        { tirePattern: { contains: 'MAX' } },
        { tireSizeLabel: { endsWith: 'C' } },
        { tireSizeLabel: { startsWith: 'LT' } },
        { tireUsageType: 'van' },
      ],
    },
    select: { id: true, image: true, tirePattern: true, tireSizeLabel: true, barcode: true },
  });

  let updated = 0;
  for (const p of products) {
    if (!p.image) continue;
    const base = p.image.split('?')[0] || p.image;
    // Only bump MAX pattern cards for this request (van commercial line).
    const isMax = String(p.tirePattern || '').toUpperCase().includes('MAX');
    if (!isMax) continue;
    const next = `${base}?${VERSION}`;
    await prisma.product.update({ where: { id: p.id }, data: { image: next } });
    updated += 1;
    console.log(`UPD ${p.barcode || p.id} ${p.tireSizeLabel} -> ${next}`);
  }
  console.log(`DONE updated=${updated}`);
}

main()
  .catch((e) => {
    console.error(e);
    process.exit(1);
  })
  .finally(async () => {
    await prisma.$disconnect();
  });
