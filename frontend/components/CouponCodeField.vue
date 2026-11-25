<script setup lang="ts">
const props = withDefaults(
  defineProps<{
    subtotal: number;
    phone?: string;
    variant?: 'default' | 'float' | 'ui';
  }>(),
  {
    variant: 'default',
  }
);

const { formatPrice } = useFormat();
const { code, applying, error, applied, apply, clear } = useCoupon();

async function submit() {
  await apply(props.subtotal, props.phone);
}
</script>

<template>
  <div>
    <div v-if="variant === 'ui'" class="coupon-ui">
      <AppTextField
        v-model="code"
        label="کد تخفیف"
        dir="ltr"
        placeholder="مثلاً WELCOME10"
        :disabled="applying"
      />
      <button type="button" class="btn-secondary coupon-ui__btn" :disabled="applying" @click="submit">
        {{ applying ? '...' : 'اعمال' }}
      </button>
    </div>

    <div v-else-if="variant === 'float'" class="coupon-float">
      <AppFloatField
        v-model="code"
        label="کد تخفیف"
        icon="lucide:ticket-percent"
        dir="ltr"
        :disabled="applying"
      />
      <button type="button" class="coupon-float__btn" :disabled="applying" @click="submit">
        {{ applying ? '...' : 'اعمال' }}
      </button>
    </div>

    <template v-else>
      <label class="field-label">کد تخفیف</label>
      <div class="flex gap-2">
        <input
          v-model="code"
          type="text"
          class="input-field"
          dir="ltr"
          placeholder="مثلاً WELCOME10"
          :disabled="applying"
          @keyup.enter="submit"
        />
        <button type="button" class="btn-secondary shrink-0 px-4 text-sm" :disabled="applying" @click="submit">
          {{ applying ? '...' : 'اعمال' }}
        </button>
      </div>
    </template>

    <p v-if="error" class="mt-2 text-xs leading-5 text-red-600">{{ error }}</p>
    <div v-else-if="applied" class="mt-2 flex items-center justify-between gap-2 text-xs text-green-700">
      <span>کد {{ applied.code }} اعمال شد؛ {{ formatPrice(applied.discountAmount) }} تخفیف</span>
      <button type="button" class="text-gray-500 underline" @click="clear">حذف</button>
    </div>
  </div>
</template>

<style scoped>
.coupon-ui {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 0.55rem;
  align-items: end;
}

.coupon-ui__btn {
  min-height: 2.85rem;
  padding-inline: 1rem;
  font-size: 0.85rem;
  font-weight: 800;
}

.coupon-float {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 0.55rem;
  align-items: start;
}

.coupon-float__btn {
  min-height: 3.55rem;
  padding: 0 1rem;
  border: 0;
  border-radius: var(--radius-md);
  background: rgb(var(--color-primary-700));
  color: rgb(var(--color-on-primary));
  font-size: 0.85rem;
  font-weight: 800;
}

.coupon-float__btn:disabled {
  opacity: 0.55;
}
</style>
