/**
 * Add Windforce inventory from Zino Tejarat 2026 price list (prices in rial → toman).
 * Does NOT wipe Nexen catalog.
 * Run: npx tsx prisma/seed-windforce-inventory.ts
 */
import fs from 'fs';
import path from 'path';
import { PrismaClient } from '@prisma/client';
import { formatTireSizeLabel, parseTireSizeLabel, slugifyTireSize } from '../src/utils/tire';

const prisma = new PrismaClient();

type InventoryRow = {
  sku: string;
  size: string;
  sizeDisplay: string;
  pattern: string;
  year: number;
  stock: number;
  priceRial: number;
  lt?: boolean;
  commercial?: boolean;
  note?: string;
  width?: number;
  aspect?: number;
  rim?: number;
};

const BRAND_FA = 'ویندفورس';
const BRAND_EN = 'Windforce';
const COUNTRY = 'چین';
const LOGO = '/images/brands/windforce-transparent.png';
const SOURCE = 'لیست قیمت زینو تجارت ۱۴۰۴ / 2026';
const CARD_IMAGE_VERSION = 'v8';

const PATTERN_IMAGES: Record<string, string> = {
  'ADVANFORS SUV': '/images/products/windforce/src-advanfors-suv.jpg',
  'ADVANFORS A/T II': '/images/products/windforce/src-advanfors-at-ii.jpg',
  'ADVANFORS MAX': '/images/products/windforce/src-advanfors-max.jpg',
  'ADVANFORS TOURING': '/images/products/windforce/src-advanfors-touring.jpg',
};

function slugify(input: string) {
  return input
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 80);
}

function resolveDims(row: InventoryRow): { width: number; aspect: number; rim: number; label: string } {
  if (row.width && row.aspect && row.rim) {
    return {
      width: row.width,
      aspect: row.aspect,
      rim: row.rim,
      label: row.sizeDisplay || row.size,
    };
  }
  const parsed = parseTireSizeLabel(row.size);
  if (!parsed) {
    throw new Error(`Bad size: ${row.size}`);
  }
  return {
    ...parsed,
    label: row.sizeDisplay || formatTireSizeLabel(parsed.width, parsed.aspect, parsed.rim),
  };
}

function usageType(pattern: string, lt?: boolean, commercial?: boolean) {
  const p = pattern.toUpperCase();
  if (lt || p.includes('A/T')) return 'suv';
  if (commercial || p.includes('MAX')) return 'van';
  if (p.includes('SUV')) return 'suv';
  return 'passenger';
}

