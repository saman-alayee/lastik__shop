<script setup lang="ts">
import type { Pagination, VehicleMake, VehicleModel } from '~/types';
import { SITE_NAME } from '~/constants/site';

const api = useApi();
const route = useRoute();
const router = useRouter();

const PAGE_SIZE = 24;
const makes = ref<VehicleMake[]>([]);
const models = ref<Array<VehicleModel & { make?: { name: string; slug: string; logo?: string | null } }>>([]);
const pagination = ref<Pagination | null>(null);
const loading = ref(true);
const modelsLoading = ref(false);
const currentPage = ref(1);
const makeFilter = ref('');

async function loadMakes() {
  try {
    const { data } = await api.get<VehicleMake[]>('/vehicles/makes');
    makes.value = data ?? [];
  } catch {
    makes.value = [];
  }
}

async function loadModels() {
  modelsLoading.value = true;
  try {
    const params = new URLSearchParams({
      page: String(currentPage.value),
      limit: String(PAGE_SIZE),
    });
    if (makeFilter.value) params.set('make', makeFilter.value);
    const { data } = await api.get<{
      models: Array<VehicleModel & { make?: { name: string; slug: string; logo?: string | null } }>;
      pagination: Pagination;
    }>(`/vehicles/models?${params}`);
    models.value = data?.models ?? [];
    pagination.value = data?.pagination ?? null;
    if (pagination.value?.page) currentPage.value = pagination.value.page;
  } catch {
    models.value = [];
    pagination.value = null;
  } finally {
    modelsLoading.value = false;
  }
}

async function loadPage() {
  loading.value = true;
  try {
    const routePage = Number(route.query.page);
    currentPage.value = Number.isFinite(routePage) && routePage > 1 ? Math.floor(routePage) : 1;
    makeFilter.value = typeof route.query.make === 'string' ? route.query.make : '';
    await Promise.all([loadMakes(), loadModels()]);
  } finally {
    loading.value = false;
  }
}

function goToPage(page: number) {
  if (page === currentPage.value) return;
  currentPage.value = page;
  void router.replace({
    path: '/cars',
    query: {
      ...(makeFilter.value ? { make: makeFilter.value } : {}),
      ...(page > 1 ? { page: String(page) } : {}),
    },
  });
  if (import.meta.client) window.scrollTo({ top: 0, behavior: 'smooth' });
}

function setMakeFilter(slug: string) {
  makeFilter.value = slug;
  currentPage.value = 1;
  void router.replace({
    path: '/cars',
    query: {
      ...(slug ? { make: slug } : {}),
    },
  });
}

watch(
  () => [route.query.page, route.query.make],
  () => {
    void loadPage();
  }
);

onMounted(loadPage);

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

    <section v-if="!loading" class="mt-8">
      <div class="mb-4 flex flex-wrap items-center justify-between gap-3">
        <h2 class="text-lg font-black text-slate-900">همه مدل‌ها</h2>
        <div class="flex flex-wrap gap-2">
          <button
            type="button"
            class="rounded-full border px-3 py-1 text-xs font-semibold transition"
            :class="!makeFilter ? 'border-primary-600 bg-primary-50 text-primary-700' : 'border-slate-200 bg-white text-slate-600'"
            @click="setMakeFilter('')"
          >
            همه برندها
          </button>
          <button
            v-for="make in makes"
            :key="make.id"
            type="button"
            class="rounded-full border px-3 py-1 text-xs font-semibold transition"
            :class="makeFilter === make.slug ? 'border-primary-600 bg-primary-50 text-primary-700' : 'border-slate-200 bg-white text-slate-600'"
            @click="setMakeFilter(make.slug)"
          >
            {{ make.name }}
          </button>
        </div>
      </div>

      <LoadingSpinner :show="modelsLoading" />

      <div
        v-if="!modelsLoading && models.length"
        class="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6"
      >
        <NuxtLink
          v-for="model in models"
          :key="model.id"
          :to="`/cars/${model.make?.slug || makeFilter}/${model.slug}`"
          class="group overflow-hidden rounded-2xl border border-slate-200 bg-white transition hover:border-primary-300 hover:shadow-sm"
        >
          <div class="aspect-[4/3] bg-slate-50 p-3">
            <img
              v-if="model.image || model.make?.logo"
              :src="model.image || model.make?.logo || ''"
              :alt="model.name"
              class="h-full w-full object-contain"
              loading="lazy"
            />
          </div>
          <div class="border-t border-slate-100 px-3 py-2">
            <p class="truncate text-sm font-bold text-slate-900">{{ model.name }}</p>
            <p class="truncate text-xs text-slate-500">{{ model.make?.name }}</p>
          </div>
        </NuxtLink>
      </div>

      <AppPagination
        v-if="!modelsLoading"
        :pagination="pagination"
        @update:page="goToPage"
      />

      <EmptyState
        v-if="!modelsLoading && !models.length"
        title="مدلی یافت نشد"
        description="برند دیگری را انتخاب کنید."
      />
    </section>

    <EmptyState
      v-if="!loading && !makes.length"
      title="خودرویی ثبت نشده"
      description="از پنل مدیریت، برند و مدل خودرو را اضافه کنید."
    />
  </div>
</template>
