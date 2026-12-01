import { PrismaClient } from '@prisma/client';

const prisma = new PrismaClient();

async function main() {
  const iranKhodro = await prisma.vehicleMake.findUnique({ where: { slug: 'iran-khodro' } });
  if (!iranKhodro) {
    throw new Error('make iran-khodro not found');
  }

  const targetSlugs = ['206', '206-sd', '207', '405', 'pars'];
  const models = await prisma.vehicleModel.findMany({
    where: { slug: { in: targetSlugs } },
    select: { id: true, slug: true, makeId: true, name: true },
  });

  let moved = 0;
  for (const model of models) {
    if (model.makeId === iranKhodro.id) continue;
    await prisma.vehicleModel.update({
      where: { id: model.id },
      data: { makeId: iranKhodro.id, isActive: true },
    });
    moved += 1;
    console.log(`MOVED ${model.slug} -> iran-khodro`);
  }

  // Keep display order predictable in the make filter.
  const orderMap: Record<string, number> = {
    '206': 1,
    '206-sd': 2,
    '207': 3,
    '405': 4,
    'pars': 5,
    'samand-lx': 6,
    'tondar-90': 7,
  };
  for (const [slug, sortOrder] of Object.entries(orderMap)) {
    await prisma.vehicleModel.updateMany({
      where: { slug, makeId: iranKhodro.id },
      data: { sortOrder },
    });
  }

  const counts = await prisma.vehicleMake.findMany({
    where: { slug: { in: ['peugeot', 'iran-khodro'] } },
    include: { _count: { select: { models: true } } },
    orderBy: { slug: 'asc' },
  });
  console.log(
    'MAKE_COUNTS',
    counts.map((m) => `${m.slug}:${m._count.models}`).join(', ')
  );
  console.log(`DONE moved=${moved}`);
}

main()
  .catch((err) => {
    console.error(err);
    process.exit(1);
  })
  .finally(async () => {
    await prisma.$disconnect();
  });
