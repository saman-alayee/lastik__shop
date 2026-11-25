<script setup lang="ts">
const props = withDefaults(
  defineProps<{
    modelValue?: string;
    label: string;
    type?: string;
    placeholder?: string;
    required?: boolean;
    disabled?: boolean;
    invalid?: boolean;
    hint?: string;
    error?: string;
    icon?: string;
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
    placeholder: ' ',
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

const focused = ref(false);
const fieldId = `float-${Math.random().toString(36).slice(2, 9)}`;

const hasValue = computed(() => String(props.modelValue ?? '').length > 0);
const floated = computed(() => focused.value || hasValue.value || Boolean(props.placeholder && props.placeholder !== ' '));

function onInput(event: Event) {
  const el = event.target as HTMLInputElement | HTMLTextAreaElement;
  emit('update:modelValue', el.value);
  emit('input', event);
}
</script>

<template>
  <div
    class="float-field"
    :class="{
      'is-focused': focused,
      'is-invalid': invalid || Boolean(error),
      'is-disabled': disabled,
      'has-icon': Boolean(icon),
      'is-multiline': multiline,
    }"
    :data-field-error="invalid || error ? 'true' : undefined"
  >
    <div class="float-field__shell">
      <span v-if="icon" class="float-field__icon" aria-hidden="true">
        <AppIcon :name="icon" size="sm" />
      </span>
      <div class="float-field__body">
        <label :for="fieldId" class="float-field__label" :class="{ 'is-float': floated }">
          {{ label }}
          <span v-if="required" class="float-field__req">*</span>
        </label>
        <textarea
          v-if="multiline"
          :id="fieldId"
          :value="modelValue"
          class="float-field__control"
          :rows="rows"
          :required="required"
          :disabled="disabled"
          :placeholder="placeholder"
          :dir="dir"
          :autocomplete="autocomplete"
          @focus="focused = true"
          @blur="focused = false"
          @input="onInput"
        />
        <input
          v-else
          :id="fieldId"
          :value="modelValue"
          class="float-field__control"
          :type="type"
          :required="required"
          :disabled="disabled"
          :placeholder="placeholder"
          :dir="dir"
          :autocomplete="autocomplete"
          :inputmode="inputmode as any"
          :maxlength="maxlength as any"
          @focus="focused = true"
          @blur="focused = false"
          @input="onInput"
        />
      </div>
    </div>
    <AppFormError v-if="error" :message="error" />
    <p v-else-if="hint" class="float-field__hint">{{ hint }}</p>
  </div>
</template>

<style scoped>
.float-field {
  min-width: 0;
}

.float-field__shell {
  position: relative;
  display: flex;
  align-items: stretch;
  gap: 0.55rem;
  min-height: 3.55rem;
  padding: 0.55rem 0.9rem 0.45rem;
  border-radius: var(--radius-md);
  border: 1.5px solid rgb(var(--color-border));
  background: rgb(var(--color-surface-muted));
  transition:
    border-color 0.18s ease,
    background-color 0.18s ease,
    box-shadow 0.18s ease;
}

.float-field.is-multiline .float-field__shell {
  min-height: 6.5rem;
  align-items: flex-start;
}

.float-field.is-focused .float-field__shell {
  border-color: rgb(var(--color-primary-600));
  background: rgb(var(--color-surface));
  box-shadow: 0 0 0 4px rgb(var(--color-accent-500) / 0.12);
}

.float-field.is-invalid .float-field__shell {
  border-color: rgb(var(--color-danger));
  background: #fff7f7;
  box-shadow: 0 0 0 4px rgb(var(--color-danger) / 0.1);
}

.float-field.is-disabled .float-field__shell {
  opacity: 0.55;
}

.float-field__icon {
  display: grid;
  place-items: center;
  width: 1.65rem;
  color: rgb(var(--color-text-muted));
  padding-top: 0.55rem;
}

.float-field.is-focused .float-field__icon {
  color: rgb(var(--color-text));
}

.float-field__body {
  position: relative;
  flex: 1;
  min-width: 0;
  padding-top: 0.85rem;
}

.float-field__label {
  position: absolute;
  inset-inline-start: 0;
  top: 50%;
  transform: translateY(-50%);
  font-size: 0.92rem;
  font-weight: 600;
  color: rgb(var(--color-text-muted));
  pointer-events: none;
  transition:
    top 0.16s ease,
    transform 0.16s ease,
    font-size 0.16s ease,
    color 0.16s ease;
}

.float-field__label.is-float {
  top: 0.1rem;
  transform: none;
  font-size: 0.68rem;
  font-weight: 800;
  letter-spacing: 0.04em;
  color: rgb(var(--color-text-muted));
}

.float-field.is-focused .float-field__label.is-float {
  color: rgb(var(--color-text));
}

.float-field__req {
  color: rgb(var(--color-danger));
  margin-inline-start: 0.15rem;
}

.float-field__control {
  display: block;
  width: 100%;
  border: 0;
  outline: none;
  background: transparent;
  padding: 0.15rem 0 0.1rem;
  font-size: 0.95rem;
  font-weight: 600;
  color: rgb(var(--color-text));
  resize: none;
}

.float-field__control::placeholder {
  color: transparent;
}

.float-field__hint {
  margin: 0.45rem 0.15rem 0;
  font-size: 0.72rem;
  line-height: 1.6;
  color: rgb(var(--color-text-muted));
}
</style>
