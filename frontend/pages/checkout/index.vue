<script setup lang="ts">
import type { Address } from '~/types';
import { normalizePhoneInput } from '~/utils/normalize';
import { splitCustomerName, validateCustomerName } from '~/utils/customerName';
import { SITE_NAME } from '~/constants/site';
import { TIPAX_COD_NOTICE, type ShippingMethod } from '~/constants/shipping';
import { useOrdersStore } from '~/stores/orders';

const route = useRoute();
const cartStore = useCartStore();
const ordersStore = useOrdersStore();
const authStore = useAuthStore();
const api = useApi();
const toast = useToast();
const { formatPrice, getProductImage, toPersianDigits } = useFormat();
const { shippingOptions, feeFor, loadShippingSettings } = useShippingSettings();
const manualAddress = useAddressFields();
const {
  street,
  plaque,
  unit,
  province,
  city,
  postalCode,
  cityOptions,
  errors: addressErrors,
  validate: validateAddress,
  payload: manualPayload,
  loadFromAddress,
} = manualAddress;

const form = reactive({
  customerName: '',
  customerPhone: '',
  notes: '',
  deliveryMethod: 'NATIONWIDE' as ShippingMethod,
});
const { applied, discountAmount, refresh } = useCoupon();

type CheckoutGateway = 'ZIBAL' | 'ZARINPAL';
const paymentGateways = [
  {
    id: 'ZIBAL' as const,
    label: 'زیبال',
    hint: 'پرداخت امن آنلاین',
    logo: '/images/payment/zibal.svg?v=official',
    enabled: true,
  },
  {
    id: 'ZARINPAL' as const,
    label: 'زرین‌پال',
    hint: 'به‌زودی فعال می‌شود',
    logo: '/images/payment/zarinpal.png?v=official2',
    enabled: false,
  },
] as const;
const selectedGateway = ref<CheckoutGateway>('ZIBAL');

const loading = ref(false);
const error = ref('');
const nameError = ref('');
const phoneError = ref('');
const addressesLoading = ref(false);
const showNotes = ref(false);

const displayDiscount = computed(() => discountAmount.value);
const deliveryFee = computed(() => feeFor(form.deliveryMethod));
const displayTotal = computed(() => Math.max(0, cartStore.totalPrice - displayDiscount.value) + deliveryFee.value);

function scrollToFirstError() {
  nextTick(() => {
    document.querySelector('[data-field-error="true"]')?.scrollIntoView({ behavior: 'smooth', block: 'center' });
  });
}

onMounted(async () => {
  void loadShippingSettings();
  if (route.query.payment === 'failed') {
    error.value = 'پرداخت انجام نشد. اگر مبلغی کم شده باشد به حساب برمی‌گردد. می‌توانید دوباره پرداخت کنید.';
  }

  authStore.init();
  if (!authStore.isLoggedIn) {
    await navigateTo(`/auth/login?redirect=${encodeURIComponent('/checkout')}`);
    return;
  }

  await cartStore.fetchCart();
  if (cartStore.isEmpty && route.query.payment !== 'failed') {
    await navigateTo('/cart');
    return;
  }

  await authStore.fetchProfile().catch(() => undefined);
  if (authStore.user) {
    form.customerName = authStore.fullName || '';
    form.customerPhone = authStore.user.phone;
  }
  await loadAddresses();
  await refresh(cartStore.totalPrice, form.customerPhone);
});

watch(
  () => cartStore.totalPrice,
  (subtotal) => {
    void refresh(subtotal, form.customerPhone);
  }
);

async function loadAddresses() {
  addressesLoading.value = true;
  try {
    const { data } = await api.get<Address[]>('/addresses');
    const saved = data.find((item) => item.isDefault) || data[0];
    if (saved) loadFromAddress(saved);
  } catch {
    // مشخصات را خود کاربر وارد می‌کند
  } finally {
    addressesLoading.value = false;
  }
}

