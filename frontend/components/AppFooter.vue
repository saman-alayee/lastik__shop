<script setup lang="ts">
import {
  CONTACT_PHONE,
  ENAMAD_HTML,
  SITE_TAGLINE,
  SOCIAL_LINKS,
  STORE_HOURS,
  STORE_MODE,
  TIRE_NAV,
} from '~/constants/site';

const isTireStore = STORE_MODE === 'tire';

const infoLinks = [
  { to: '/contact', label: 'تماس با ما' },
  { to: '/pages/terms', label: 'قوانین و مقررات' },
];

const shopLinks = isTireStore
  ? [
      { to: '/shop', label: 'فروشگاه لاستیک' },
      { to: '/brands', label: 'برندها' },
      { to: '/cars', label: 'جستجو بر اساس خودرو' },
      { to: '/shop?sort=price_asc', label: 'ارزان‌ترین‌ها' },
      { to: '/profile/orders', label: 'پیگیری سفارش' },
    ]
  : [
      { to: '/categories', label: 'دسته‌بندی‌ها' },
      { to: '/shop?sort=price_desc', label: 'گران‌ترین‌ها' },
      { to: '/search?discounted=1', label: 'پیشنهاد ویژه' },
      { to: '/profile/orders', label: 'پیگیری سفارش' },
    ];

const socialIcons = [
  {
    href: SOCIAL_LINKS.whatsapp,
    label: 'واتساپ',
    icon: 'shop:whatsapp' as string | null,
    image: null as string | null,
    className: 'footer-social__btn--whatsapp',
  },
  {
    href: SOCIAL_LINKS.telegram,
    label: 'تلگرام',
    icon: 'shop:telegram',
    image: null,
    className: 'footer-social__btn--telegram',
  },
  {
    href: SOCIAL_LINKS.bale,
    label: 'بله',
    icon: null,
    image: '/images/social/bale.png',
    className: 'footer-social__btn--bale',
  },
  {
    href: SOCIAL_LINKS.rubika,
    label: 'روبیکا',
    icon: null,
    image: '/images/social/rubika.svg',
    className: 'footer-social__btn--rubika',
  },
  {
    href: SOCIAL_LINKS.soroush,
    label: 'سروش',
    icon: null,
    image: '/images/social/soroush.svg',
    className: 'footer-social__btn--soroush',
  },
].filter((c) => c.href);

const channels: { href: string; label: string }[] = [];

</script>

