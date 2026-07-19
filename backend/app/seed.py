import asyncio
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.core.security import hash_password
from app.database.session import async_session_factory
from app.models import AuctionStatus, Category, Product, User, UserRole


async def seed() -> None:
    async with async_session_factory() as session:
        admin_exists = await session.scalar(select(User.id).where(User.email == "admin@example.com"))
        cat_exists = await session.scalar(select(Category.id).limit(1))
        if admin_exists and cat_exists:
            print("Seed data already exists, skipping.")
            return

        if not admin_exists:
            admin = User(
                email="admin@example.com",
                password_hash=hash_password("Admin123!"),
                first_name="Admin",
                last_name="User",
                role=UserRole.ADMIN,
                is_active=True,
                is_verified=True,
            )
            session.add(admin)

        categories = []
        if not cat_exists:
            categories_data = [
                {"name": "Electronics", "slug": "electronics", "description": "Gadgets, devices, and tech"},
                {"name": "Furniture", "slug": "furniture", "description": "Tables, chairs, and home furnishings"},
                {"name": "Collectibles", "slug": "collectibles", "description": "Rare and vintage items"},
                {"name": "Fashion", "slug": "fashion", "description": "Clothing, accessories, and jewelry"},
                {"name": "Sports", "slug": "sports", "description": "Sports equipment and memorabilia"},
            ]
            for c in categories_data:
                cat = Category(**c)
                session.add(cat)
                categories.append(cat)
        else:
            result = await session.execute(select(Category))
            categories = list(result.scalars().all())

        await session.commit()

        existing_products = await session.scalar(select(Product.id).limit(1))
        if existing_products:
            print("Products already exist, skipping product/auction seed.")
            return

        products_data = [
            {
                "title": "Vintage Camera",
                "slug": "vintage-camera",
                "description": "A classic film camera in excellent condition",
                "condition": "Used",
                "category_id": categories[0].id,
                "sku": "ELEC-001",
                "retail_price": 29999,
            },
            {
                "title": "Leather Armchair",
                "slug": "leather-armchair",
                "description": "Premium brown leather armchair, gently used",
                "condition": "Used",
                "category_id": categories[1].id,
                "sku": "FURN-001",
                "retail_price": 45000,
            },
            {
                "title": "Signed Baseball",
                "slug": "signed-baseball",
                "description": "Autographed baseball with COA",
                "condition": "New",
                "category_id": categories[2].id,
                "sku": "COLL-001",
                "retail_price": 15000,
            },
            {
                "title": "Designer Watch",
                "slug": "designer-watch",
                "description": "Limited edition designer wristwatch",
                "condition": "New",
                "category_id": categories[3].id,
                "sku": "FASH-001",
                "retail_price": 50000,
            },
            {
                "title": "Yoga Mat Premium",
                "slug": "yoga-mat-premium",
                "description": "Extra thick non-slip yoga mat",
                "condition": "New",
                "category_id": categories[4].id,
                "sku": "SPRT-001",
                "retail_price": 4999,
            },
        ]
        products = []
        for p in products_data:
            prod = Product(**p)
            session.add(prod)
            products.append(prod)

        await session.flush()

        from slugify import slugify

        more_products = []
        for i, cat in enumerate(categories):
            for j in range(3):
                title = f"{cat.name} Item {j + 1}"
                prod = Product(
                    title=title,
                    slug=slugify(title),
                    description=f"A sample {cat.name.lower()} product for auction",
                    condition="New" if j < 2 else "Used",
                    category_id=cat.id,
                    sku=f"{cat.name[:4].upper()}-{j + 10:03d}",
                    retail_price=(j + 1) * 10000,
                )
                session.add(prod)
                more_products.append(prod)

        await session.flush()

        now = datetime.now(timezone.utc)
        from app.models import Auction

        auctions_data = [
            {
                "product_id": products[0].id,
                "start_time": now - timedelta(hours=2),
                "end_time": now + timedelta(days=3),
                "starting_price": 10000,
                "current_price": 10000,
                "bid_increment": 1000,
                "reserve_price": 20000,
                "status": AuctionStatus.LIVE,
            },
            {
                "product_id": products[1].id,
                "start_time": now + timedelta(days=1),
                "end_time": now + timedelta(days=8),
                "starting_price": 20000,
                "current_price": 20000,
                "bid_increment": 2000,
                "reserve_price": 35000,
                "status": AuctionStatus.SCHEDULED,
            },
            {
                "product_id": products[2].id,
                "start_time": now - timedelta(days=5),
                "end_time": now + timedelta(hours=6),
                "starting_price": 5000,
                "current_price": 8500,
                "bid_increment": 500,
                "reserve_price": 10000,
                "status": AuctionStatus.LIVE,
            },
            {
                "product_id": products[3].id,
                "start_time": now - timedelta(days=1),
                "end_time": now + timedelta(days=5),
                "starting_price": 30000,
                "current_price": 30000,
                "bid_increment": 2500,
                "reserve_price": 40000,
                "status": AuctionStatus.LIVE,
            },
        ]
        for a in auctions_data:
            session.add(Auction(**a))

        await session.commit()
        print("Seed data created successfully!")
        print("  Admin: admin@example.com / Admin123!")
        print(f"  Categories: {len(categories)}")
        print(f"  Products: {len(products) + len(more_products)}")
        print(f"  Auctions: {len(auctions_data)}")


if __name__ == "__main__":
    asyncio.run(seed())
