<script setup lang="ts">
import type { AddressFieldErrors } from '~/composables/useAddressFields';
import { IRAN_PROVINCES } from '~/constants/iranLocations';
import { normalizeDigits } from '~/utils/normalize';

const props = withDefaults(
  defineProps<{
    errors?: AddressFieldErrors;
    streetLabel?: string;
    cityOptions?: string[];
    variant?: 'default' | 'float' | 'ui';
  }>(),
  {
    variant: 'default',
  }
);

const street = defineModel<string>('street', { default: '' });
const plaque = defineModel<string>('plaque', { default: '' });
const unit = defineModel<string>('unit', { default: '' });
const province = defineModel<string>('province', { default: 'تهران' });
const city = defineModel<string>('city', { default: 'تهران' });
const postalCode = defineModel<string>('postalCode', { default: '' });

const isFloat = computed(() => props.variant === 'float');
const isUi = computed(() => props.variant === 'ui');
const provinceOptions = IRAN_PROVINCES.map((item) => ({ value: item.name, label: item.name }));
const citySelectOptions = computed(() =>
  (props.cityOptions ?? []).map((name) => ({ value: name, label: name }))
);

function onPostalInput(event: Event) {
  const el = event.target as HTMLInputElement;
  postalCode.value = normalizeDigits(el.value).replace(/\D/g, '').slice(0, 10);
}

function onPostalModel(value: string) {
  postalCode.value = normalizeDigits(value).replace(/\D/g, '').slice(0, 10);
}
</script>

<template>
  <div class="space-y-4" :class="{ 'address-float': isFloat, 'address-ui': isUi }">
    <div class="grid grid-cols-2 gap-3 md:gap-4">
      <div>
        <label v-if="isUi" class="ui-label">استان</label>
        <label v-else-if="!isFloat" class="field-label">استان</label>
        <p v-else class="address-float__caption">استان</p>
        <AppSelect
          v-model="province"
          :options="provinceOptions"
          :variant="isUi || isFloat ? 'soft' : 'default'"
          :searchable="isUi || isFloat"
          search-placeholder="جستجوی استان..."
        />
        <AppFormError :message="errors?.province" />
      </div>
      <div>
        <label v-if="isUi" class="ui-label">شهر</label>
        <label v-else-if="!isFloat" class="field-label">شهر</label>
        <p v-else class="address-float__caption">شهر</p>
        <AppSelect
          v-model="city"
          :options="citySelectOptions"
          :variant="isUi || isFloat ? 'soft' : 'default'"
          :searchable="isUi || isFloat"
          search-placeholder="جستجوی شهر..."
        />
        <AppFormError :message="errors?.city" />
      </div>
    </div>

    <AppTextField
      v-if="isUi"
      v-model="street"
      :label="streetLabel || 'خیابان و محله'"
      multiline
      :rows="2"
      required
      placeholder="محله، خیابان، پلاک نزدیک"
      :invalid="Boolean(errors?.street)"
      :error="errors?.street"
    />
    <AppFloatField
      v-else-if="isFloat"
      v-model="street"
      :label="streetLabel || 'خیابان و محله'"
      icon="lucide:map-pin"
      multiline
      :rows="2"
      required
      :invalid="Boolean(errors?.street)"
      :error="errors?.street"
      placeholder=" "
    />
    <div v-else>
      <label class="field-label">{{ streetLabel || 'خیابان و محله' }}</label>
      <textarea
        v-model="street"
        required
        rows="2"
        class="input-field resize-none"
        :class="{ 'input-invalid': errors?.street }"
        placeholder="محله، خیابان"
      />
      <AppFormError :message="errors?.street" />
    </div>

    <div class="grid grid-cols-2 gap-3 md:gap-4">
      <AppTextField
        v-if="isUi"
        v-model="plaque"
        label="پلاک"
        required
        dir="ltr"
        inputmode="numeric"
        placeholder="۱۲"
        :invalid="Boolean(errors?.plaque)"
        :error="errors?.plaque"
      />
      <AppFloatField
        v-else-if="isFloat"
        v-model="plaque"
        label="پلاک"
        icon="lucide:hash"
        required
        dir="ltr"
        inputmode="numeric"
        :invalid="Boolean(errors?.plaque)"
        :error="errors?.plaque"
      />
      <div v-else>
        <label class="field-label">پلاک</label>
        <input
          v-model="plaque"
          type="text"
          required
          inputmode="numeric"
          class="input-field"
          :class="{ 'input-invalid': errors?.plaque }"
          placeholder="۱۲"
          dir="ltr"
        />
        <AppFormError :message="errors?.plaque" />
      </div>

      <AppTextField
        v-if="isUi"
        v-model="unit"
        label="واحد"
        required
        dir="ltr"
        placeholder="۳"
        :invalid="Boolean(errors?.unit)"
        :error="errors?.unit"
      />
      <AppFloatField
        v-else-if="isFloat"
        v-model="unit"
        label="واحد"
        icon="lucide:door-open"
        required
        dir="ltr"
        :invalid="Boolean(errors?.unit)"
        :error="errors?.unit"
      />
      <div v-else>
        <label class="field-label">واحد</label>
        <input
          v-model="unit"
          type="text"
          required
          class="input-field"
          :class="{ 'input-invalid': errors?.unit }"
          placeholder="۳"
          dir="ltr"
        />
        <AppFormError :message="errors?.unit" />
      </div>
    </div>

    <AppTextField
      v-if="isUi"
      :model-value="postalCode"
      label="کدپستی (اختیاری)"
      dir="ltr"
      inputmode="numeric"
      maxlength="10"
      placeholder="۱۰ رقم"
      :invalid="Boolean(errors?.postalCode)"
      :error="errors?.postalCode"
      hint="اختیاری؛ اگر وارد می‌کنید ۱۰ رقم بدون خط تیره."
      @update:model-value="onPostalModel"
    />
    <AppFloatField
      v-else-if="isFloat"
      :model-value="postalCode"
      label="کدپستی (اختیاری)"
      icon="lucide:mailbox"
      dir="ltr"
      inputmode="numeric"
      maxlength="10"
      :invalid="Boolean(errors?.postalCode)"
      :error="errors?.postalCode"
      hint="اختیاری؛ اگر وارد می‌کنید ۱۰ رقم بدون خط تیره."
      @update:model-value="postalCode = $event"
      @input="onPostalInput"
    />
    <div v-else>
      <label class="field-label">کدپستی <span class="font-normal text-gray-400">(اختیاری)</span></label>
      <input
        :value="postalCode"
        type="text"
        inputmode="numeric"
        maxlength="10"
        class="input-field"
        :class="{ 'input-invalid': errors?.postalCode }"
        placeholder="۱۰ رقم"
        dir="ltr"
        @input="onPostalInput"
      />
      <AppFormError :message="errors?.postalCode" />
      <p v-if="!errors?.postalCode" class="mt-1 text-[11px] text-gray-400">
        اختیاری؛ اگر وارد می‌کنید ۱۰ رقم بدون خط تیره (رقم فارسی هم قبول است).
      </p>
    </div>
  </div>
</template>

<style scoped>
.address-float__caption {
  margin: 0 0 0.4rem;
  font-size: 0.68rem;
  font-weight: 800;
  letter-spacing: 0.04em;
  color: rgb(var(--color-text-muted));
}
</style>
