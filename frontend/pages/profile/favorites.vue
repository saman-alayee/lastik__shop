<script setup lang="ts">
import type { Pagination, Product } from '~/types';
import { SITE_NAME } from '~/constants/site';

definePageMeta({ layout: 'profile' });

const api = useApi();
const route = useRoute();
const router = useRouter();
const { fetchFavorites } = useFavorites();

const PAGE_SIZE = 24;
const products = ref<Product[]>([]);
const pagination = ref<Pagination | null>(null);
const loading = ref(true);
const currentPage = ref(1);

async function loadPage() {
  loading.value = true;
  try {
    const routePage = Number(route.query.page);
    currentPage.value = Number.isFinite(routePage) && routePage > 1 ? Math.floor(routePage) : 1;
    try {
      const { data } = await api.get<{ products: Product[]; pagination: Pagination }>(
        `/favorites?page=${currentPage.value}&limit=${PAGE_SIZE}`
      );
      products.value = data?.products ?? [];
      pagination.value = data?.pagination ?? null;
      if (pagination.value?.page) currentPage.value = pagination.value.page;
    } catch {
      // Guest / fallback: local favorites list with client-side paging.
      const all = await fetchFavorites();
      const totalPages = Math.max(1, Math.ceil(all.length / PAGE_SIZE));
      const safePage = Math.min(Math.max(currentPage.value, 1), totalPages);
      const start = (safePage - 1) * PAGE_SIZE;
      products.value = all.slice(start, start + PAGE_SIZE);
      pagination.value = {
        page: safePage,
        limit: PAGE_SIZE,
        total: all.length,
        totalPages,
      };
      currentPage.value = safePage;
    }
  } finally {
    loading.value = false;
  }
}

function goToPage(page: number) {
  if (page === currentPage.value) return;
  currentPage.value = page;
  void router.replace({
    path: '/profile/favorites',
    query: page > 1 ? { page: String(page) } : {},
  });
  if (import.meta.client) window.scrollTo({ top: 0, behavior: 'smooth' });
}

watch(
  () => route.query.page,
  () => {
    void loadPage();
  }
);

onMounted(loadPage);

useHead({ title: `علاقه‌مندی‌ها - ${SITE_NAME}` });
</script>

<template>
  <div class="fav-page">
    <ProfilePageHeader title="علاقه‌مندی‌ها" subtitle="محصولات منتخب شما" back-to="/profile" />

    <div class="ui-panel">
      <LoadingSpinner :show="loading" />

      <ProductCardList v-if="!loading && products.length" :products="products" />

      <AppPagination
        v-if="!loading"
        :pagination="pagination"
        @update:page="goToPage"
      />

      <EmptyCatalogScene v-if="!loading && !products.length" variant="favorites" class="!py-8">
        <NuxtLink to="/shop" class="btn-primary btn-action text-sm px-6">رفتن به فروشگاه</NuxtLink>
      </EmptyCatalogScene>
    </div>
  </div>
</template>