async function submitOrder() {
  error.value = '';
  nameError.value = '';
  phoneError.value = '';

  const problems: string[] = [];
  const phone = normalizePhoneInput(form.customerPhone);
  form.customerPhone = phone;
  const nameProblem = validateCustomerName(form.customerName, phone);
  if (nameProblem) {
    nameError.value = nameProblem;
    problems.push(nameProblem);
  }
  if (!/^09\d{9}$/.test(phone)) {
    phoneError.value = phone
      ? `موبایل باید با ۰۹ شروع شود و ۱۱ رقم باشد؛ الان ${phone.length.toLocaleString('fa-IR')} رقم است`
      : 'شماره موبایل را وارد کنید';
    problems.push(phoneError.value);
  }

  if (!validateAddress()) {
    problems.push(
      ...[addressErrors.province, addressErrors.city, addressErrors.street, addressErrors.plaque, addressErrors.unit, addressErrors.postalCode].filter(
        (item): item is string => Boolean(item)
      )
    );
  }

  if (problems.length) {
    error.value = problems.join('\n');
    toast.error(problems[0]);
    scrollToFirstError();
    return;
  }

  loading.value = true;
  try {
    const customerName = form.customerName.replace(/\s+/g, ' ').trim();
    form.customerName = customerName;
    const { firstName, lastName } = splitCustomerName(customerName);
    if (firstName) {
      await authStore.updateProfile({ firstName, lastName: lastName || undefined }).catch(() => undefined);
    }

    const payload = {
      customerName,
      customerPhone: form.customerPhone.trim(),
      notes: form.notes.trim() || undefined,
      couponCode: applied.value?.code || undefined,
      deliveryMethod: form.deliveryMethod,
      ...manualPayload(),
    };

    if (selectedGateway.value !== 'ZIBAL') {
      error.value = 'این درگاه فعلاً فعال نیست. زیبال را انتخاب کنید.';
      toast.error(error.value);
      return;
    }

    const { data } = await api.post<{ orderNumber: string; paymentUrl?: string }>('/orders', {
      ...payload,
      paymentMethod: 'ZIBAL',
    });
    if (data.paymentUrl) {
      window.location.href = data.paymentUrl;
      return;
    }
    await cartStore.fetchCart();
    await ordersStore.fetchCount();
    navigateTo(`/orders/success?number=${data.orderNumber}`);
  } catch (e: unknown) {
    error.value = e instanceof Error ? e.message : 'خطا در ثبت سفارش';
    toast.error(error.value);
  } finally {
    loading.value = false;
  }
}

useHead({
  title: `ثبت سفارش - ${SITE_NAME}`,
  meta: [{ name: 'robots', content: 'noindex, nofollow' }],
});
</script>

