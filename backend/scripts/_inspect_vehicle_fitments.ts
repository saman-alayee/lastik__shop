import { PrismaClient } from '@prisma/client';

const prisma = new PrismaClient();

async function main() {
  const makes = await prisma.vehicleMake.findMany({
    include: {
      models: {
        include: { fitments: { include: { tireSize: true } } },
        orderBy: { sortOrder: 'asc' },
      },
    },
    orderBy: { sortOrder: 'asc' },
  });

  for (const m of makes) {
    console.log(`MAKE ${m.slug} ${m.name} models=${m.models.length}`);
    for (const mo of m.models) {
      const sizes = mo.fitments
        .map((f) => `${f.tireSize.label}${f.isStandard ? '*' : ''}`)
        .join(', ');
      console.log(`  ${mo.slug}: ${sizes || '-'}`);
    }
  }

  const sizes = await prisma.product.groupBy({
    by: ['tireSizeLabel'],
    where: { isActive: true, tireSizeLabel: { not: null } },
    _count: true,
  });
  console.log('PRODUCT_SIZES');
  for (const s of sizes.sort((a, b) => String(a.tireSizeLabel).localeCompare(String(b.tireSizeLabel)))) {
    console.log(`${s._count} ${s.tireSizeLabel}`);
  }
}

main()
  .catch((e) => {
    console.error(e);
    process.exit(1);
  })
  .finally(async () => {
    await prisma.$disconnect();
  });
