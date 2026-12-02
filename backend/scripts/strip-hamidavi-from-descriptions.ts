/**
 * Remove «انبار حمیداوی» / حمیداوی wording from product descriptions.
 */
import { PrismaClient } from '@prisma/client';

const prisma = new PrismaClient();

function cleanText(value: string | null | undefined): string | null {
  if (value == null) return null;
  let next = String(value);

  // Keep a sentence break when Hamidavi clause is removed.
  next = next.replace(/\s*،?\s*موجودی\s*انبار\s*حمیداوی\.?/gi, '.');
  next = next.replace(/\s*موجودی\s*انبار\s*حمیداوی\.?/gi, '.');
  next = next.replace(/\s*انبار\s*حمیداوی\.?/gi, '');
  next = next.replace(/\s*حمیداوی\.?/gi, '');

  // tidy leftover punctuation / spaces
  next = next
    .replace(/\.{2,}/g, '.')
    .replace(/\s{2,}/g, ' ')
    .replace(/\s+([.،,])/g, '$1')
    .replace(/([.،,]){2,}/g, '$1')
    .replace(/\.\s*\./g, '.')
    .replace(/\s+—\s+—/g, ' — ')
    .replace(/تیوبلس\s*کد/g, 'تیوبلس. کد')
    .trim();

  return next;
}

async function main() {
  const products = await prisma.product.findMany({
    select: { id: true, name: true, description: true, seoDescription: true, tireMeta: true },
  });

  let updated = 0;
  for (const product of products) {
    const description = cleanText(product.description);
    const seoDescription = cleanText(product.seoDescription);

    let tireMeta = product.tireMeta;
    let metaChanged = false;
    if (tireMeta && typeof tireMeta === 'object' && !Array.isArray(tireMeta)) {
      const meta = { ...(tireMeta as Record<string, unknown>) };
      if (typeof meta.source === 'string' && /حمیداوی/i.test(meta.source)) {
        delete meta.source;
        metaChanged = true;
        tireMeta = meta;
      }
    }

    const descChanged = description !== (product.description ?? null);
    const seoChanged = seoDescription !== (product.seoDescription ?? null);
    if (!descChanged && !seoChanged && !metaChanged) continue;

    await prisma.product.update({
      where: { id: product.id },
      data: {
        ...(descChanged ? { description } : {}),
        ...(seoChanged ? { seoDescription } : {}),
        ...(metaChanged ? { tireMeta: tireMeta as object } : {}),
      },
    });
    updated += 1;
    console.log('cleaned', product.name);
  }

  console.log(`DONE updated=${updated} scanned=${products.length}`);
}

main()
  .catch((err) => {
    console.error(err);
    process.exitCode = 1;
  })
  .finally(async () => {
    await prisma.$disconnect();
  });
