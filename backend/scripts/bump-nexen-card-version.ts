import { PrismaClient } from '@prisma/client';

const prisma = new PrismaClient();
const VERSION = 'v2';

function withVersion(url: string) {
  const base = url.split('?')[0] || url;
  return `${base}?${VERSION}`;
}

async function main() {
  const rows = await prisma.product.findMany({
    where: {
      isActive: true,
      tireBrand: 'نکسن',
      image: { contains: '/images/products/nexen/cards/' },
    },
    select: { id: true, image: true },
  });

  let updated = 0;
  for (const row of rows) {
    if (!row.image) continue;
    const next = withVersion(row.image);
    if (next === row.image) continue;
    await prisma.product.update({ where: { id: row.id }, data: { image: next } });
    updated += 1;
  }

  const imageRows = await prisma.productImage.findMany({
    where: { url: { contains: '/images/products/nexen/cards/' } },
    select: { id: true, url: true },
  });

  let imageUpdated = 0;
  for (const row of imageRows) {
    const next = withVersion(row.url);
    if (next === row.url) continue;
    await prisma.productImage.update({ where: { id: row.id }, data: { url: next } });
    imageUpdated += 1;
  }

  console.log(`NEXEN_VERSION_OK products=${updated} images=${imageUpdated} version=${VERSION}`);
}

main()
  .catch((err) => {
    console.error(err);
    process.exit(1);
  })
  .finally(async () => {
    await prisma.$disconnect();
  });
