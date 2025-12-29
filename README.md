# سامانه آگهی خدمات - Service Platform API

یک سامانه مدیریت آگهی خدمات با Django REST Framework

## مستندات API (Swagger)

پس از اجرای سرور، مستندات API در آدرس زیر قابل مشاهده است:

**http://localhost:8000/api/docs/**

همچنین نسخه ReDoc در آدرس زیر:

**http://localhost:8000/api/redoc/**

## نصب و راه‌اندازی

```bash
# ایجاد محیط مجازی
python3 -m venv venv

# فعال‌سازی محیط مجازی
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# نصب وابستگی‌ها
pip install django djangorestframework drf-spectacular django-filter

# اجرای مایگریشن‌ها
python manage.py migrate

# ایجاد کاربر مدیر
python manage.py createsuperuser

# اجرای سرور
python manage.py runserver
```

## ساختار پروژه

```
├── core/
│   ├── models.py      # مدل‌های داده
│   ├── serializers.py # سریالایزرها
│   ├── views.py       # ویوها و APIها
│   ├── permissions.py # سطوح دسترسی
│   ├── urls.py        # مسیرها
│   └── admin.py       # پنل مدیریت
├── service_platform/
│   ├── settings.py    # تنظیمات
│   └── urls.py        # مسیرهای اصلی
└── manage.py
```

## موجودیت‌ها

### کاربر (User)
- نقش‌ها: مشتری، پیمانکار، پشتیبان، مدیر سامانه
- ویژگی‌ها: نام کاربری، ایمیل، شماره تماس، نام، نقش

### آگهی (Advertisement)
- وضعیت‌ها: باز، تخصیص شده، انجام شده، لغو شده
- ویژگی‌ها: عنوان، توضیحات، دسته‌بندی، ایجادکننده، پیمانکار

### نظر (Review)
- امتیاز: 1 تا 5 ستاره
- ویژگی‌ها: متن نظر، امتیاز، پیمانکار، نظردهنده

### تیکت (Ticket)
- وضعیت‌ها: باز، در حال بررسی، بسته
- ویژگی‌ها: عنوان، پیام، پاسخ، ایجادکننده

## API Endpoints

### احراز هویت
| متد | مسیر | توضیحات |
|-----|------|---------|
| POST | `/api/auth/register/` | ثبت‌نام کاربر جدید |
| POST | `/api/auth/login/` | ورود (با نام کاربری/ایمیل/شماره) |
| POST | `/api/auth/logout/` | خروج |

### پروفایل
| متد | مسیر | توضیحات |
|-----|------|---------|
| GET/PUT | `/api/profile/` | مشاهده/ویرایش پروفایل |
| POST | `/api/users/{id}/role/` | تغییر نقش کاربر |

### آگهی‌ها
| متد | مسیر | توضیحات |
|-----|------|---------|
| GET | `/api/advertisements/` | لیست آگهی‌ها |
| POST | `/api/advertisements/` | ایجاد آگهی (مشتری) |
| GET | `/api/advertisements/{id}/` | جزئیات آگهی |
| PUT/PATCH | `/api/advertisements/{id}/` | ویرایش آگهی |
| DELETE | `/api/advertisements/{id}/` | حذف آگهی |
| POST | `/api/advertisements/{id}/assign_contractor/` | انتخاب پیمانکار |
| POST | `/api/advertisements/{id}/complete_work/` | اعلام پایان کار |
| POST | `/api/advertisements/{id}/confirm_completion/` | تایید پایان کار |
| POST | `/api/advertisements/{id}/cancel/` | لغو آگهی |
| GET | `/api/advertisements/{id}/requests/` | لیست درخواست‌ها |

### درخواست کار
| متد | مسیر | توضیحات |
|-----|------|---------|
| GET | `/api/contractor-requests/` | لیست درخواست‌ها |
| POST | `/api/contractor-requests/` | ارسال درخواست کار |
| POST | `/api/contractor-requests/{id}/cancel/` | لغو درخواست |

### پیمانکاران
| متد | مسیر | توضیحات |
|-----|------|---------|
| GET | `/api/contractors/` | لیست پیمانکاران (با فیلتر) |
| GET | `/api/contractors/{id}/` | پروفایل پیمانکار |
| GET | `/api/contractors/{id}/reviews/` | نظرات پیمانکار |

### مشتریان
| متد | مسیر | توضیحات |
|-----|------|---------|
| GET | `/api/customers/{id}/` | پروفایل مشتری |
| GET | `/api/customers/{id}/advertisements/` | آگهی‌های مشتری |

### نظرات
| متد | مسیر | توضیحات |
|-----|------|---------|
| GET | `/api/reviews/` | لیست نظرات |
| POST | `/api/reviews/` | ثبت نظر |

### تیکت‌ها
| متد | مسیر | توضیحات |
|-----|------|---------|
| GET | `/api/tickets/` | لیست تیکت‌ها |
| POST | `/api/tickets/` | ثبت تیکت |
| POST | `/api/tickets/{id}/respond/` | پاسخ به تیکت |
| POST | `/api/tickets/{id}/close/` | بستن تیکت |

### برنامه کاری (پیمانکار)
| متد | مسیر | توضیحات |
|-----|------|---------|
| GET | `/api/schedules/` | لیست برنامه‌ها |
| POST | `/api/schedules/` | افزودن برنامه |
| GET | `/api/schedules/daily/?date=YYYY-MM-DD` | برنامه روزانه |

## فیلتر و مرتب‌سازی

### فیلتر پیمانکاران
```
GET /api/contractors/?min_rating=4&min_reviews=5&ordering=-average_rating
```

### فیلتر نظرات
```
GET /api/contractors/{id}/reviews/?rating=5
```

### فیلتر آگهی‌ها
```
GET /api/advertisements/?status=open&category=نظافت&search=منزل
```

## سطوح دسترسی

| نقش | دسترسی‌ها |
|-----|-----------|
| مشتری | ایجاد آگهی، انتخاب پیمانکار، تایید پایان کار، ثبت نظر، ثبت تیکت |
| پیمانکار | ارسال درخواست کار، اعلام پایان کار، ثبت تیکت، مدیریت برنامه |
| پشتیبان | پاسخ به تیکت، مشاهده همه تیکت‌ها، تغییر نقش پیمانکار |
| مدیر | تمام دسترسی‌ها + تغییر نقش پشتیبان |

## احراز هویت

از Token Authentication استفاده می‌شود. پس از ورود، توکن دریافتی را در هدر درخواست‌ها قرار دهید:

```
Authorization: Token your-token-here
```

## اطلاعات ورود پیش‌فرض

- **نام کاربری:** admin
- **رمز عبور:** admin123

## تکنولوژی‌ها

- Django 6.0
- Django REST Framework 3.16
- drf-spectacular (Swagger/OpenAPI)
- django-filter
- SQLite
