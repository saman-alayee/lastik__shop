/** Shared OTP resend countdown for customer + admin login. */
export const OTP_RESEND_SECONDS = 120;

export function useOtpResendTimer(defaultSeconds = OTP_RESEND_SECONDS) {
  const resendLeft = ref(0);
  let timer: ReturnType<typeof setInterval> | null = null;

  const resendClock = computed(() => {
    const minutes = String(Math.floor(resendLeft.value / 60)).padStart(2, '0');
    const seconds = String(resendLeft.value % 60).padStart(2, '0');
    return `${minutes}:${seconds}`;
  });

  const canResend = computed(() => resendLeft.value <= 0);

  function clearResendTimer() {
    if (timer) clearInterval(timer);
    timer = null;
  }

  function startResendTimer(seconds = defaultSeconds) {
    clearResendTimer();
    resendLeft.value = Math.max(1, Math.floor(seconds));
    timer = setInterval(() => {
      resendLeft.value -= 1;
      if (resendLeft.value <= 0) clearResendTimer();
    }, 1000);
  }

  /** Start/sync timer from API cooldown errors when available. */
  function applyCooldownFromError(err: unknown, fallback = defaultSeconds) {
    const retryAfter =
      err && typeof err === 'object' && 'retryAfter' in err
        ? Number((err as { retryAfter?: number }).retryAfter)
        : NaN;
    if (Number.isFinite(retryAfter) && retryAfter > 0) {
      startResendTimer(retryAfter);
      return;
    }
    const msg = err instanceof Error ? err.message : '';
    const match = msg.match(/(\d+)\s*ثانیه/);
    if (match) {
      startResendTimer(Number(match[1]));
      return;
    }
    startResendTimer(fallback);
  }

  onUnmounted(clearResendTimer);

  return {
    resendLeft,
    resendClock,
    canResend,
    startResendTimer,
    clearResendTimer,
    applyCooldownFromError,
  };
}
