/**
 * Point vehicle makes/models to curated catalog images + brand category logos.
 * Run: npx tsx scripts/update-vehicle-images.ts
 */
import { PrismaClient } from '@prisma/client';

const prisma = new PrismaClient();

const makeLogos: Record<string, string> = {
  'iran-khodro': '/images/cars/ikco-make.png',
  saipa: '/images/cars/saipa-make.png',
  peugeot: '/images/cars/peugeot-make.png',
  toyota: '/images/cars/toyota-make.png',
  hyundai: '/images/cars/hyundai-make.png',
  kia: '/images/cars/kia-make.png',
  renault: '/images/cars/renault-make.png',
  mvm: '/images/cars/mvm-make.png',
  jac: '/images/cars/jac-s5.png',
  lamari: '/images/cars/lamari-eama.png',
};

const modelImages: Record<string, string> = {
  // iran-khodro
  '206': '/images/cars/peugeot-206.png',
  '206-sd': '/images/cars/peugeot-206-sd.png',
  '207': '/images/cars/peugeot-207.png',
  '405': '/images/cars/peugeot-405.png',
  pars: '/images/cars/peugeot-pars.png',
  'samand-lx': '/images/cars/samand-lx.png',
  soren: '/images/cars/samand-lx.png',
  dena: '/images/cars/dena.png',
  'dena-plus': '/images/cars/dena-plus.png',
  rana: '/images/cars/peugeot-206.png',
  tara: '/images/cars/tara.png',
  'tondar-90': '/images/cars/tondar-90.png',
  'haima-s5': '/images/cars/haima-s7.png',
  'haima-s7': '/images/cars/haima-s7.png',
  // saipa
  pride: '/images/cars/pride-all.png',
  tiba: '/images/cars/tiba-sedan.png',
  saina: '/images/cars/saina.png',
  quick: '/images/cars/quick.png',
  shahin: '/images/cars/shahin.png?v=3',
  cerato: '/images/cars/cerato.png?v=2',
  // mvm
  x22: '/images/cars/x22.png?v=2',
  x33: '/images/cars/x33.png?v=2',
  arizo6: '/images/cars/arizo6.png?v=2',
  tiggo7: '/images/cars/tiggo7.png?v=2',
  tiggo8: '/images/cars/tiggo8.png?v=2',
  // jac
  j5: '/images/cars/jac-j5.png?v=2',
  s3: '/images/cars/jac-s3.png?v=2',
  s5: '/images/cars/jac-s5.png?v=2',
  k7: '/images/cars/kmc-k7.png?v=2',
  // hyundai
  elantra: '/images/cars/elantra.png?v=2',
  santafe: '/images/cars/santafe.png?v=2',
  tucson: '/images/cars/tucson.png?v=2',
  // kia
  optima: '/images/cars/optima.png?v=2',
  sportage: '/images/cars/sportage.png?v=2',
  sorento: '/images/cars/sorento.png?v=2',
  // toyota
  corolla: '/images/cars/corolla.png?v=2',
  camry: '/images/cars/camry.png?v=2',
  rav4: '/images/cars/rav4.png?v=2',
  prado: '/images/cars/prado.png?v=2',
  hilux: '/images/cars/hilux.png?v=2',
  'land-cruiser': '/images/cars/land-cruiser.png?v=2',
  // renault
  megan: '/images/cars/megan.png?v=2',
  captur: '/images/cars/captur.png?v=2',
  koleos: '/images/cars/koleos.png?v=2',
  talisman: '/images/cars/talisman.png?v=2',
  // lamari
  eama: '/images/cars/lamari-eama.png?v=2',
};

const categoryLogos: Record<string, string> = {
  nexen: '/images/brands/nexen-transparent.png?v=2',
  windforce: '/images/brands/windforce-transparent.png?v=2',
};

async function main() {
  let makes = 0;
  for (const [slug, logo] of Object.entries(makeLogos)) {
    const res = await prisma.vehicleMake.updateMany({
      where: { slug },
      data: { logo },
    });
    makes += res.count;
    console.log(`MAKE ${slug} -> ${logo} (${res.count})`);
  }

  let models = 0;
  for (const [slug, image] of Object.entries(modelImages)) {
    const res = await prisma.vehicleModel.updateMany({
      where: { slug },
      data: { image },
    });
    models += res.count;
    console.log(`MODEL ${slug} -> ${image} (${res.count})`);
  }

  let cats = 0;
  for (const [slug, image] of Object.entries(categoryLogos)) {
    const res = await prisma.category.updateMany({
      where: { slug },
      data: { image },
    });
    cats += res.count;
    console.log(`CAT ${slug} -> ${image} (${res.count})`);
  }

  console.log(`DONE makes=${makes} models=${models} categories=${cats}`);
}

main()
  .catch((err) => {
    console.error(err);
    process.exit(1);
  })
  .finally(async () => {
    await prisma.$disconnect();
  });