<template>
  <div class="checkout ui-page">
    <div class="ui-frame checkout__wrap">
      <header class="checkout__head">
        <h1 class="checkout__title">ثبت سفارش</h1>
        <p class="ui-subtitle">فقط چند مورد را کامل کنید و پرداخت کنید</p>
      </header>

      <div
        v-if="route.query.payment === 'failed'"
        class="checkout__fail"
        role="alert"
      >
        <AppIcon name="lucide:circle-alert" size="md" class="checkout__fail-icon" />
        <p>
          {{ error || 'پرداخت انجام نشد. اگر مبلغی کم شده باشد برمی‌گردد؛ دوباره تلاش کنید.' }}
        </p>
      </div>

      <div class="ui-panel checkout__summary">
        <ul class="checkout__items">
          <li v-for="item in cartStore.items" :key="item.id" class="checkout__item">
            <NuxtLink :to="`/products/${item.slug}`" class="checkout__item-media">
              <img
                :src="getProductImage(item.image)"
                :alt="item.name"
                width="72"
                height="72"
                loading="lazy"
              />
            </NuxtLink>
            <div class="checkout__item-body">
              <NuxtLink :to="`/products/${item.slug}`" class="checkout__item-name">
                {{ item.name }}
              </NuxtLink>
              <div class="checkout__item-meta">
                <span class="checkout__item-qty">
                  {{
                    item.quantity === 2
                      ? '۱ جفت'
                      : item.quantity === 4
                        ? 'ست ۴ حلقه'
                        : item.quantity % 2 === 0
                          ? `${toPersianDigits(item.quantity / 2)} جفت`
                          : `${toPersianDigits(item.quantity)} حلقه`
                  }}
                </span>
              </div>
              <p class="checkout__item-subtotal">{{ formatPrice(item.subtotal) }}</p>
            </div>
          </li>
        </ul>

        <div class="checkout__summary-row">
          <span>{{ toPersianDigits(cartStore.totalItems) }} کالا</span>
          <strong>{{ formatPrice(cartStore.totalPrice) }}</strong>
        </div>
        <div v-if="displayDiscount" class="checkout__summary-row is-discount">
          <span>تخفیف</span>
          <strong>- {{ formatPrice(displayDiscount) }}</strong>
        </div>
        <div class="checkout__summary-row">
          <span>ارسال</span>
          <strong>
            <template v-if="form.deliveryMethod === 'NATIONWIDE' && !deliveryFee">پس‌کرایه</template>
            <template v-else>{{ formatPrice(deliveryFee) }}</template>
          </strong>
        </div>
        <p v-if="form.deliveryMethod === 'NATIONWIDE'" class="checkout__tipax-note">
          {{ TIPAX_COD_NOTICE }}
        </p>
        <CouponCodeField
          class="checkout__coupon"
          variant="ui"
          :subtotal="cartStore.totalPrice"
          :phone="form.customerPhone"
        />
        <div class="checkout__summary-row is-total">
          <span>قابل پرداخت (بدون هزینه ارسال)</span>
          <strong>{{ formatPrice(displayTotal) }}</strong>
        </div>
      </div>

      <form class="ui-panel checkout__form" @submit.prevent="submitOrder">
        <div class="checkout__fields">
          <AppTextField
            v-model="form.customerName"
            label="نام و نام خانوادگی"
            required
            autocomplete="name"
            placeholder="مثلاً زهرا محمدی"
            :invalid="Boolean(nameError)"
            :error="nameError"
          />
          <AppTextField
            v-model="form.customerPhone"
            label="موبایل"
            type="tel"
            required
            dir="ltr"
            autocomplete="tel"
            inputmode="tel"
            placeholder="0912xxxxxxx"
            :invalid="Boolean(phoneError)"
            :error="phoneError"
          />
        </div>

        <div class="checkout__block">
          <h2 class="checkout__block-title">آدرس تحویل</h2>
          <LoadingSpinner :show="addressesLoading" />
          <AddressFields
            v-model:street="street"
            v-model:plaque="plaque"
            v-model:unit="unit"
            v-model:province="province"
            v-model:city="city"
            v-model:postal-code="postalCode"
            :city-options="cityOptions"
            :errors="addressErrors"
            variant="ui"
          />
        </div>

        <div class="checkout__block">
          <h2 class="checkout__block-title">نحوه ارسال</h2>
          <label
            v-for="option in shippingOptions"
            :key="option.value"
            class="checkout__ship"
            :class="{ 'is-active': form.deliveryMethod === option.value }"
          >
            <input v-model="form.deliveryMethod" type="radio" :value="option.value" />
            <span class="checkout__ship-text">
              <strong>{{ option.label }}</strong>
              <small>{{ option.hint }}</small>
            </span>
            <span class="checkout__ship-fee">
              <template v-if="option.value === 'NATIONWIDE' && !option.fee">پس‌کرایه</template>
              <template v-else-if="option.fee">{{ formatPrice(option.fee) }}</template>
              <template v-else>رایگان</template>
            </span>
          </label>
          <div v-if="form.deliveryMethod === 'NATIONWIDE'" class="checkout__tipax-box">
            <AppIcon name="lucide:truck" size="sm" class="checkout__tipax-box-icon" />
            <div>
              <strong>تیپاکس · پس‌پرداخت</strong>
              <p>{{ TIPAX_COD_NOTICE }}</p>
            </div>
          </div>
        </div>

        <div class="checkout__block">
          <h2 class="checkout__block-title">درگاه پرداخت</h2>
          <div class="checkout__gateways" role="radiogroup" aria-label="انتخاب درگاه پرداخت">
            <label
              v-for="gateway in paymentGateways"
              :key="gateway.id"
              class="checkout__gateway"
              :class="{
                'is-active': selectedGateway === gateway.id,
                'is-disabled': !gateway.enabled,
              }"
            >
              <input
                v-model="selectedGateway"
                type="radio"
                name="payment-gateway"
                :value="gateway.id"
                :disabled="!gateway.enabled"
              />
              <img
                :src="gateway.logo"
                :alt="gateway.label"
                width="120"
                height="36"
                class="checkout__gateway-logo"
                decoding="async"
              />
              <span class="checkout__gateway-text">
                <strong>{{ gateway.label }}</strong>
                <small>{{ gateway.hint }}</small>
              </span>
              <span v-if="!gateway.enabled" class="checkout__gateway-badge">غیرفعال</span>
            </label>
          </div>
        </div>

        <div class="checkout__block">
          <button
            v-if="!showNotes && !form.notes"
            type="button"
            class="ui-link"
            @click="showNotes = true"
          >
            + افزودن توضیحات (اختیاری)
          </button>
          <AppTextField
            v-else
            v-model="form.notes"
            label="توضیحات (اختیاری)"
            multiline
            :rows="2"
            placeholder="مثلاً ساعت هماهنگی"
          />
        </div>

        <AppAlertBanner v-if="error && route.query.payment !== 'failed'" :message="error" />
      </form>
    </div>

    <div class="checkout__bar">
      <div class="ui-frame checkout__bar-inner">
        <div class="min-w-0">
          <p class="checkout__bar-label">قابل پرداخت</p>
          <p class="checkout__bar-total">{{ formatPrice(displayTotal) }}</p>
        </div>
        <button
          type="button"
          class="btn-primary checkout__pay"
          :disabled="loading || selectedGateway !== 'ZIBAL'"
          @click="submitOrder"
        >
          {{ loading ? 'در حال اتصال...' : 'پرداخت آنلاین' }}
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.checkout {
  padding-bottom: 6.5rem;
}

