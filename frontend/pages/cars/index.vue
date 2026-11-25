<script setup lang="ts">
import type { VehicleMake } from '~/types';
import { SITE_NAME } from '~/constants/site';

const api = useApi();
const makes = ref<VehicleMake[]>([]);
const loading = ref(true);

onMounted(async () => {
  loading.value = true;
  try {
    const { data } = await api.get<VehicleMake[]>('/vehicles/makes');
    makes.value = data ?? [];
  } catch {
    makes.value = [];
  } finally {
    loading.value = false;
  }
});

usePageSeo({
  title: `لاستیک خودرو | ${SITE_NAME}`,
  description: 'انتخاب برند و مدل خودرو برای یافتن سایز و لاستیک مناسب',
});
</script>

<template>
  <div class="mx-auto max-w-[1240px] px-4 py-6 md:py-8">
    <h1 class="section-title">لاستیک بر اساس خودرو</h1>
    <p class="mb-4 text-sm text-slate-500">مدل ماشین را انتخاب کنید تا سایز استاندارد و لاستیک مناسب را ببینید.</p>

    <TireSearchWidget class="mb-8" />

    <LoadingSpinner :show="loading" />

    <TireCarModelStrip v-if="!loading && makes.length" :makes="makes" title="مدل‌های پرفروش" />

    <EmptyState
      v-if="!loading && !makes.length"
      title="خودرویی ثبت نشده"
      description="از پنل مدیریت، برند و مدل خودرو را اضافه کنید."
    />
  </div>
</template>
