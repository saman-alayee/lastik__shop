/**
 * Update Nexen catalog years/patterns based on Zeno Tejarat photo list.
 * Run: npx tsx scripts/update-nexen-from-photo.ts
 */
import { PrismaClient } from '@prisma/client';

const prisma = new PrismaClient();

type Patch = {
  size: string;
  year: number;
  patternKeys: string[];
  patternDisplay: string;
  patternMeta: string;
};

const patches: Patch[] = [
  // White rows: keep 2025 (already correct) — only touch yellow 2024 rows + NBLUE HD naming
  {
    size: '195/60R16',
    year: 2024,
    patternKeys: ["N'Blue HD Plus", "N'Blue HD", 'NBLUE HD PLUS', 'NBLUE HD'],
    patternDisplay: "N'Blue HD",
    patternMeta: 'NBLUE HD',
  },
  {
    size: '205/60R16',
    year: 2024,
    patternKeys: ["N'Blue HD Plus", "N'Blue HD", 'NBLUE HD PLUS', 'NBLUE HD'],
    patternDisplay: "N'Blue HD",
    patternMeta: 'NBLUE HD',
  },
  {
    size: '235/60R16',
    year: 2024,
    patternKeys: ["N'Blue HD Plus", 'NBLUE HD PLUS'],
    patternDisplay: "N'Blue HD Plus",
    patternMeta: 'NBLUE HD PLUS',
  },
  {
    size: '225/55R17',
    year: 2024,
    patternKeys: ['CP671'],
    patternDisplay: 'CP671',
    patternMeta: 'CP671',
  },
  {
    size: '225/60R17',
    year: 2024,
    patternKeys: ["N'Blue HD Plus", 'NBLUE HD PLUS'],
    patternDisplay: "N'Blue HD Plus",
    patternMeta: 'NBLUE HD PLUS',
  },
  {
    size: '235/50R18',
    year: 2024,
    patternKeys: ["N'Fera Supreme", 'NFERA SUPREME', 'NF SUPREME'],
    patternDisplay: "N'Fera Supreme",
    patternMeta: 'NFERA SUPREME',
  },
  {
    size: '245/60R18',
    year: 2024,
    patternKeys: ["N'Fera Supreme", 'NFERA SUPREME', 'NF SUPREME'],
    patternDisplay: "N'Fera Supreme",
    patternMeta: 'NFERA SUPREME',
  },
  {
    size: '265/60R18',
    year: 2024,
    patternKeys: ['Roadian 542', 'RO542', 'RO-542'],
    patternDisplay: 'Roadian 542',
    patternMeta: 'RO542',
  },
];

function normalize(value: string) {
  return String(value || '')
    .toUpperCase()
    .replace(/['’`]/g, '')
    .replace(/N-BLUE/g, 'NBLUE')
    .replace(/N BLUE/g, 'NBLUE')
    .replace(/\s+/g, ' ')
    .trim();
}

async function main() {
  let updated = 0;

  for (const patch of patches) {
    const products = await prisma.product.findMany({
      where: {
        isActive: true,
        tireBrand: 'نکسن',
        tireSizeLabel: patch.size,
      },
    });

    const matches = products.filter((p) => {
      const current = normalize(p.tirePattern || '');
      return patch.patternKeys.some((key) => normalize(key) === current || current.includes(normalize(key)));
    });

    if (!matches.length) {
      console.log(`MISS ${patch.size} ${patch.patternMeta}`);
      continue;
    }

    for (const product of matches) {
      const meta =
        product.tireMeta && typeof product.tireMeta === 'object' && !Array.isArray(product.tireMeta)
          ? { ...(product.tireMeta as Record<string, unknown>) }
          : {};

      meta.year = patch.year;
      meta.pattern = patch.patternMeta;
      meta.patternDisplay = patch.patternDisplay;

      await prisma.product.update({
        where: { id: product.id },
        data: {
          tireYear: patch.year,
          tirePattern: patch.patternDisplay,
          tireMeta: meta,
          name: product.name.includes(patch.size)
            ? `لاستیک نکسن ${patch.patternDisplay} سایز ${patch.size}`
            : product.name,
        },
      });
      updated += 1;
      console.log(
        `UPD ${product.barcode || product.id} ${patch.size} -> year=${patch.year} pattern=${patch.patternDisplay}`
      );
    }
  }

  console.log(`DONE updated=${updated}`);
}

main()
  .catch((err) => {
    console.error(err);
    process.exit(1);
  })
  .finally(async () => {
    await prisma.$disconnect();
  });
