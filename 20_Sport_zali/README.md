# Sport zali

Sport zali tizimi: mashg'ulot turlari, murabbiylar jadvali, abonement sotib olish, guruh mashg'ulotlariga yozilish va davomat.

**Jonli sayt:** https://drf-sport-zali.onrender.com

| Sahifa | Manzil |
| --- | --- |
| Bosh sahifa (SSR) | https://drf-sport-zali.onrender.com/ |
| Brauzerda yig'iladigan sahifa (CSR) | https://drf-sport-zali.onrender.com/csr/ |
| Swagger hujjati | https://drf-sport-zali.onrender.com/api/docs/ |
| Redoc hujjati | https://drf-sport-zali.onrender.com/api/redoc/ |
| API | https://drf-sport-zali.onrender.com/api/ |

> Sayt bepul hostingda turibdi. 15 daqiqa hech kim kirmasa uxlaydi, keyingi birinchi ochilish 1 daqiqagacha cho'ziladi. Uxlab turgach, saytda kiritilgan yangi ma'lumotlar o'chib, namunaviy holat tiklanadi.

## Texnologiyalar

Python 3.13, Django 5.2, Django REST Framework, SimpleJWT, django-filter, drf-spectacular, SQLite (PostgreSQL ham mumkin).

## Kompyuterda ishga tushirish (Windows)

Python 3.12 yoki undan yangisi o'rnatilgan bo'lishi kerak. Loyiha papkasida terminal oching:

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py seed
python manage.py createsuperuser
python manage.py runserver
```

So'ng brauzerda http://127.0.0.1:8000/ manzilini oching.

Testlarni ishga tushirish:

```
python manage.py test
```

## Namunaviy foydalanuvchilar

`seed` buyrug'i quyidagilarni yaratadi. Hammasining paroli: `Demo#2026`

| Foydalanuvchi | Rol |
| --- | --- |
| `murabbiy` | Murabbiy |
| `azo` | A'zo |

## Ma'lumotlar bazasi

- Workout: mashg'ulot turi (name, kind, level, description, duration, image)
- GroupClass: jadvaldagi mashg'ulot (workout, trainer, starts_at, room, capacity, is_cancelled)
- Membership: abonement (member, plan, starts_on, ends_on, price)
- Booking: mashg'ulotga yozilish (group_class, member, attended)

## Loyiha qoidalari

- Mashg'ulot turlari va jadvalni faqat murabbiy tuzadi, murabbiy rolini admin beradi.
- Bir zalda bir vaqtda bitta mashg'ulot (davomiylik hisobga olinadi), faqat kelajak vaqtga.
- Murabbiy faqat o'z mashg'ulotini o'zgartiradi, bekor qiladi va davomatini belgilaydi.
- Abonement (1 oy, 3 oy, 1 yil) narxini server belgilaydi, yangisi eskisi tugagach boshlanadi, oldindan faqat bittasi olinadi.
- Mashg'ulotga faqat o'sha kunga amal qiladigan abonementi bor a'zo yoziladi, joy soni cheklangan.
- Bitta mashg'ulotga bir marta, bir kunda ko'pi bilan 2 ta mashg'ulotga yozilish mumkin.
- Yozilishni mashg'ulotga kamida 2 soat qolganda bekor qilish mumkin.
- Abonement kartasini .txt fayl ko'rinishida yuklab olish mumkin.

## API manzillari

