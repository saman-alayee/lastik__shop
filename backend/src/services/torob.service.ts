import type { Prisma } from '@prisma/client';
import prisma from '../config/database';
import { config } from '../config';
import { AppError } from '../utils/errors';
import { isProductSalesClosed, PRODUCT_WARRANTY_TEXT } from '../utils/tire';

const PAGE_SIZE = 100;
const API_VERSION = 'torob_api_v3';

type TorobSort = 'date_added_desc' | 'date_updated_desc' | 'product_id_desc';

export type TorobProductsRequest = {
  page?: number;
  sort?: string;
  cursor?: string;
  page_urls?: string[];
  page_uniques?: string[];
};

type ProductRow = {
  id: string;
  name: string;
  slug: string;
  description: string | null;
  barcode: string | null;
  price: number;
  discountPrice: number | null;
  stock: number;
  image: string | null;
  tireMeta: unknown;
  tireBrand: string | null;
  tireCountry: string | null;
  tireSeason: string | null;
  tirePattern: string | null;
  tireSizeLabel: string | null;
  tireWidth: number | null;
  tireAspect: number | null;
  tireRim: number | null;
  tireLoadIndex: string | null;
  tireSpeedIndex: string | null;
  tireYear: number | null;
  tireUsageType: string | null;
  createdAt: Date;
  updatedAt: Date;
  category: { name: string } | null;
  images: Array<{ url: string; sortOrder: number }>;
};

function siteBaseUrl() {
  return (config.frontendUrl || 'https://rubberbazar.com').replace(/\/+$/, '');
}

function clip(value: string, max: number) {
  const text = String(value || '').trim();
  if (text.length <= max) return text;
  return text.slice(0, max);
}

function toTehranIso(date: Date) {
  const parts = new Intl.DateTimeFormat('en-CA', {
    timeZone: 'Asia/Tehran',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: false,
  }).formatToParts(date);
  const get = (type: string) => parts.find((p) => p.type === type)?.value || '00';
  return `${get('year')}-${get('month')}-${get('day')}T${get('hour')}:${get('minute')}:${get('second')}+03:30`;
}