.checkout__wrap {
  max-width: 36rem;
  padding-block: 1.15rem 1.5rem;
}

.checkout__head {
  margin-bottom: 1rem;
}

.checkout__title {
  margin: 0;
  font-size: 1.35rem;
  font-weight: 900;
  color: rgb(var(--color-text));
}

.checkout__fail {
  display: flex;
  align-items: flex-start;
  gap: 0.65rem;
  margin-bottom: 0.9rem;
  padding: 0.85rem 0.95rem;
  border-radius: var(--radius-md);
  border: 1px solid #fecaca;
  background: #fff5f5;
  color: #7f1d1d;
  font-size: 0.82rem;
  line-height: 1.7;
}

.checkout__fail-icon {
  flex-shrink: 0;
  color: rgb(var(--color-danger));
  margin-top: 0.1rem;
}

.checkout__summary {
  margin-bottom: 0.85rem;
  display: grid;
  gap: 0.55rem;
}

.checkout__items {
  list-style: none;
  margin: 0 0 0.35rem;
  padding: 0 0 0.65rem;
  display: grid;
  gap: 0.75rem;
  border-bottom: 1px solid rgb(var(--color-border));
}

.checkout__item {
  display: flex;
  gap: 0.75rem;
  align-items: flex-start;
}

.checkout__item-media {
  flex-shrink: 0;
  width: 4.5rem;
  height: 4.5rem;
  overflow: hidden;
  border-radius: var(--radius-md);
  border: 1px solid rgb(var(--color-border));
  background: rgb(var(--color-surface-muted));
}

.checkout__item-media img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.checkout__item-body {
  min-width: 0;
  flex: 1;
  display: grid;
  gap: 0.3rem;
}

.checkout__item-name {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  font-size: 0.86rem;
  font-weight: 800;
  line-height: 1.5;
  color: rgb(var(--color-text));
  text-decoration: none;
}

.checkout__item-name:hover {
  color: rgb(var(--color-accent-600));
}

.checkout__item-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.4rem;
  font-size: 0.78rem;
  color: rgb(var(--color-text-muted));
}

.checkout__item-price {
  font-weight: 700;
  color: rgb(var(--color-text));
}

.checkout__item-subtotal {
  margin: 0;
  font-size: 0.84rem;
  font-weight: 900;
  color: rgb(var(--color-text));
}

.checkout__summary-row {
  display: flex;
  justify-content: space-between;
  gap: 0.75rem;
  font-size: 0.88rem;
  color: rgb(var(--color-text-muted));
}

.checkout__summary-row strong {
  font-weight: 800;
  color: rgb(var(--color-text));
}

.checkout__summary-row.is-discount,
.checkout__summary-row.is-discount strong {
  color: rgb(var(--color-success));
}

.checkout__tipax-note {
  margin: 0;
  padding: 0.65rem 0.75rem;
  border-radius: var(--radius-md);
  border: 1px solid #fde68a;
  background: #fffbeb;
  color: #92400e;
  font-size: 0.78rem;
  line-height: 1.7;
}

.checkout__tipax-box {
  display: flex;
  align-items: flex-start;
  gap: 0.65rem;
  margin-top: 0.75rem;
  padding: 0.85rem 0.9rem;
  border-radius: var(--radius-md);
  border: 1px solid #fde68a;
  background: #fffbeb;
  color: #78350f;
}

.checkout__tipax-box-icon {
  flex-shrink: 0;
  margin-top: 0.15rem;
  color: #d97706;
}

.checkout__tipax-box strong {
  display: block;
  font-size: 0.84rem;
  font-weight: 800;
  margin-bottom: 0.25rem;
}

.checkout__tipax-box p {
  margin: 0;
  font-size: 0.78rem;
  line-height: 1.7;
  color: #92400e;
}

.checkout__summary-row.is-total {
  margin-top: 0.15rem;
  padding-top: 0.65rem;
  border-top: 1px solid rgb(var(--color-border));
  font-size: 0.95rem;
  font-weight: 800;
  color: rgb(var(--color-text));
}