function cardImage(row: InventoryRow) {
  const safe = String(row.sizeDisplay || row.size).replace(/\//g, '-').replace(/\s+/g, '');
  return `/images/products/windforce/cards/${row.sku}-${safe}.jpg?${CARD_IMAGE_VERSION}`;
}

async function main() {
  const inventoryPath = path.join(__dirname, 'data', 'windforce-zino-inventory.json');
  const rows = JSON.parse(fs.readFileSync(inventoryPath, 'utf8')) as InventoryRow[];
  console.log(`Windforce rows: ${rows.length}`);

  const category = await prisma.category.upsert({
    where: { slug: 'windforce' },
    create: {
      name: BRAND_FA,
      slug: 'windforce',
      image: LOGO,
      sortOrder: 1,
      isActive: true,
      showOnHome: true,
    },
    update: {
      name: BRAND_FA,
      image: LOGO,
      isActive: true,
      showOnHome: true,
      sortOrder: 1,
    },
  });

  // keep Nexen visible; just ensure Windforce is also on home
  await prisma.category.updateMany({
    where: { slug: 'nexen' },
    data: { isActive: true, showOnHome: true },
  });

  let created = 0;
  let updated = 0;

  for (const [index, row] of rows.entries()) {
    const dims = resolveDims(row);
    const tireSizeLabel =
      row.commercial || row.lt
        ? row.sizeDisplay
        : formatTireSizeLabel(dims.width, dims.aspect, dims.rim);

    const size = await prisma.tireSize.upsert({
      where: { label: formatTireSizeLabel(dims.width, dims.aspect, dims.rim) },
      create: {
        width: dims.width,
        aspect: dims.aspect,
        rim: dims.rim,
        label: formatTireSizeLabel(dims.width, dims.aspect, dims.rim),
        slug: slugifyTireSize(formatTireSizeLabel(dims.width, dims.aspect, dims.rim)),
        isActive: true,
      },
      update: { isActive: true },
    });

    const priceToman = Math.round(Number(row.priceRial) / 10);
    const image = cardImage(row);
    const fallback = PATTERN_IMAGES[row.pattern] || image;
    const usage = usageType(row.pattern, row.lt, row.commercial);
    const name = `لاستیک ${BRAND_FA} ${row.pattern} سایز ${row.sizeDisplay}`;
    const slug = slugify(`windforce-${row.sizeDisplay}-${row.pattern}-${row.sku}`);

    const tireMeta = {
      sizeLabel: tireSizeLabel,
      width: dims.width,
      aspect: dims.aspect,
      rim: dims.rim,
      brand: BRAND_FA,
      brandEn: BRAND_EN,
      country: COUNTRY,
      season: 'all-season',
      pattern: row.pattern,
      year: row.year,
      tubeless: true,
      runFlat: false,
      usageType: usage,
      sku: row.sku,
      lt: Boolean(row.lt),
      commercial: Boolean(row.commercial),
      note: row.note || null,
      priceRial: row.priceRial,
      source: SOURCE,
      pairDiscountPercent: 0,
      setDiscountPercent: 0,
      salesClosed: true,
    };

    const data = {
      name,
      description: `${name} — ساخت ${COUNTRY}، تولید ${row.year}، تیوبلس. قیمت لیست ${row.priceRial.toLocaleString('en-US')} ریال (${priceToman.toLocaleString('en-US')} تومان). منبع: ${SOURCE}.`,
      barcode: row.sku,
      price: priceToman,
      discountPrice: null as number | null,
      stock: row.stock,
      unit: 'حلقه',
      image: (() => {
        const assetPath = image.split('?')[0] || image;
        const abs = path.join(__dirname, '../../frontend/public', assetPath.replace(/^\//, ''));
        return fs.existsSync(abs) ? image : fallback;
      })(),
      categoryId: category.id,
      isActive: true,
      isFeatured: index < 6,
      isNew: true,
      isHomeDeal: false,
      isHomeFeatured: index < 4,
      homeFeaturedSort: 100 + index,
      tireWidth: dims.width,
      tireAspect: dims.aspect,
      tireRim: dims.rim,
      tireSizeLabel,
      tireBrand: BRAND_FA,
      tireCountry: COUNTRY,
      tireSeason: 'all-season',
      tirePattern: row.pattern,
      tireYear: row.year,
      tireTubeless: true,
      tireRunFlat: false,
      tireUsageType: usage,
      tireSizeId: size.id,
      tireMeta,
      seoTitle: `خرید ${name}`,
      seoDescription: `قیمت و موجودی ${name} (${row.stock} حلقه) — تولید ${row.year}.`,
    };

    const existing = await prisma.product.findFirst({
      where: {
        OR: [
          { slug },
          { barcode: row.sku },
          {
            AND: [
              { tireBrand: BRAND_FA },
              { tirePattern: row.pattern },
              { tireSizeLabel },
            ],
          },
        ],
      },
    });

    let productId = existing?.id;
    if (existing) {
      await prisma.product.update({ where: { id: existing.id }, data });
      updated += 1;
    } else {
      const createdProduct = await prisma.product.create({ data: { ...data, slug } });
      productId = createdProduct.id;
      created += 1;
    }

    if (productId) {
      await prisma.productImage.deleteMany({ where: { productId } });
      await prisma.productImage.create({
        data: { productId, url: data.image || image, sortOrder: 0 },
      });
      await prisma.productCategory.upsert({
        where: { productId_categoryId: { productId, categoryId: category.id } },
        create: { productId, categoryId: category.id },
        update: {},
      });
    }

    console.log(
      `${existing ? 'UPD' : 'NEW'} ${row.sku} ${row.sizeDisplay} ${row.pattern} → ${priceToman} تومان / stock ${row.stock}`
    );
  }

  console.log(`Done. created=${created} updated=${updated}`);
}

main()
  .catch((err) => {
    console.error(err);
    process.exit(1);
  })
  .finally(async () => {
    await prisma.$disconnect();
  });
