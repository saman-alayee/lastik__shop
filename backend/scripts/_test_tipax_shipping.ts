/**
 * Local integration test for Tipax COD shipping fee flow.
 * Creates a temporary NATIONWIDE order-like row (or reuses latest),
 * sets tipax fee via orderService, asserts fields, then restores/cleanup.
 */
import { PrismaClient } from '@prisma/client';
import { orderService } from '../src/services/order.service';
import { isShippingMethod, SHIPPING_METHODS } from '../src/config/shipping';
import { DEFAULT_NATIONWIDE_SHIPPING_HINT } from '../src/services/settings.service';

const prisma = new PrismaClient();

function assert(cond: unknown, msg: string): asserts cond {
  if (!cond) throw new Error(`ASSERT: ${msg}`);
}

async function main() {
  console.log('--- Tipax shipping self-test ---');

  assert(isShippingMethod('NATIONWIDE'), 'NATIONWIDE is shipping method');
  assert(isShippingMethod('PICKUP'), 'PICKUP is shipping method');
  assert(SHIPPING_METHODS.NATIONWIDE.label.includes('تیپاکس'), 'nationwide label is Tipax');
  assert(DEFAULT_NATIONWIDE_SHIPPING_HINT.includes('تیپاکس'), 'default hint mentions Tipax');
  assert(DEFAULT_NATIONWIDE_SHIPPING_HINT.includes('پس‌کرایه'), 'default hint mentions COD');
  console.log('OK config/labels');

  const product = await prisma.product.findFirst({
    where: { isActive: true, stock: { gt: 0 } },
    orderBy: { updatedAt: 'desc' },
  });
  assert(product, 'need at least one active product');

  const orderNumber = `TIPAX-TEST-${Date.now()}`;
  const created = await prisma.order.create({
    data: {
      orderNumber,
      customerName: 'تست تیپاکس',
      customerPhone: '09120000000',
      deliveryAddress: 'تهران، تست',
      deliveryProvince: 'تهران',
      deliveryCity: 'تهران',
      deliveryPostalCode: '1234567890',
      subtotal: 1_000_000,
      discountAmount: 0,
      shippingAmount: 0,
      totalPrice: 1_000_000,
      status: 'NEW',
      paymentMethod: 'ZIBAL',
      paymentDetails: {
        deliveryMethod: 'NATIONWIDE',
        deliveryFee: 0,
        shippingCarrier: 'TIPAX',
        shippingPayment: 'COD_AFTER_INQUIRY',
        shippingCodPending: true,
        tipaxFee: null,
        provider: 'zibal',
        paymentStatus: 'paid',
      },
      items: {
        create: [
          {
            productId: product.id,
            quantity: 1,
            price: 1_000_000,
            name: product.name,
          },
        ],
      },
      statusLogs: {
        create: { status: 'NEW', note: 'tipax self-test seed' },
      },
    },
  });
  console.log('OK created test order', created.id, created.orderNumber);

  // pickup should reject
  const pickup = await prisma.order.create({
    data: {
      orderNumber: `${orderNumber}-P`,
      customerName: 'تست حضوری',
      customerPhone: '09120000001',
      deliveryAddress: 'فروشگاه',
      subtotal: 500_000,
      shippingAmount: 0,
      totalPrice: 500_000,
      status: 'NEW',
      paymentMethod: 'ZIBAL',
      paymentDetails: { deliveryMethod: 'PICKUP', deliveryFee: 0 },
      items: {
        create: [{ productId: product.id, quantity: 1, price: 500_000, name: product.name }],
      },
    },
  });

  let pickupRejected = false;
  try {
    await orderService.updateTipaxShippingFee(pickup.id, 120000);
  } catch (e) {
    pickupRejected = e instanceof Error && e.message.includes('تحویل حضوری');
  }
  assert(pickupRejected, 'pickup tipax fee must be rejected');
  console.log('OK pickup rejected');

  let invalidRejected = false;
  try {
    await orderService.updateTipaxShippingFee(created.id, -10);
  } catch {
    invalidRejected = true;
  }
  assert(invalidRejected, 'negative fee must be rejected');
  console.log('OK negative fee rejected');

  const fee = 185_000;
  const updated = await orderService.updateTipaxShippingFee(created.id, fee);
  assert(updated.shippingAmount === fee, `shippingAmount expected ${fee}, got ${updated.shippingAmount}`);
  assert(updated.totalPrice === 1_000_000, 'online totalPrice must stay unchanged');
  const details = updated.paymentDetails as Record<string, unknown>;
  assert(details.shippingCarrier === 'TIPAX', 'carrier TIPAX');
  assert(details.shippingPayment === 'COD', 'payment COD');
  assert(details.shippingCodPending === false, 'pending false');
  assert(details.tipaxFee === fee, 'tipaxFee set');
  assert(typeof details.tipaxFeeSetAt === 'string', 'tipaxFeeSetAt set');
  const logs = updated.statusLogs || [];
  assert(
    logs.some((l) => {
      const note = l.note || '';
      return note.includes('پس‌کرایه') && note.includes('تیپاکس');
    }),
    'status log mentions tipax COD fee'
  );
  console.log('OK tipax fee set without changing online total');

  // update again (overwrite)
  const fee2 = 210_000;
  const updated2 = await orderService.updateTipaxShippingFee(created.id, fee2);
  assert(updated2.shippingAmount === fee2, 'fee overwrite works');
  assert((updated2.paymentDetails as any).tipaxFee === fee2, 'details tipaxFee overwrite');
  console.log('OK tipax fee overwrite');

  // cleanup
  await prisma.order.delete({ where: { id: created.id } });
  await prisma.order.delete({ where: { id: pickup.id } });
  console.log('OK cleanup');
  console.log('ALL TIPAX TESTS PASSED');
}

main()
  .catch((err) => {
    console.error(err);
    process.exitCode = 1;
  })
  .finally(async () => {
    await prisma.$disconnect();
  });
