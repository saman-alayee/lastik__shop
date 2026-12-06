<script setup lang="ts">
import type { Product } from '~/types';
import { SITE_NAME } from '~/constants/site';
import { TIPAX_COD_NOTICE } from '~/constants/shipping';

const cartStore = useCartStore();
const authStore = useAuthStore();
const api = useApi();
const { formatPrice, getProductImage, toPersianDigits } = useFormat();
const { nationwideHint, cartHoldMinutes, loadShippingSettings } = useShippingSettings();
const shippingHint = computed(() => nationwideHint.value || TIPAX_COD_NOTICE);
const { applied, discountAmount, payable, refresh } = useCoupon();

const suggestedProducts = ref<Product[]>([]);
const suggestionsLoading = ref(false);
const busyId = ref<string | null>(null);
const clearing = ref(false);
const actionError = ref('');

const pieceLabel = computed(() => {
  const count = cartStore.totalItems;
  if (count === 2) return '۱ جفت';
  if (count > 0 && count % 2 === 0) return `${toPersianDigits(count / 2)} جفت · ${toPersianDigits(count)} حلقه`;
  return count === 1 ? '۱ حلقه' : `${toPersianDigits(count)} حلقه`;
});

function pieceLabelForItem(count: number) {
  if (count === 2) return '۱ جفت';
  if (count === 4) return 'ست ۴ حلقه';
  if (count > 0 && count % 4 === 0) return `${toPersianDigits(count / 4)}× ست ۴ حلقه`;
  if (count > 0 && count % 2 === 0) return `${toPersianDigits(count / 2)} جفت`;
  return `${toPersianDigits(count)} حلقه`;
}

async function loadSuggestions() {
  if (cartStore.isEmpty) {
    suggestedProducts.value = [];
    return;
  }

  suggestionsLoading.value = true;
  try {
    const inCart = new Set(cartStore.items.map((item) => item.productId));
    const { data } = await api.get<{ products: Product[] }>('/products?limit=16&sort=newest');
    suggestedProducts.value = data.products.filter((product) => !inCart.has(product.id)).slice(0, 8);
  } catch {
    suggestedProducts.value = [];
  } finally {
    suggestionsLoading.value = false;
  }
}

async function changeQuantity(productId: string, quantity: number) {
  if (busyId.value) return;
  busyId.value = productId;
  actionError.value = '';
  try {
    // Tire packs only: never leave an odd/single quantity in the cart.
    if (quantity > 0 && quantity < 2) {
      await cartStore.removeItem(productId);
    } else if (quantity > 0 && quantity % 2 !== 0) {
      await cartStore.updateQuantity(productId, quantity + 1);
    } else {
      await cartStore.updateQuantity(productId, quantity);
    }
  } catch (e: unknown) {
    actionError.value = e instanceof Error ? e.message : 'تغییر تعداد انجام نشد';
  } finally {
    busyId.value = null;
  }
}

async function removeItem(productId: string) {
  if (busyId.value) return;
  busyId.value = productId;
  actionError.value = '';
  try {
    await cartStore.removeItem(productId);
  } catch (e: unknown) {
    actionError.value = e instanceof Error ? e.message : 'حذف کالا انجام نشد';
  } finally {
    busyId.value = null;
  }
}

function continueCheckout() {
  authStore.init();
  if (!authStore.isLoggedIn) {
    navigateTo(`/auth/login?redirect=${encodeURIComponent('/checkout')}`);
    return;
  }
  navigateTo('/checkout');
}

async function clearCart() {
  if (clearing.value || cartStore.isEmpty) return;
  clearing.value = true;
  actionError.value = '';
  try {
    await cartStore.clearCart();
  } catch (e: unknown) {
    actionError.value = e instanceof Error ? e.message : 'خالی کردن سبد انجام نشد';
  } finally {
    clearing.value = false;
  }
}

onMounted(async () => {
  await Promise.all([cartStore.fetchCart(), loadShippingSettings()]);
  await refresh(cartStore.totalPrice);
  await loadSuggestions();
});

watch(
  () => cartStore.totalPrice,
  (subtotal) => {
    void refresh(subtotal);
  }
);

watch(
  () => cartStore.items.map((item) => item.productId).join(','),
  loadSuggestions,
);

