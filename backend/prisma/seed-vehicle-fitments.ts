/**
 * Rebuild vehicle makes/models/fitments from Iran-market OEM size charts.
 * Also relinks products.tireSizeId by tireSizeLabel.
 *
 * Run: npx tsx prisma/seed-vehicle-fitments.ts
 */
import fs from 'fs';
import path from 'path';
import { PrismaClient } from '@prisma/client';
import { formatTireSizeLabel, parseTireSizeLabel, slugifyTireSize } from '../src/utils/tire';

const prisma = new PrismaClient();

type SizeSpec = { label: string; standard?: boolean; note?: string };
type ModelSpec = {
  slug: string;
  name: string;
  nameEn?: string;
  image?: string;
  sortOrder?: number;
  sizes: SizeSpec[];
};
type MakeSpec = {
  slug: string;
  name: string;
  nameEn?: string;
  logo?: string;
  sortOrder?: number;
  models: ModelSpec[];
};

function normalizeLabel(label: string) {
  return String(label || '')
    .trim()
    .toUpperCase()
    .replace(/^LT/, '')
    .replace(/\s+/g, '');
}

async function upsertTireSize(labelRaw: string) {
  const label = normalizeLabel(labelRaw);
  const parsed = parseTireSizeLabel(label);
  if (!parsed) {
    throw new Error(`Cannot parse tire size: ${labelRaw}`);
  }
  const canonical = formatTireSizeLabel(parsed.width, parsed.aspect, parsed.rim);
  return prisma.tireSize.upsert({
    where: { label: canonical },
    create: {
      width: parsed.width,
      aspect: parsed.aspect,
      rim: parsed.rim,
      label: canonical,
      slug: slugifyTireSize(canonical),
      isActive: true,
    },
    update: {
      width: parsed.width,
      aspect: parsed.aspect,
      rim: parsed.rim,
      slug: slugifyTireSize(canonical),
      isActive: true,
    },
  });
}

async function main() {
  const dataPath = path.join(__dirname, 'data', 'vehicle-fitments-iran.json');
  const payload = JSON.parse(fs.readFileSync(dataPath, 'utf8')) as { makes: MakeSpec[] };

  // Hide legacy empty/misplaced Peugeot make (models live under ایران‌خودرو).
  await prisma.vehicleMake.updateMany({
    where: { slug: 'peugeot' },
    data: { isActive: false },
  });

  // Deactivate fragmented legacy Saipa/IKCO model slugs we replace with cleaner ones.
  const legacyModelSlugs = [
    'pride-131',
    'pride-111-131',
    'tiba-hatch',
    'tiba-sedan',
  ];
  await prisma.vehicleModel.updateMany({
    where: { slug: { in: legacyModelSlugs } },
    data: { isActive: false },
  });

  let makeCount = 0;
  let modelCount = 0;
  let fitmentCount = 0;

  for (const makeSpec of payload.makes) {
    const make = await prisma.vehicleMake.upsert({
      where: { slug: makeSpec.slug },
      create: {
        slug: makeSpec.slug,
        name: makeSpec.name,
        nameEn: makeSpec.nameEn || null,
        logo: makeSpec.logo || null,
        sortOrder: makeSpec.sortOrder ?? 0,
        isActive: true,
      },
      update: {
        name: makeSpec.name,
        nameEn: makeSpec.nameEn || null,
        logo: makeSpec.logo ?? undefined,
        sortOrder: makeSpec.sortOrder ?? 0,
        isActive: true,
      },
    });
    makeCount += 1;

    const keepModelIds: string[] = [];

    for (const modelSpec of makeSpec.models) {
      const model = await prisma.vehicleModel.upsert({
        where: { makeId_slug: { makeId: make.id, slug: modelSpec.slug } },
        create: {
          makeId: make.id,
          slug: modelSpec.slug,
          name: modelSpec.name,
          nameEn: modelSpec.nameEn || null,
          image: modelSpec.image || null,
          sortOrder: modelSpec.sortOrder ?? 0,
          isActive: true,
        },
        update: {
          name: modelSpec.name,
          nameEn: modelSpec.nameEn || null,
          image: modelSpec.image ?? undefined,
          sortOrder: modelSpec.sortOrder ?? 0,
          isActive: true,
        },
      });
      keepModelIds.push(model.id);
      modelCount += 1;

      // Replace fitments for this model so wrong legacy sizes disappear.
      await prisma.vehicleFitment.deleteMany({ where: { modelId: model.id } });

      for (const sizeSpec of modelSpec.sizes) {
        const tireSize = await upsertTireSize(sizeSpec.label);
        await prisma.vehicleFitment.create({
          data: {
            modelId: model.id,
            tireSizeId: tireSize.id,
            isStandard: sizeSpec.standard !== false,
            note: sizeSpec.note || null,
            yearFrom: 2005,
            yearTo: 2026,
          },
        });
        fitmentCount += 1;
      }
    }

    // Keep other active models under this make only if they still have fitments.
    // Do not mass-deactivate unknown models outside this seed file.
    void keepModelIds;
  }

  // Relink products to tire sizes by label (critical for vehicle filter).
  const allSizes = await prisma.tireSize.findMany();
  const byLabel = new Map(allSizes.map((s) => [normalizeLabel(s.label), s]));

  const products = await prisma.product.findMany({
    where: { tireSizeLabel: { not: null } },
    select: { id: true, tireSizeLabel: true, tireWidth: true, tireAspect: true, tireRim: true, tireSizeId: true },
  });

  let relinked = 0;
  for (const product of products) {
    let size = product.tireSizeLabel ? byLabel.get(normalizeLabel(product.tireSizeLabel)) : undefined;

    if (!size && product.tireWidth && product.tireAspect && product.tireRim) {
      const label = formatTireSizeLabel(product.tireWidth, product.tireAspect, product.tireRim);
      size = byLabel.get(normalizeLabel(label));
      if (!size) {
        size = await upsertTireSize(label);
        byLabel.set(normalizeLabel(label), size);
      }
    } else if (!size && product.tireSizeLabel) {
      const parsed = parseTireSizeLabel(normalizeLabel(product.tireSizeLabel));
      if (parsed) {
        size = await upsertTireSize(formatTireSizeLabel(parsed.width, parsed.aspect, parsed.rim));
        byLabel.set(normalizeLabel(size.label), size);
      }
    }

    if (size && product.tireSizeId !== size.id) {
      await prisma.product.update({
        where: { id: product.id },
        data: {
          tireSizeId: size.id,
          tireSizeLabel: size.label,
          tireWidth: size.width,
          tireAspect: size.aspect,
          tireRim: size.rim,
        },
      });
      relinked += 1;
    }
  }

  console.log(
    `DONE makes=${makeCount} models=${modelCount} fitments=${fitmentCount} productsRelinked=${relinked}`
  );
}

main()
  .catch((err) => {
    console.error(err);
    process.exit(1);
  })
  .finally(async () => {
    await prisma.$disconnect();
  });