| Metod | Manzil | Vazifasi | Kimga ruxsat |
| --- | --- | --- | --- |
| GET, POST, PATCH, DELETE | /api/workouts/ | Mashg'ulot turlari (rasm bilan) | Hamma o'qiydi, murabbiy yozadi |
| GET | /api/classes/ | Jadval: bo'sh joylar bilan (filtr, tartiblash) | Hamma |
| POST, PATCH, DELETE | /api/classes/ | Mashg'ulot qo'yish, o'zgartirish | Murabbiy (o'zining) |
| POST | /api/classes/{id}/cancel/ | Mashg'ulotni bekor qilish | Murabbiy (o'zining) |
| GET, POST | /api/classes/{id}/members/ va /attendance/ | Yozilganlar va davomat | Murabbiy (o'zining) |
| GET | /api/memberships/plans/ | Abonement turlari va narxlari | Hamma |
| GET, POST | /api/memberships/ | Mening abonementlarim, sotib olish | A'zo |
| GET | /api/memberships/{id}/card/ | Abonement kartasini yuklab olish | Abonement egasi |
| GET, POST, DELETE | /api/bookings/ | Yozilishlar, yozilish, bekor qilish | A'zo |

Hisob bilan ishlash:

| Metod | Manzil | Vazifasi |
| --- | --- | --- |
| POST | /api/auth/register/ | Ro'yxatdan o'tish |
| POST | /api/auth/login/ | Kirish, JWT olish (access, refresh) |
| POST | /api/auth/refresh/ | Access tokenni yangilash |
| POST | /api/auth/logout/ | Chiqish, refresh tokenni bekor qilish |
| POST | /api/auth/token/ | Oddiy Token olish |
| GET, PATCH | /api/auth/me/ | Mening profilim |
| POST | /api/auth/change-password/ | Parolni almashtirish |

Filtr, qidiruv va tartiblash namunalari: `?kind=yoga, ?level=beginner, ?date=2026-12-20, ?upcoming=true, ?trainer=2, ?ordering=starts_at; turlar: ?search=boks`

Sahifalash: `?page=2&page_size=20`

### Swagger'da sinab ko'rish

1. `/api/docs/` sahifasini oching.
2. `POST /api/auth/login/` ga namunaviy foydalanuvchi nomi va parolini yuboring.
3. Javobdagi `access` qiymatidan nusxa oling.
4. Yuqoridagi **Authorize** tugmasini bosib, `jwtAuth` maydoniga qo'ying.
5. Endi himoyalangan manzillarni ham sinash mumkin.

## Dizayn

Energiyali sport uslubi: oq fon, pushti-to'q sariq gradientli qiyshiq sarlavha, qalin kursiv harflar, jadval kunlar bo'yicha ustunlarda, bo'sh joylar indikatori bilan.

Dizayn fayllari: `templates/base.html`, `templates/ssr.html`, `static/css/style.css`, `static/js/card.js`.

## Qaysi mavzu qayerda ishlatilgan

| Mavzu | Fayl |
| --- | --- |
| SSR va CSR | `config/pages.py`, `templates/ssr.html`, `static/js/csr.js` |
| Ma'lumotlar bazasini loyihalash, sozlamalar | `gym/models.py`, `config/settings.py` |
| Model, View, Serializer, Router | `gym/models.py`, `views.py`, `serializers.py`, `urls.py` |
| Session, Token, JWT | `users/views.py`, `users/urls.py`, `config/settings.py` |
| Ruxsatlar | `gym/permissions.py` |
| Filtrlash, qidiruv, tartiblash | `gym/filters.py`, `gym/views.py` |
| Pagination va throttling | `config/pagination.py`, `config/settings.py` |
| Statik fayllar, yuklash va yuklab olish | `config/files.py`, `config/storage.py`, `static/` |
| Testlash va hujjatlashtirish | `gym/tests.py`, `users/tests.py`, `/api/docs/` |
| API xavfsizligi | `config/settings.py`, `config/validators.py`, `config/storage.py` |
| Deploy | `build.sh`, `render.yaml`, `requirements.txt` |

## GitHub'ga yuklash

GitHub'da bo'sh repozitoriy oching, keyin loyiha papkasida:

```
git init
git add .
git commit -m "Birinchi versiya"
git branch -M main
git remote add origin https://github.com/FOYDALANUVCHI/REPO.git
git push -u origin main
```

`.env` va `db.sqlite3` fayllari yuklanmaydi, ular `.gitignore` ichida yozilgan.

## Loyihani topshirish

O'qituvchiga ikkita havola yuboriladi:

1. GitHub repozitoriyingiz manzili.
2. Jonli sayt manzili: https://drf-sport-zali.onrender.com

## Mustaqil ish

Loyihani o'zingizniki qilish uchun quyidagilardan kamida bittasini qo'shing:

- Navbat (kutish ro'yxati): joy bo'shasa birinchi navbatdagi a'zo avtomatik yoziladi.
- A'zoning oylik statistikasi: nechta mashg'ulotga kelgani, eng ko'p qatnashgan turi.
- Murabbiyga baho va izoh qoldirish.

> Jonli saytda faqat boshlang'ich versiya turadi. O'zingiz qo'shgan o'zgarishlar u yerda ko'rinmaydi. O'z versiyangizni chiqarish uchun render.com saytida New > Blueprint bo'limidan repozitoriyingizni tanlang, `render.yaml` fayli tayyor.