useHead({
  title: `سبد خرید - ${SITE_NAME}`,
  meta: [{ name: 'robots', content: 'noindex, nofollow' }],
});
</script>

<template>
  <div class="cart-page ui-page pb-36 md:pb-12">
    <div class="ui-frame py-6 md:py-10">
      <header class="ui-head mb-6">
        <div>
          <p class="cart-page__eyebrow">{{ SITE_NAME }}</p>
          <h1 class="ui-title cart-page__title">سبد خرید</h1>
          <p v-if="!cartStore.loading && !cartStore.isEmpty" class="ui-subtitle">
            {{ pieceLabel }} برای تسویه آماده است
          </p>
        </div>
        <button
          v-if="!cartStore.loading && cartStore.items.length > 1"
          type="button"
          class="ui-link cart-page__clear"
          :disabled="clearing"
          @click="clearCart"
        >
          حذف همه
        </button>
      </header>

      <LoadingSpinner :show="cartStore.loading && cartStore.isEmpty" />
      <AppAlertBanner v-if="actionError" :message="actionError" class="mb-4" />

      <div v-if="!cartStore.isEmpty" class="cart-layout">
        <TransitionGroup name="cart-piece" tag="div" class="ui-panel ui-panel--flush cart-list">
          <article
            v-for="item in cartStore.items"
            :key="item.id"
            class="cart-item"
            :class="{ 'is-busy': busyId === item.productId }"
          >
            <NuxtLink :to="`/products/${item.slug}`" class="cart-item__media">
              <img
                :src="getProductImage(item.image)"
                :alt="item.name"
                width="126"
                height="168"
                loading="lazy"
              />
            </NuxtLink>

            <div class="cart-item__body">
              <div class="cart-item__top">
                <NuxtLink :to="`/products/${item.slug}`" class="cart-item__name">
                  {{ item.name }}
                </NuxtLink>
                <button
                  type="button"
                  class="cart-item__remove"
                  :aria-label="`حذف ${item.name}`"
                  :disabled="busyId === item.productId"
                  @click="removeItem(item.productId)"
                >
                  <AppIcon name="lucide:trash-2" size="sm" />
                  حذف
                </button>
              </div>

              <div class="cart-item__price-row">
                <span class="cart-item__price">{{ pieceLabelForItem(item.quantity) }}</span>
              </div>

              <div class="cart-item__actions">
                <div class="cart-qty" role="group" :aria-label="`تعداد ${item.name}`">
                  <button
                    type="button"
                    class="cart-qty__btn"
                    :disabled="busyId === item.productId"
                    aria-label="کم کردن تعداد (جفت)"
                    @click="
                      item.quantity <= 2
                        ? removeItem(item.productId)
                        : changeQuantity(item.productId, item.quantity - 2)
                    "
                  >
                    <AppIcon name="lucide:minus" size="sm" />
                  </button>
                  <span class="cart-qty__value">{{ toPersianDigits(item.quantity) }}</span>
                  <button
                    type="button"
                    class="cart-qty__btn"
                    :disabled="busyId === item.productId || item.quantity + 2 > item.stock"
                    aria-label="زیاد کردن تعداد (جفت)"
                    @click="changeQuantity(item.productId, item.quantity + 2)"
                  >
                    <AppIcon name="lucide:plus" size="sm" />
                  </button>
                </div>
                <p class="cart-item__subtotal">{{ formatPrice(item.subtotal) }}</p>
              </div>
            </div>
          </article>
        </TransitionGroup>

        <aside class="ui-panel cart-summary lg:sticky lg:top-24">
          <h2 class="ui-title ui-title--accent">خلاصه سفارش</h2>
          <dl class="cart-summary__rows">
            <div class="cart-summary__row">
              <dt>تعداد</dt>
              <dd>{{ pieceLabel }}</dd>
            </div>
            <div v-if="discountAmount" class="cart-summary__row is-discount">
              <dt>تخفیف {{ applied?.code }}</dt>
              <dd>- {{ formatPrice(discountAmount) }}</dd>
            </div>
            <div class="cart-summary__row is-total">
              <dt>مبلغ قابل پرداخت</dt>
              <dd>{{ formatPrice(payable(cartStore.totalPrice)) }}</dd>
            </div>
          </dl>

          <div class="cart-summary__coupon">
            <CouponCodeField :subtotal="cartStore.totalPrice" />
          </div>

          <p class="cart-summary__label">هزینه ارسال</p>
          <p class="ui-subtitle">{{ shippingHint }}</p>
          <p class="ui-subtitle mt-2">
            سبد خرید {{ toPersianDigits(cartHoldMinutes) }} دقیقه نگه داشته می‌شود.
          </p>

          <button type="button" class="btn-primary btn-action mt-5 hidden w-full lg:inline-flex" @click="continueCheckout">
            ادامه و ثبت سفارش
          </button>
          <NuxtLink to="/shop" class="btn-secondary btn-action mt-3 hidden w-full lg:inline-flex">
            ادامه خرید
          </NuxtLink>
        </aside>
      </div>

      <EmptyCatalogScene
        v-else-if="!cartStore.loading"
        variant="cart"
        class="ui-card"
      >
        <NuxtLink to="/shop" class="btn-primary btn-action px-8">
          رفتن به فروشگاه
        </NuxtLink>
      </EmptyCatalogScene>
    </div>

    <section v-if="!cartStore.isEmpty && (suggestedProducts.length || suggestionsLoading)" class="cart-suggest">
      <div class="ui-frame">
        <HomeSection title="پیشنهاد مکمل" to="/shop" link-label="فروشگاه" />
      </div>
      <ProductCardList :products="suggestedProducts" layout="strip" />
    </section>

    <div v-if="!cartStore.isEmpty" class="cart-mobile-bar lg:hidden">
      <div class="cart-mobile-bar__inner">
        <div class="min-w-0">
          <p class="cart-mobile-bar__label">قابل پرداخت</p>
          <p class="cart-mobile-bar__total">{{ formatPrice(payable(cartStore.totalPrice)) }}</p>
        </div>
        <button type="button" class="btn-primary cart-mobile-bar__pay" @click="continueCheckout">
          ادامه و ثبت سفارش
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.cart-page__eyebrow {
  margin: 0;
  font-size: 0.72rem;
  font-weight: 800;
  letter-spacing: 0.08em;
  color: rgb(var(--color-text-muted));
}

