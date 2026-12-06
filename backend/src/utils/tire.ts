export type TireMetaInput = {
  sizeLabel?: string;
  width?: number;
  aspect?: number;
  rim?: number;
  brand?: string;
  country?: string;
  season?: string;
  pattern?: string;
  loadIndex?: string;
  speedIndex?: string;
  year?: number;
  tubeless?: boolean;
  runFlat?: boolean;
  usageType?: string;
  pairDiscountPercent?: number;
  setDiscountPercent?: number;
  /** When true, product stays visible but cannot be purchased. */
  salesClosed?: boolean;
  [key: string]: unknown;
};

export const SALES_CLOSED_MESSAGE = 'فروش بسته است';
/** Store-wide warranty for every tire product. */
export const PRODUCT_WARRANTY_PROVIDER = 'زینو تجارت';
export const PRODUCT_WARRANTY_DURATION = 'از تاریخ تولید';
export const PRODUCT_WARRANTY_LABEL = 'گارانتی ۵ ساله زینو تجارت';
export const PRODUCT_WARRANTY_TEXT = 'گارانتی ۵ ساله زینو تجارت از تاریخ تولید';
/** Tire shop sells only even packs: pair (2) or set of 4 (and multiples of 2). */
export const TIRE_PACK_STEP = 2;
export const TIRE_PACK_MIN = 2;
export const TIRE_QTY_ERROR = 'فروش لاستیک فقط به‌صورت جفت (۲ حلقه) یا ست ۴ حلقه است؛ فروش تکی نداریم';

export function isProductSalesClosed(product: { tireMeta?: unknown } | null | undefined): boolean {
  const meta = product?.tireMeta;
  if (!meta || typeof meta !== 'object' || Array.isArray(meta)) return false;
  return Boolean((meta as TireMetaInput).salesClosed);
}

export function isTireSellableProduct(product: {
  tireSizeLabel?: string | null;
  tireBrand?: string | null;
  unit?: string | null;
} | null | undefined): boolean {
  if (!product) return false;
  return Boolean(product.tireSizeLabel || product.tireBrand || product.unit === 'حلقه');
}

export function isValidTirePackQuantity(quantity: number): boolean {
  const qty = Math.floor(Number(quantity));
  return Number.isFinite(qty) && qty >= TIRE_PACK_MIN && qty % TIRE_PACK_STEP === 0;
}

/** Round odd leftovers up to next valid pack (e.g. 1→2, 3→4). */
export function normalizeTirePackQuantity(quantity: number): number {
  let qty = Math.floor(Number(quantity) || 0);
  if (qty <= 0) return 0;
  if (qty % TIRE_PACK_STEP !== 0) qty += 1;
  if (qty < TIRE_PACK_MIN) qty = TIRE_PACK_MIN;
  return qty;
}

export function formatTireSizeLabel(width: number, aspect: number, rim: number) {
  return `${width}/${aspect}R${rim}`;
}

export function parseTireSizeLabel(label: string): { width: number; aspect: number; rim: number } | null {
  const cleaned = String(label || '')
    .trim()
    .toUpperCase()
    .replace(/\s+/g, '');
  const match = cleaned.match(/^(\d{3})\/(\d{2,3})R(\d{2})$/);
  if (!match) return null;
  return {
    width: Number(match[1]),
    aspect: Number(match[2]),
    rim: Number(match[3]),
  };
}

export function slugifyTireSize(label: string) {
  return String(label || '')
    .trim()
    .toLowerCase()
    .replace(/\//g, '-')
    .replace(/[^a-z0-9-]/g, '');
}

/** Flatten tireMeta + explicit columns for DB write */
export function resolveTireFields(input: {
  tireMeta?: TireMetaInput | null;
  tireWidth?: number | null;
  tireAspect?: number | null;
  tireRim?: number | null;
  tireSizeLabel?: string | null;
  tireBrand?: string | null;
  tireCountry?: string | null;
  tireSeason?: string | null;
  tirePattern?: string | null;
  tireLoadIndex?: string | null;
  tireSpeedIndex?: string | null;
  tireYear?: number | null;
  tireTubeless?: boolean | null;
  tireRunFlat?: boolean | null;
  tireUsageType?: string | null;
  tireSizeId?: string | null;
}) {
  const meta = (input.tireMeta && typeof input.tireMeta === 'object' ? input.tireMeta : {}) as TireMetaInput;
  const fromLabel = input.tireSizeLabel
    ? parseTireSizeLabel(input.tireSizeLabel)
    : meta.sizeLabel
      ? parseTireSizeLabel(String(meta.sizeLabel))
      : null;

  const width = input.tireWidth ?? meta.width ?? fromLabel?.width ?? null;
  const aspect = input.tireAspect ?? meta.aspect ?? fromLabel?.aspect ?? null;
  const rim = input.tireRim ?? meta.rim ?? fromLabel?.rim ?? null;
  const sizeLabel =
    (input.tireSizeLabel || meta.sizeLabel || (width && aspect && rim ? formatTireSizeLabel(width, aspect, rim) : null)) ??
    null;

  const nextMeta: TireMetaInput = {
    ...meta,
    ...(sizeLabel ? { sizeLabel } : {}),
    ...(width != null ? { width } : {}),
    ...(aspect != null ? { aspect } : {}),
    ...(rim != null ? { rim } : {}),
  };

  return {
    tireMeta: Object.keys(nextMeta).length ? nextMeta : null,
    tireWidth: width,
    tireAspect: aspect,
    tireRim: rim,
    tireSizeLabel: sizeLabel,
    tireBrand: input.tireBrand ?? (meta.brand ? String(meta.brand) : null),
    tireCountry: input.tireCountry ?? (meta.country ? String(meta.country) : null),
    tireSeason: input.tireSeason ?? (meta.season ? String(meta.season) : null),
    tirePattern: input.tirePattern ?? (meta.pattern ? String(meta.pattern) : null),
    tireLoadIndex: input.tireLoadIndex ?? (meta.loadIndex ? String(meta.loadIndex) : null),
    tireSpeedIndex: input.tireSpeedIndex ?? (meta.speedIndex ? String(meta.speedIndex) : null),
    tireYear: input.tireYear ?? (typeof meta.year === 'number' ? meta.year : null),
    tireTubeless:
      input.tireTubeless ?? (typeof meta.tubeless === 'boolean' ? meta.tubeless : null),
    tireRunFlat: input.tireRunFlat ?? (typeof meta.runFlat === 'boolean' ? meta.runFlat : null),
    tireUsageType: input.tireUsageType ?? (meta.usageType ? String(meta.usageType) : null),
    tireSizeId: input.tireSizeId ?? null,
  };
}

export function computeBundlePrices(unitPrice: number, tireMeta?: TireMetaInput | null) {
  const pairDiscount = Number(tireMeta?.pairDiscountPercent ?? 0);
  const setDiscount = Number(tireMeta?.setDiscountPercent ?? 0);
  const pair = Math.round(unitPrice * 2 * (1 - Math.min(Math.max(pairDiscount, 0), 50) / 100));
  const setOf4 = Math.round(unitPrice * 4 * (1 - Math.min(Math.max(setDiscount, 0), 50) / 100));
  return { pairPrice: pair, setPrice: setOf4 };
}
