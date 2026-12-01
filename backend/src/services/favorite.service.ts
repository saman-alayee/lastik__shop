import prisma from '../config/database';
import { AppError } from '../utils/errors';
import { buildPaginationMeta } from '../utils/pagination';
import { productService } from './product.service';

export class FavoriteService {
  async list(userId: string, opts?: { page?: number; limit?: number }) {
    const include = {
      product: {
        include: {
          category: { select: { id: true, name: true, slug: true } },
          images: { orderBy: { sortOrder: 'asc' as const } },
          tag: { select: { id: true, name: true, slug: true, icon: true } },
        },
      },
    };

    if (!opts?.page) {
      const favorites = await prisma.favorite.findMany({
        where: { userId },
        include,
        orderBy: { createdAt: 'desc' },
      });
      return favorites.map((f) => productService.formatProductPublic(f.product));
    }

    const page = Math.max(1, opts.page);
    const limit = Math.min(Math.max(opts.limit ?? 24, 1), 50);
    const where = { userId };
    const [total, favorites] = await Promise.all([
      prisma.favorite.count({ where }),
      prisma.favorite.findMany({
        where,
        include,
        orderBy: { createdAt: 'desc' },
        skip: (page - 1) * limit,
        take: limit,
      }),
    ]);

    return {
      products: favorites.map((f) => productService.formatProductPublic(f.product)),
      pagination: buildPaginationMeta(total, page, limit),
    };
  }

  async sync(userId: string, productIds: string[]) {
    const unique = [...new Set(productIds.filter(Boolean))];
    const products = await prisma.product.findMany({
      where: { id: { in: unique }, isActive: true },
      select: { id: true },
    });
    const validIds = products.map((p) => p.id);
    if (!validIds.length) return this.list(userId);

    await prisma.$transaction(
      validIds.map((productId) =>
        prisma.favorite.upsert({
          where: { userId_productId: { userId, productId } },
          update: {},
          create: { userId, productId },
        })
      )
    );

    return this.list(userId);
  }

  async toggle(userId: string, productId: string) {
    const product = await prisma.product.findFirst({ where: { id: productId, isActive: true } });
    if (!product) throw new AppError(404, 'محصول یافت نشد');

    const existing = await prisma.favorite.findUnique({
      where: { userId_productId: { userId, productId } },
    });

    if (existing) {
      await prisma.favorite.delete({ where: { id: existing.id } });
      return { favorited: false };
    }

    await prisma.favorite.create({ data: { userId, productId } });
    return { favorited: true };
  }

  async remove(userId: string, productId: string) {
    await prisma.favorite.deleteMany({ where: { userId, productId } });
  }

  async getIds(userId: string) {
    const rows = await prisma.favorite.findMany({
      where: { userId },
      select: { productId: true },
    });
    return rows.map((r) => r.productId);
  }
}

export const favoriteService = new FavoriteService();