.cart-page__title {
  margin-top: 0.2rem;
  font-size: 1.35rem;
  font-weight: 900;
}

.cart-page__clear:disabled {
  opacity: 0.45;
}

.cart-layout {
  display: grid;
  gap: 1rem;
  align-items: start;
}

.cart-list {
  background: rgb(var(--color-surface));
}

.cart-item {
  display: flex;
  gap: 0.85rem;
  padding: 0.95rem;
  border-bottom: 1px solid rgb(var(--color-border));
  transition: opacity 0.15s ease;
}

.cart-item:last-child {
  border-bottom: 0;
}

.cart-item.is-busy {
  opacity: 0.55;
}

.cart-item__media {
  flex-shrink: 0;
  width: 5.75rem;
  height: 7.5rem;
  overflow: hidden;
  border-radius: var(--radius-md);
  border: 1px solid rgb(var(--color-border));
  background: rgb(var(--color-surface-muted));
}

.cart-item__media img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.cart-item__body {
  display: flex;
  min-width: 0;
  flex: 1;
  flex-direction: column;
}

.cart-item__top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 0.5rem;
}

.cart-item__name {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  font-size: 0.9rem;
  font-weight: 800;
  line-height: 1.55;
  color: rgb(var(--color-text));
  text-decoration: none;
}

.cart-item__name:hover {
  color: rgb(var(--color-accent-600));
}

.cart-item__remove {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  flex-shrink: 0;
  border: 0;
  border-radius: 999px;
  padding: 0.3rem 0.55rem;
  background: transparent;
  color: rgb(var(--color-danger));
  font-size: 0.72rem;
  font-weight: 700;
}

.cart-item__remove:hover {
  background: rgb(var(--color-accent-500) / 0.08);
}

.cart-item__remove:disabled {
  opacity: 0.45;
}

.cart-item__price-row {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 0.45rem;
  margin-top: 0.45rem;
}

.cart-item__price {
  font-size: 0.88rem;
  font-weight: 800;
  color: rgb(var(--color-text));
}