.checkout__coupon {
  padding-block: 0.35rem;
}

.checkout__form {
  display: grid;
  gap: 1.15rem;
}

.checkout__fields {
  display: grid;
  gap: 0.85rem;
}

.checkout__block {
  display: grid;
  gap: 0.65rem;
  padding-top: 0.25rem;
  border-top: 1px solid rgb(var(--color-border));
}

.checkout__block-title {
  margin: 0;
  font-size: 0.92rem;
  font-weight: 800;
  color: rgb(var(--color-text));
}

.checkout__ship {
  display: grid;
  grid-template-columns: auto 1fr auto;
  align-items: center;
  gap: 0.65rem;
  padding: 0.7rem 0.15rem;
  border-bottom: 1px solid rgb(var(--color-border));
  cursor: pointer;
}

.checkout__ship:last-of-type {
  border-bottom: 0;
}

.checkout__ship.is-active .checkout__ship-text strong {
  color: rgb(var(--color-accent-600));
}

.checkout__gateways {
  display: grid;
  gap: 0.65rem;
}

.checkout__gateway {
  position: relative;
  display: grid;
  grid-template-columns: auto 1fr auto;
  align-items: center;
  gap: 0.75rem;
  padding: 0.75rem 0.85rem;
  border: 1px solid rgb(var(--color-border));
  border-radius: var(--radius-md);
  background: rgb(var(--color-surface));
  cursor: pointer;
  transition:
    border-color 0.15s ease,
    box-shadow 0.15s ease,
    background-color 0.15s ease;
}

.checkout__gateway input {
  margin: 0;
}

.checkout__gateway.is-active {
  border-color: rgb(var(--color-accent-500));
  box-shadow: 0 0 0 3px rgba(var(--color-accent-500), 0.12);
  background: rgba(var(--color-accent-500), 0.04);
}

.checkout__gateway.is-disabled {
  opacity: 0.62;
  cursor: not-allowed;
  background: rgb(var(--color-surface-muted));
}

.checkout__gateway-logo {
  width: 7.5rem;
  height: 2.4rem;
  padding: 0.35rem 0.45rem;
  object-fit: contain;
  border-radius: 0.45rem;
  background: #fff;
  border: 1px solid rgba(148, 163, 184, 0.35);
}

.checkout__gateway-text {
  display: grid;
  gap: 0.1rem;
  min-width: 0;
}

.checkout__gateway-text strong {
  font-size: 0.88rem;
  font-weight: 800;
  color: rgb(var(--color-text));
}

.checkout__gateway-text small {
  font-size: 0.74rem;
  color: rgb(var(--color-text-muted));
}

.checkout__gateway-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 1.5rem;
  padding: 0.15rem 0.55rem;
  border-radius: 999px;
  background: #e2e8f0;
  color: #475569;
  font-size: 0.68rem;
  font-weight: 800;
}

.checkout__ship-text {
  display: grid;
  gap: 0.15rem;
  min-width: 0;
}

.checkout__ship-text strong {
  font-size: 0.88rem;
  font-weight: 800;
  color: rgb(var(--color-text));
}

.checkout__ship-text small {
  font-size: 0.72rem;
  line-height: 1.5;
  color: rgb(var(--color-text-muted));
}

.checkout__ship-fee {
  font-size: 0.8rem;
  font-weight: 800;
  color: rgb(var(--color-text));
  white-space: nowrap;
}

.checkout__bar {
  position: fixed;
  inset-inline: 0;
  bottom: 4rem;
  z-index: 55;
  border-top: 1px solid rgb(var(--color-border));
  background: rgb(var(--color-surface) / 0.97);
  backdrop-filter: blur(10px);
  box-shadow: var(--shadow-float);
  padding: 0.75rem 0 calc(env(safe-area-inset-bottom) + 0.75rem);
}

.checkout__bar-inner {
  max-width: 36rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.85rem;
}

.checkout__bar-label {
  margin: 0;
  font-size: 0.7rem;
  color: rgb(var(--color-text-muted));
}

.checkout__bar-total {
  margin: 0.1rem 0 0;
  font-size: 1rem;
  font-weight: 900;
  color: rgb(var(--color-text));
}

.checkout__pay {
  min-height: 2.9rem;
  padding-inline: 1.2rem;
  border-radius: var(--radius-md);
  font-size: 0.9rem;
  font-weight: 800;
}

@media (min-width: 768px) {
  .checkout {
    padding-bottom: 5.5rem;
  }

  .checkout__bar {
    bottom: 0;
  }

  .checkout__fields {
    grid-template-columns: 1fr 1fr;
  }
}
</style>