<template>
  <footer class="mt-0 border-t border-slate-800 bg-slate-950 pb-24 text-slate-300 md:pb-0">
    <div class="max-w-store mx-auto px-4 py-10">
      <div class="grid grid-cols-1 gap-8 md:grid-cols-4">
        <div>
          <AppLogo size="md" full light :link="true" />
          <p class="mt-3 text-sm leading-relaxed text-slate-400">{{ SITE_TAGLINE }}</p>
          <p v-if="CONTACT_PHONE" class="mt-3 text-sm font-semibold text-white" dir="ltr">
            {{ CONTACT_PHONE }}
          </p>
          <div v-if="socialIcons.length" class="footer-social mt-5">
            <p class="footer-social__label">پشتیبانی</p>
            <div class="footer-social__row">
              <a
                v-for="item in socialIcons"
                :key="item.label"
                :href="item.href"
                target="_blank"
                rel="noopener noreferrer"
                class="footer-social__btn"
                :class="item.className"
                :aria-label="item.label"
                :title="item.label"
              >
                <span class="footer-social__icon" aria-hidden="true">
                  <img
                    v-if="item.image"
                    :src="item.image"
                    alt=""
                    width="22"
                    height="22"
                    class="footer-social__img"
                    decoding="async"
                  />
                  <AppIcon v-else-if="item.icon" :name="item.icon" size="md" />
                </span>
                <span class="footer-social__name">{{ item.label }}</span>
              </a>
            </div>
          </div>
        </div>
        <div>
          <h3 class="mb-3 text-sm font-bold text-white">فروشگاه</h3>
          <nav class="flex flex-col gap-2 text-sm">
            <NuxtLink v-for="link in shopLinks" :key="link.to" :to="link.to" class="hover:text-white">
              {{ link.label }}
            </NuxtLink>
          </nav>
        </div>
        <div>
          <h3 class="mb-3 text-sm font-bold text-white">اطلاعات</h3>
          <nav class="flex flex-col gap-2 text-sm">
            <NuxtLink
              v-for="link in (isTireStore ? [...TIRE_NAV.slice(0, 1), ...infoLinks] : infoLinks)"
              :key="link.to"
              :to="link.to"
              class="hover:text-white"
            >
              {{ link.label }}
            </NuxtLink>
          </nav>
        </div>
        <div>
          <h3 class="mb-3 text-sm font-bold text-white">پشتیبانی</h3>
          <p class="text-sm leading-relaxed text-slate-400">{{ STORE_HOURS }}</p>
          <nav v-if="channels.length" class="mt-3 flex flex-col gap-2 text-sm">
            <a
              v-for="channel in channels"
              :key="channel.href"
              :href="channel.href"
              target="_blank"
              rel="noopener noreferrer"
              class="hover:text-white"
            >
              {{ channel.label }}
            </a>
          </nav>
          <!-- Exact Enamad snippet from panel — official logo.aspx only, no extra attrs -->
          <div class="mt-5" v-html="ENAMAD_HTML" />
        </div>
      </div>
      <div class="mt-10 border-t border-slate-800 pt-6 text-center text-xs text-slate-500">
        <NuxtLink to="/pages/terms" class="hover:text-white">
          حقوق و قوانین
        </NuxtLink>
        <p class="mx-auto mt-3 max-w-xl leading-relaxed text-slate-500">
          کليه حقوق اين سايت متعلق به فروشگاه آنلاین لاستیک بازار می‌باشد.
        </p>
      </div>
    </div>
  </footer>
</template>

<style scoped>
.footer-social__label {
  margin: 0 0 0.65rem;
  font-size: 0.72rem;
  font-weight: 700;
  letter-spacing: 0.04em;
  color: #94a3b8;
}

.footer-social__row {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.footer-social__btn {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  min-height: 2.4rem;
  padding: 0.35rem 0.75rem 0.35rem 0.4rem;
  border-radius: 999px;
  border: 1px solid rgba(148, 163, 184, 0.22);
  background: rgba(15, 23, 42, 0.72);
  color: #e2e8f0;
  text-decoration: none;
  transition:
    transform 0.16s ease,
    border-color 0.16s ease,
    background-color 0.16s ease,
    box-shadow 0.16s ease;
}

.footer-social__btn:hover {
  transform: translateY(-1px);
  border-color: rgba(248, 250, 252, 0.28);
  background: rgba(30, 41, 59, 0.95);
  box-shadow: 0 10px 22px -16px rgba(0, 0, 0, 0.7);
}

.footer-social__icon {
  display: inline-grid;
  place-items: center;
  width: 1.85rem;
  height: 1.85rem;
  border-radius: 999px;
  color: #fff;
  flex-shrink: 0;
}

.footer-social__name {
  font-size: 0.78rem;
  font-weight: 700;
  padding-inline-end: 0.2rem;
}

.footer-social__btn--whatsapp .footer-social__icon {
  background: linear-gradient(145deg, #34d399, #16a34a);
}

.footer-social__btn--telegram .footer-social__icon {
  background: linear-gradient(145deg, #38bdf8, #0284c7);
}

.footer-social__btn--bale .footer-social__icon {
  background: #00b894;
  padding: 0;
  overflow: hidden;
}

.footer-social__btn--rubika .footer-social__icon {
  background: #7c3aed;
  padding: 0;
  overflow: hidden;
}

.footer-social__btn--soroush .footer-social__icon {
  background: #0ea5e9;
  padding: 0;
  overflow: hidden;
}

.footer-social__img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}
</style>
