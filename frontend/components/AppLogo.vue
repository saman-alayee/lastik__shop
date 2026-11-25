<script setup lang="ts">
import {
  SITE_LOGO_FULL,
  SITE_LOGO_FULL_DARK,
  SITE_LOGO_MARK,
  SITE_LOGO_MARK_DARK,
  SITE_NAME,
} from '~/constants/site';

const props = withDefaults(
  defineProps<{
    size?: 'sm' | 'md' | 'lg';
    link?: boolean;
    /** When false with full=false, hide adjacent text (mark only). */
    showText?: boolean;
    /** Use light logo ink for dark backgrounds. */
    light?: boolean;
    /** Horizontal lockup (mark + wordmark + slogan). Default true. */
    full?: boolean;
  }>(),
  {
    size: 'md',
    link: true,
    showText: false,
    light: false,
    full: true,
  },
);

const fullSrc = computed(() => (props.light ? SITE_LOGO_FULL_DARK : SITE_LOGO_FULL));
const markSrc = computed(() => (props.light ? SITE_LOGO_MARK_DARK : SITE_LOGO_MARK));

const markClass = {
  sm: 'h-9 w-9',
  md: 'h-11 w-11',
  lg: 'h-12 w-12',
} as const;

const fullClass = {
  sm: 'h-10 w-auto max-w-[11rem]',
  md: 'h-12 w-auto max-w-[14rem]',
  lg: 'h-14 w-auto max-w-[17rem]',
} as const;

const textClass = {
  sm: 'text-sm',
  md: 'text-base',
  lg: 'text-lg',
} as const;
</script>

<template>
  <NuxtLink
    v-if="link"
    to="/"
    class="inline-flex items-center gap-2 shrink-0 relative z-10 cursor-pointer hover:opacity-90 transition-opacity"
    :aria-label="`صفحه اصلی ${SITE_NAME}`"
  >
    <img
      v-if="full"
      :src="fullSrc"
      :class="[fullClass[size], 'object-contain object-right']"
      :alt="SITE_NAME"
      width="320"
      height="110"
      decoding="async"
    />
    <template v-else>
      <img
        :src="markSrc"
        :class="[markClass[size], 'object-contain']"
        :alt="SITE_NAME"
        width="64"
        height="64"
        decoding="async"
      />
      <span
        v-if="showText"
        :class="[
          textClass[size],
          'font-black tracking-tight',
          light ? 'text-white' : 'text-slate-900',
        ]"
      >
        {{ SITE_NAME }}
      </span>
    </template>
  </NuxtLink>
  <div v-else class="inline-flex items-center gap-2 shrink-0">
    <img
      v-if="full"
      :src="fullSrc"
      :class="[fullClass[size], 'object-contain object-right']"
      :alt="SITE_NAME"
      width="320"
      height="110"
      decoding="async"
    />
    <template v-else>
      <img
        :src="markSrc"
        :class="[markClass[size], 'object-contain']"
        :alt="SITE_NAME"
        width="64"
        height="64"
        decoding="async"
      />
      <span
        v-if="showText"
        :class="[
          textClass[size],
          'font-black tracking-tight',
          light ? 'text-white' : 'text-slate-900',
        ]"
      >
        {{ SITE_NAME }}
      </span>
    </template>
  </div>
</template>
