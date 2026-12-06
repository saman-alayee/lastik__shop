/** Brand & store copy — change here without touching layout code. */
export const SITE_NAME = 'لاستیک بازار';
export const SITE_TAGLINE = 'جاده، از انتخاب تو شروع می‌شه';
export const SITE_DESCRIPTION =
  'خرید آنلاین لاستیک خودرو از لاستیک بازار با جستجوی تخصصی بر اساس خودرو و سایز، برندهای معتبر، قیمت شفاف و ارسال سریع.';

/** Public brand assets generated from RubberBazar logo pack (transparent PNGs). */
const LOGO_VER = '20261118b';
export const SITE_LOGO_MARK = `/logo-icon.png?v=${LOGO_VER}`;
export const SITE_LOGO_FULL = `/logo-full.png?v=${LOGO_VER}`;
/** Light/white ink version for dark backgrounds (header, footer, hero). */
export const SITE_LOGO_MARK_DARK = `/logo-icon-dark.png?v=${LOGO_VER}`;
export const SITE_LOGO_FULL_DARK = `/logo-full-dark.png?v=${LOGO_VER}`;
export const SITE_LOGO_OG = `/logo.png?v=${LOGO_VER}`;

export const STORE_MODE = 'tire' as const;

export const ANNOUNCEMENT_TEXT =
  'ارسال سریع به سراسر کشور | گارانتی ۵ ساله زینو تجارت از تاریخ تولید';

/** Store-wide product warranty (applies to every tire). */
export const PRODUCT_WARRANTY_PROVIDER = 'زینو تجارت';
export const PRODUCT_WARRANTY_DURATION = 'از تاریخ تولید';
export const PRODUCT_WARRANTY_LABEL = 'گارانتی ۵ ساله زینو تجارت';
export const PRODUCT_WARRANTY_TEXT = 'گارانتی ۵ ساله زینو تجارت از تاریخ تولید';

/** Support / sales phone (shown site-wide). */
export const CONTACT_PHONE = '09382666700';
export const CONTACT_EMAIL = 'info@rubberbazar.ir';
export const STORE_HOURS = 'هر روز از ۹ صبح تا ۲۱';

/** E.164 without + for messenger deep-links */
const SUPPORT_PHONE_E164 = '989382666700';
const SUPPORT_PHONE_LOCAL = '09382666700';

export const SOCIAL_LINKS = {
  whatsapp: `https://wa.me/${SUPPORT_PHONE_E164}`,
  /** Opens Telegram app chat by phone when installed */
  telegram: `tg://resolve?phone=${SUPPORT_PHONE_LOCAL.replace(/^0/, '')}`,
  bale: `https://ble.ir/chat/?uid=${SUPPORT_PHONE_LOCAL}`,
  rubika: `https://rubika.ir/${SUPPORT_PHONE_LOCAL}`,
  soroush: `https://splus.ir/${SUPPORT_PHONE_LOCAL}`,
  whatsappGroup: '',
  rubikaChannel: '',
  rubikaAdmin: `https://rubika.ir/${SUPPORT_PHONE_LOCAL}`,
};

export const ENAMAD = {
  id: '8888992',
  code: 'OfVsxk5xwxBBlytZ5adcGQ70dQgxXT5L',
  href: 'https://trustseal.enamad.ir/?id=8888992&Code=OfVsxk5xwxBBlytZ5adcGQ70dQgxXT5L',
  image:
    'https://trustseal.enamad.ir/logo.aspx?id=8888992&Code=OfVsxk5xwxBBlytZ5adcGQ70dQgxXT5L',
};

/**
 * Exact Enamad panel snippet — do not add rel / class / width / aria on the <a>/<img>.
 * Render via v-html so frameworks cannot inject noopener/noreferrer.
 */
export const ENAMAD_HTML =
  "<a referrerpolicy='origin' target='_blank' href='https://trustseal.enamad.ir/?id=8888992&Code=OfVsxk5xwxBBlytZ5adcGQ70dQgxXT5L'><img referrerpolicy='origin' src='https://trustseal.enamad.ir/logo.aspx?id=8888992&Code=OfVsxk5xwxBBlytZ5adcGQ70dQgxXT5L' alt='' style='cursor:pointer' code='OfVsxk5xwxBBlytZ5adcGQ70dQgxXT5L'></a>";

export const TIRE_NAV = [
  { to: '/', label: 'خانه' },
  { to: '/shop', label: 'محصولات' },
  { to: '/brands', label: 'برندها' },
  { to: '/cars', label: 'لاستیک خودرو' },
  { to: '/contact', label: 'تماس با ما' },
] as const;
