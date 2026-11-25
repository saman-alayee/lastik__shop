<script setup lang="ts">
withDefaults(
  defineProps<{
    modelValue?: string;
    label?: string;
    type?: string;
    placeholder?: string;
    required?: boolean;
    disabled?: boolean;
    invalid?: boolean;
    hint?: string;
    error?: string;
    dir?: 'rtl' | 'ltr' | 'auto';
    autocomplete?: string;
    inputmode?: string;
    maxlength?: number | string;
    rows?: number;
    multiline?: boolean;
  }>(),
  {
    modelValue: '',
    type: 'text',
    placeholder: '',
    required: false,
    disabled: false,
    invalid: false,
    dir: 'rtl',
    multiline: false,
    rows: 3,
  }
);

const emit = defineEmits<{
  'update:modelValue': [value: string];
  input: [event: Event];
}>();

const fieldId = `ui-field-${Math.random().toString(36).slice(2, 9)}`;

function onInput(event: Event) {
  const el = event.target as HTMLInputElement | HTMLTextAreaElement;
  emit('update:modelValue', el.value);
  emit('input', event);
}
</script>

<template>
  <div
    class="ui-input-wrap"
    :data-field-error="invalid || error ? 'true' : undefined"
  >
    <label v-if="label" :for="fieldId" class="ui-label">
      {{ label }}
      <span v-if="required" class="text-red-500">*</span>
    </label>

    <textarea
      v-if="multiline"
      :id="fieldId"
      :value="modelValue"
      class="ui-input"
      :class="{ 'is-invalid': invalid || Boolean(error) }"
      :rows="rows"
      :required="required"
      :disabled="disabled"
      :placeholder="placeholder"
      :dir="dir"
      :autocomplete="autocomplete"
      @input="onInput"
    />
    <input
      v-else
      :id="fieldId"
      :value="modelValue"
      class="ui-input"
      :class="{ 'is-invalid': invalid || Boolean(error) }"
      :type="type"
      :required="required"
      :disabled="disabled"
      :placeholder="placeholder"
      :dir="dir"
      :autocomplete="autocomplete"
      :inputmode="inputmode as any"
      :maxlength="maxlength as any"
      @input="onInput"
    />

    <AppFormError v-if="error" :message="error" />
    <p v-else-if="hint" class="ui-input-hint">{{ hint }}</p>
  </div>
</template>
