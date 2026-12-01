import { PrismaClient } from '@prisma/client';

const prisma = new PrismaClient();

async function main() {
  const r = await prisma.vehicleModel.updateMany({
    where: { slug: 'shahin' },
    data: { image: '/images/cars/shahin.png?v=3' },
  });
  console.log('upd', r.count);
}

main()
  .catch((e) => {
    console.error(e);
    process.exit(1);
  })
  .finally(async () => {
    await prisma.$disconnect();
  });