.cart-item__old {
  font-size: 0.74rem;
  color: rgb(var(--color-text-muted));
  text-decoration: line-through;
}

.cart-item__actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  margin-top: auto;
  padding-top: 0.75rem;
}

.cart-qty {
  display: inline-flex;
  align-items: center;
  border: 1px solid rgb(var(--color-border));
  border-radius: 999px;
  background: rgb(var(--color-surface-muted));
}

.cart-qty__btn {
  display: grid;
  place-items: center;
  width: 2.4rem;
  height: 2.4rem;
  border: 0;
  border-radius: 999px;
  background: transparent;
  color: rgb(var(--color-text));
}

.cart-qty__btn:hover:not(:disabled) {
  background: rgb(var(--color-surface));
}

.cart-qty__btn:disabled {
  opacity: 0.35;
}

.cart-qty__value {
  width: 1.5rem;
  text-align: center;
  font-size: 0.86rem;
  font-weight: 800;
  color: rgb(var(--color-text));
}

.cart-item__subtotal {
  margin: 0;
  font-size: 0.9rem;
  font-weight: 900;
  color: rgb(var(--color-text));
}

.cart-summary__rows {
  margin: 1rem 0 0;
  display: grid;
  gap: 0.7rem;
}

.cart-summary__row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  font-size: 0.86rem;
  color: rgb(var(--color-text-muted));
}

.cart-summary__row dd {
  margin: 0;
  font-weight: 700;
  color: rgb(var(--color-text));
}

.cart-summary__row.is-discount,
.cart-summary__row.is-discount dd {
  color: rgb(var(--color-success));
}

.cart-summary__row.is-total {
  margin-top: 0.15rem;
  padding-top: 0.75rem;
  border-top: 1px solid rgb(var(--color-border));
  font-size: 0.95rem;
  font-weight: 800;
  color: rgb(var(--color-text));
}

.cart-summary__row.is-total dd {
  font-weight: 900;
}

.cart-summary__coupon {
  margin-top: 1rem;
  padding-top: 0.9rem;
  border-top: 1px dashed rgb(var(--color-border));
}

.cart-summary__label {
  margin: 1rem 0 0.25rem;
  font-size: 0.86rem;
  font-weight: 800;
  color: rgb(var(--color-text));
}

.cart-suggest {
  margin-top: 1.5rem;
  padding: 1.5rem 0;
  border-top: 1px solid rgb(var(--color-border));
  background: rgb(var(--color-surface));
}

.cart-mobile-bar {
  position: fixed;
  inset-inline: 0;
  bottom: 4rem;
  z-index: 40;
  border-top: 1px solid rgb(var(--color-border));
  background: rgb(var(--color-surface) / 0.96);
  backdrop-filter: blur(10px);
  box-shadow: var(--shadow-float);
  padding: 0.75rem 1rem calc(env(safe-area-inset-bottom) + 0.75rem);
}

.cart-mobile-bar__inner {
  max-width: var(--frame-max);
  margin: 0 auto;
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.cart-mobile-bar__label {
  margin: 0;
  font-size: 0.7rem;
  color: rgb(var(--color-text-muted));
}

.cart-mobile-bar__total {
  margin: 0.1rem 0 0;
  font-size: 0.92rem;
  font-weight: 900;
  color: rgb(var(--color-text));
}

.cart-mobile-bar__pay {
  flex: 1;
  min-height: 3rem;
  border-radius: var(--radius-md);
  font-size: 0.88rem;
  font-weight: 800;
}

.cart-piece-leave-active {
  transition: opacity 0.22s ease, transform 0.22s ease;
}

.cart-piece-leave-to {
  opacity: 0;
  transform: translateX(-16px);
}

@media (min-width: 640px) {
  .cart-item {
    gap: 1rem;
    padding: 1.05rem 1.15rem;
  }

  .cart-item__media {
    width: 7.5rem;
    height: 9.75rem;
  }

  .cart-item__name {
    font-size: 0.98rem;
  }
}

@media (min-width: 1024px) {
  .cart-layout {
    grid-template-columns: minmax(0, 1fr) 20rem;
    gap: 1.15rem;
  }
}
</style>