function absoluteUrl(pathOrUrl: string | null | undefined): string | null {
  if (!pathOrUrl) return null;
  const raw = String(pathOrUrl).trim();
  if (!raw) return null;
  if (/^https?:\/\//i.test(raw)) return raw;
  const base = siteBaseUrl();
  if (raw.startsWith('/')) return `${base}${raw}`;
  return `${base}/${raw}`;
}

function productPageUrl(slug: string) {
  return `${siteBaseUrl()}/products/${encodeURIComponent(slug)}`;
}

function extractSlugFromUrl(url: string): string | null {
  try {
    const parsed = new URL(url);
    const match = parsed.pathname.match(/\/products\/([^/]+)\/?$/i);
    if (!match?.[1]) return null;
    return decodeURIComponent(match[1]);
  } catch {
    return null;
  }
}

function buildSpec(product: ProductRow): Record<string, string | number> {
  const spec: Record<string, string | number> = {};
  if (product.tireBrand) spec['برند'] = product.tireBrand;
  if (product.tireSizeLabel) spec['سایز'] = product.tireSizeLabel;
  if (product.tirePattern) spec['طرح گل'] = product.tirePattern;
  if (product.tireYear) spec['سال تولید'] = product.tireYear;
  if (product.tireSeason) spec['فصل'] = product.tireSeason;
  if (product.tireCountry) spec['کشور'] = product.tireCountry;
  if (product.tireLoadIndex) spec['شاخص بار'] = product.tireLoadIndex;
  if (product.tireSpeedIndex) spec['شاخص سرعت'] = product.tireSpeedIndex;
  if (product.tireUsageType) spec['کاربری'] = product.tireUsageType;
  if (product.tireWidth) spec.width = product.tireWidth;
  if (product.tireAspect) spec.aspect = product.tireAspect;
  if (product.tireRim) spec.rim = product.tireRim;
  if (product.barcode) spec['کد کالا'] = product.barcode;
  spec['گارانتی'] = PRODUCT_WARRANTY_TEXT;
  return spec;
}

function mapProduct(product: ProductRow) {
  const salesClosed = isProductSalesClosed(product);
  const available = !salesClosed && product.stock > 0;
  const price = Number(product.price) || 0;
  const discount = product.discountPrice != null ? Number(product.discountPrice) : null;
  const current = available ? Math.max(0, Math.round(discount ?? price)) : 0;
  const old =
    available && discount != null && price > discount ? Math.round(price) : undefined;

  const imageLinks = [
    ...product.images
      .slice()
      .sort((a, b) => a.sortOrder - b.sortOrder)
      .map((img) => absoluteUrl(img.url))
      .filter((url): url is string => Boolean(url)),
  ];
  const primary = absoluteUrl(product.image);
  if (primary && !imageLinks.includes(primary)) imageLinks.unshift(primary);
  if (!imageLinks.length) {
    // Torob requires at least one image URL; fall back to site logo/placeholder path if needed.
    const fallback = absoluteUrl('/images/brands/nexen.png') || `${siteBaseUrl()}/favicon.ico`;
    imageLinks.push(fallback);
  }

  const subtitleParts = [product.tireBrand, product.tireSizeLabel, product.tirePattern]
    .filter(Boolean)
    .join(' · ');

  return {
    page_unique: product.id,
    page_url: productPageUrl(product.slug),
    product_group_id: product.barcode || product.tireSizeLabel || product.id,
    title: clip(product.name, 500),
    subtitle: subtitleParts ? clip(subtitleParts, 500) : undefined,
    current_price: current,
    ...(old != null ? { old_price: old } : {}),
    availability: available,
    category_name: clip(product.category?.name || 'لاستیک', 200),
    image_links: imageLinks.map((url) => clip(url, 1000)),
    short_desc: clip(
      [product.description ? product.description.replace(/<[^>]+>/g, ' ').trim() : '', PRODUCT_WARRANTY_TEXT]
        .filter(Boolean)
        .join(' — '),
      500
    ),
    spec: buildSpec(product),
    date_added: toTehranIso(product.createdAt),
    date_updated: toTehranIso(product.updatedAt),
  };
}

const productInclude = {
  category: { select: { name: true } },
  images: { select: { url: true, sortOrder: true }, orderBy: { sortOrder: 'asc' as const } },
} satisfies Prisma.ProductInclude;

const baseWhere: Prisma.ProductWhereInput = {
  isActive: true,
};

function parseSort(value: unknown): TorobSort {
  if (value === 'date_added_desc' || value === 'date_updated_desc' || value === 'product_id_desc') {
    return value;
  }
  throw new AppError(400, 'sort parameter is invalid');
}

function orderByForSort(sort: TorobSort): Prisma.ProductOrderByWithRelationInput[] {
  if (sort === 'date_updated_desc') return [{ updatedAt: 'desc' }, { id: 'desc' }];
  if (sort === 'product_id_desc') return [{ id: 'desc' }];
  return [{ createdAt: 'desc' }, { id: 'desc' }];
}

class TorobService {
  async handleProductsRequest(body: TorobProductsRequest) {
    if (!body || typeof body !== 'object' || Array.isArray(body)) {
      throw new AppError(400, 'request body is required');
    }

    const keys = Object.keys(body);
    if (!keys.length) throw new AppError(400, 'request body is empty');

    if (Array.isArray(body.page_urls)) {
      if (!body.page_urls.length) throw new AppError(400, 'page_urls must have at least 1 item');
      return this.byUrls(body.page_urls);
    }
    if (Array.isArray(body.page_uniques)) {
      if (!body.page_uniques.length) throw new AppError(400, 'page_uniques must have at least 1 item');
      return this.byUniques(body.page_uniques);
    }

    const hasPage = Object.prototype.hasOwnProperty.call(body, 'page');
    const hasCursor = Object.prototype.hasOwnProperty.call(body, 'cursor');
    const hasSort = Object.prototype.hasOwnProperty.call(body, 'sort');

    if (!hasSort || typeof body.sort !== 'string' || !body.sort.trim()) {
      throw new AppError(400, 'sort parameter is not provided');
    }
    const sort = parseSort(body.sort);

    // Cursor mode: sort=product_id_desc and no page
    if (hasCursor || (!hasPage && sort === 'product_id_desc')) {
      if (hasPage) throw new AppError(400, 'cursor pagination must not include page');
      if (sort !== 'product_id_desc') {
        throw new AppError(400, 'cursor pagination requires sort=product_id_desc');
      }
      return this.byCursor(typeof body.cursor === 'string' ? body.cursor : undefined);
    }

    if (!hasPage || typeof body.page !== 'number' || !Number.isInteger(body.page) || body.page < 1) {
      throw new AppError(400, 'page parameter is invalid');
    }
    return this.byPage(body.page, sort);
  }

  private async byPage(page: number, sort: TorobSort) {
    const total = await prisma.product.count({ where: baseWhere });
    const maxPages = Math.max(1, Math.ceil(total / PAGE_SIZE));
    const rows = await prisma.product.findMany({
      where: baseWhere,
      include: productInclude,
      orderBy: orderByForSort(sort),
      skip: (page - 1) * PAGE_SIZE,
      take: PAGE_SIZE,
    });
    return {
      api_version: API_VERSION,
      current_page: page,
      total,
      max_pages: maxPages,
      next_cursor: null,
      products: rows.map((row) => mapProduct(row as unknown as ProductRow)),
    };
  }

  private async byCursor(cursor?: string) {
    const where: Prisma.ProductWhereInput = {
      ...baseWhere,
      ...(cursor ? { id: { lt: cursor } } : {}),
    };
    const rows = await prisma.product.findMany({
      where,
      include: productInclude,
      orderBy: [{ id: 'desc' }],
      take: PAGE_SIZE,
    });
    const nextCursor = rows.length === PAGE_SIZE ? rows[rows.length - 1]?.id ?? null : null;
    return {
      api_version: API_VERSION,
      total: null,
      max_pages: null,
      next_cursor: nextCursor,
      products: rows.map((row) => mapProduct(row as unknown as ProductRow)),
    };
  }

  private async byUrls(urls: string[]) {
    const slugs = [...new Set(urls.map(extractSlugFromUrl).filter((s): s is string => Boolean(s)))];
    const rows = slugs.length
      ? await prisma.product.findMany({
          where: { ...baseWhere, slug: { in: slugs } },
          include: productInclude,
        })
      : [];
    const bySlug = new Map(rows.map((row) => [row.slug, row]));
    const products = slugs
      .map((slug) => bySlug.get(slug))
      .filter(Boolean)
      .map((row) => mapProduct(row as unknown as ProductRow));
    return {
      api_version: API_VERSION,
      current_page: 1,
      total: products.length,
      max_pages: 1,
      next_cursor: null,
      products,
    };
  }

  private async byUniques(uniques: string[]) {
    const ids = [...new Set(uniques.map((item) => String(item || '').trim()).filter(Boolean))];
    const rows = ids.length
      ? await prisma.product.findMany({
          where: { ...baseWhere, id: { in: ids } },
          include: productInclude,
        })
      : [];
    const byId = new Map(rows.map((row) => [row.id, row]));
    const products = ids
      .map((id) => byId.get(id))
      .filter(Boolean)
      .map((row) => mapProduct(row as unknown as ProductRow));
    return {
      api_version: API_VERSION,
      current_page: 1,
      total: products.length,
      max_pages: 1,
      next_cursor: null,
      products,
    };
  }

  /** Google Shopping–style XML feed for Torob panel (small-shop mode). */
  async buildXmlFeed() {
    const rows = await prisma.product.findMany({
      where: baseWhere,
      include: productInclude,
      orderBy: [{ updatedAt: 'desc' }, { id: 'desc' }],
      take: 5000,
    });

    const items = rows
      .map((row) => mapProduct(row as unknown as ProductRow))
      .map((product) => {
        const availability = product.availability ? 'in stock' : 'out of stock';
        const image = product.image_links[0] || '';
        const price = `${product.current_price} IRT`;
        const brand =
          typeof product.spec['برند'] === 'string' ? product.spec['برند'] : 'لاستیک بازار';
        return `  <item>
    <g:id>${escapeXml(product.page_unique)}</g:id>
    <g:title>${escapeXml(product.title)}</g:title>
    <g:description>${escapeXml(product.short_desc || product.title)}</g:description>
    <g:link>${escapeXml(product.page_url)}</g:link>
    <g:image_link>${escapeXml(image)}</g:image_link>
    <g:availability>${availability}</g:availability>
    <g:condition>new</g:condition>
    <g:price>${escapeXml(price)}</g:price>
    <g:brand>${escapeXml(String(brand))}</g:brand>
    <g:product_type>${escapeXml(product.category_name || 'لاستیک')}</g:product_type>
  </item>`;
      })
      .join('\n');

    return `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:g="http://base.google.com/ns/1.0">
<channel>
  <title>RubberBazar Torob Feed</title>
  <link>${escapeXml(siteBaseUrl())}</link>
  <description>Product feed for Torob</description>
${items}
</channel>
</rss>
`;
  }
}

function escapeXml(value: string) {
  return String(value)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&apos;');
}

export const torobService = new TorobService();
