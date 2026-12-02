import { torobService } from '../src/services/torob.service';

function assert(cond: unknown, msg: string): asserts cond {
  if (!cond) throw new Error(`ASSERT: ${msg}`);
}

async function main() {
  console.log('--- Torob API self-test ---');

  let bad = false;
  try {
    await torobService.handleProductsRequest({} as any);
  } catch {
    bad = true;
  }
  assert(bad, 'empty body must fail');

  bad = false;
  try {
    await torobService.handleProductsRequest({ page: 1 } as any);
  } catch (e: any) {
    bad = String(e?.message || '').includes('sort');
  }
  assert(bad, 'page without sort must fail');

  const page1 = await torobService.handleProductsRequest({
    page: 1,
    sort: 'date_added_desc',
  });
  assert(page1.api_version === 'torob_api_v3', 'api_version');
  assert(typeof page1.total === 'number', 'total number');
  assert(typeof page1.max_pages === 'number', 'max_pages number');
  assert(Array.isArray(page1.products), 'products array');
  console.log(`OK page1 products=${page1.products.length} total=${page1.total}`);

  if (page1.products.length) {
    const p = page1.products[0];
    assert(p.page_unique, 'page_unique');
    assert(String(p.page_url).startsWith('http'), 'absolute page_url');
    assert(typeof p.current_price === 'number', 'current_price int');
    assert(typeof p.availability === 'boolean', 'availability');
    assert(Array.isArray(p.image_links) && p.image_links.length > 0, 'image_links');
    assert(p.spec && typeof p.spec === 'object', 'spec object');
    assert(p.date_added.includes('+03:30') || p.date_added.includes('T'), 'date_added');
    console.log('OK sample product', p.title, p.current_price, p.availability);
  }

  const byUnique = await torobService.handleProductsRequest({
    page_uniques: page1.products[0] ? [page1.products[0].page_unique] : ['missing'],
  });
  assert(byUnique.api_version === 'torob_api_v3', 'by unique version');
  console.log(`OK by_uniques count=${byUnique.products.length}`);

  const cursor = await torobService.handleProductsRequest({ sort: 'product_id_desc' });
  assert(cursor.api_version === 'torob_api_v3', 'cursor version');
  assert('next_cursor' in cursor, 'next_cursor present');
  console.log(`OK cursor products=${cursor.products.length} next=${cursor.next_cursor}`);

  const xml = await torobService.buildXmlFeed();
  assert(xml.includes('<rss'), 'xml rss');
  assert(xml.includes('g:id'), 'xml g:id');
  assert(xml.includes('IRT'), 'xml price currency');
  console.log(`OK xml length=${xml.length}`);

  console.log('ALL TOROB TESTS PASSED');
}

main().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});
