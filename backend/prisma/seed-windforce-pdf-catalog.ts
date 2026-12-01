import fs from 'fs';
import path from 'path';
import { PrismaClient } from '@prisma/client';
import { formatTireSizeLabel, parseTireSizeLabel, slugifyTireSize } from '../src/utils/tire';

const prisma = new PrismaClient();

type Row = {
  sku: string;
  pattern: string;
  sizeDisplay: string;
  size: string;
  loadIndex?: string;
  speedIndex?: string;
  year: number;
  width?: number;
  aspect?: number;
  rim?: number;
  commercial?: boolean;
};

const BRAND_FA = 'ویندفورس';
const BRAND_EN = 'Windforce';
const COUNTRY = 'چین';
const SOURCE = 'Windforce PDF 2026 catalogue';
const CARD_IMAGE_VERSION = 'v8';

const PATTERN_IMAGES: Record<string, string> = {
  'ADVANFORS TOURING': '/images/products/windforce/src-advanfors-touring.jpg',
  'ADVANFORS MAX': '/images/products/windforce/src-advanfors-max.jpg',
};

function slugify(input: string) {
  return input.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 90);
}

function usageType(pattern: string, commercial?: boolean) {
  if (commercial || pattern.includes('MAX')) return 'van';
  return 'passenger';
}

function estimatePrice(width: number, aspect: number, rim: number, commercial?: boolean) {
  const baseByRim: Record<number, number> = {
    13: 8_500_000,
    14: 10_500_000,
    15: 12_800_000,
    16: 15_500_000,
    17: 19_800_000,
  };
  const base = baseByRim[rim] ?? 11_000_000;
  const adjust = Math.round((width - 185) * 35_000) + Math.round((70 - aspect) * 18_000);
  const van = commercial ? 1_900_000 : 0;
  return Math.max(7_900_000, base + adjust + van);
}

function resolveDims(row: Row) {
  if (row.width && row.aspect && row.rim) {
    return { width: row.width, aspect: row.aspect, rim: row.rim };
  }
  const parsed = parseTireSizeLabel(row.size);
  if (!parsed) throw new Error(`Bad size: ${row.size}`);
  return parsed;
}

async function main() {
  const p = path.join(__dirname, 'data', 'windforce-pdf-catalog-2026.json');
  const rows = JSON.parse(fs.readFileSync(p, 'utf8')) as Row[];
  const category = await prisma.category.findUnique({ where: { slug: 'windforce' } });
  if (!category) throw new Error('windforce category missing; run seed-windforce-inventory first');

  let created = 0;
  let updated = 0;
  for (const [index, row] of rows.entries()) {
    const dims = resolveDims(row);
    const normalLabel = formatTireSizeLabel(dims.width, dims.aspect, dims.rim);
    const tireSize = await prisma.tireSize.upsert({
      where: { label: normalLabel },
      create: {
        width: dims.width,
        aspect: dims.aspect,
        rim: dims.rim,
        label: normalLabel,
        slug: slugifyTireSize(normalLabel),
        isActive: true,
      },
      update: { isActive: true },
    });

    const price = estimatePrice(dims.width, dims.aspect, dims.rim, row.commercial);
    const usage = usageType(row.pattern, row.commercial);
    const name = `لاستیک ${BRAND_FA} ${row.pattern} سایز ${row.sizeDisplay}`;
    const slug = slugify(`windforce-pdf-${row.pattern}-${row.sizeDisplay}-${row.sku}`);

    const tireMeta = {
      brand: BRAND_FA,
      brandEn: BRAND_EN,
      country: COUNTRY,
      pattern: row.pattern,
      sizeLabel: row.sizeDisplay,
      width: dims.width,
      aspect: dims.aspect,
      rim: dims.rim,
      year: row.year,
      loadIndex: row.loadIndex || null,
      speedIndex: row.speedIndex || null,
      sku: row.sku,
      source: SOURCE,
      tubeless: true,
      runFlat: false,
      usageType: usage,
      pairDiscountPercent: 0,
      setDiscountPercent: 0,
      salesClosed: true,
    };

    const safe = String(row.sizeDisplay || row.size).replace(/\//g, '-').replace(/\s+/g, '');
    const cardImage = `/images/products/windforce/cards/${row.sku}-${safe}.jpg?${CARD_IMAGE_VERSION}`;
    const image = fs.existsSync(
      path.join(__dirname, '../../frontend/public', (cardImage.split('?')[0] || cardImage).replace(/^\//, ''))
    )
      ? cardImage
      : PATTERN_IMAGES[row.pattern] || '/images/products/windforce/src-advanfors-touring.jpg';
    const data = {
      name,
      description: `${name} — داده فنی از کاتالوگ Windforce 2026. شاخص بار ${row.loadIndex || '-'}، شاخص سرعت ${row.speedIndex || '-'}.`,
      barcode: row.sku,
      price,
      discountPrice: null as number | null,
      stock: 6,
      unit: 'حلقه',
      image,
      categoryId: category.id,
      isActive: true,
      isFeatured: false,
      isNew: true,
      isHomeDeal: false,
      isHomeFeatured: false,
      homeFeaturedSort: 300 + index,
      tireWidth: dims.width,
      tireAspect: dims.aspect,
      tireRim: dims.rim,
      tireSizeLabel: row.sizeDisplay,
      tireBrand: BRAND_FA,
      tireCountry: COUNTRY,
      tireSeason: 'all-season',
      tirePattern: row.pattern,
      tireLoadIndex: row.loadIndex || null,
      tireSpeedIndex: row.speedIndex || null,
      tireYear: row.year,
      tireTubeless: true,
      tireRunFlat: false,
      tireUsageType: usage,
      tireSizeId: tireSize.id,
      tireMeta,
      seoTitle: `خرید ${name}`,
      seoDescription: `مشخصات فنی ${name} از کاتالوگ رسمی ویندفورس 2026.`,
    };

    const existing = await prisma.product.findFirst({
      where: {
        OR: [{ slug }, { barcode: row.sku }],
      },
    });
    let productId = existing?.id;
    if (existing) {
      await prisma.product.update({ where: { id: existing.id }, data });
      updated++;
    } else {
      const createdProduct = await prisma.product.create({ data: { ...data, slug } });
      productId = createdProduct.id;
      created++;
    }
    if (productId) {
      await prisma.productImage.deleteMany({ where: { productId } });
      await prisma.productImage.create({ data: { productId, url: image, sortOrder: 0 } });
      await prisma.productCategory.upsert({
        where: { productId_categoryId: { productId, categoryId: category.id } },
        create: { productId, categoryId: category.id },
        update: {},
      });
    }
    console.log(`${existing ? 'UPD' : 'NEW'} ${row.sku} ${row.sizeDisplay}`);
  }
  console.log(`Windforce PDF done. created=${created} updated=${updated}`);
}

main()
  .catch((err) => {
    console.error(err);
    process.exit(1);
  })
  .finally(async () => {
    await prisma.$disconnect();
  });

