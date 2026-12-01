import { PrismaClient } from '@prisma/client';
import { vehicleService } from '../src/services/vehicle.service';
import { productService } from '../src/services/product.service';

const prisma = new PrismaClient();

async function check(make: string, model: string) {
  const sizeIds = await vehicleService.resolveCompatibleSizeIds({
    makeSlug: make,
    modelSlug: model,
  });
  const sizes = await prisma.tireSize.findMany({
    where: { id: { in: sizeIds } },
    select: { label: true },
  });
  const result = await productService.getAll({
    tireSizeIds: sizeIds.length ? sizeIds : ['__none__'],
    limit: 20,
    page: 1,
  });
  console.log(
    `${make}/${model} sizes=[${sizes.map((s) => s.label).join(', ')}] products=${result.products.length}`
  );
  for (const p of result.products.slice(0, 8)) {
    console.log(`  - ${p.tireBrand} ${p.tireSizeLabel} ${p.name}`);
  }
}

async function main() {
  await check('iran-khodro', '206');
  await check('iran-khodro', 'tara');
  await check('saipa', 'pride');
  await check('toyota', 'prado');
  await check('lamari', 'eama');
  await check('hyundai', 'elantra');
}

main()
  .catch((e) => {
    console.error(e);
    process.exit(1);
  })
  .finally(async () => {
    await prisma.$disconnect();
  });
