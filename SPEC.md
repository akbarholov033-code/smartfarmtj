# SmartFarm TJ — team spec (team lead: Claude)

Django MVT web app for farmers in Tajikistan. **Stack is Django 5.2 only** (already installed in `.venv`).
Run: `.venv/bin/python manage.py runserver` → http://127.0.0.1:8000/

## HARD RULE: only what the course PDFs teach
The student knows exactly these topics. Do not use anything beyond them:

- `models.py` with CharField/IntegerField/FloatField/TextField/BooleanField/DateField/TimeField/DateTimeField, `choices`, ForeignKey, `__str__`
- overriding `save()` (clean data, then `super().save()`), soft delete: `is_deleted`, `deleted_at`, `soft_delete()`, `restore()`; hard delete with `.delete()`
- `forms.py`: `forms.ModelForm` with `class Meta` + `clean_<field>()` raising `forms.ValidationError`
- FBV: `render`, `redirect`, `get_object_or_404`, `if request.method == 'POST'`
- CBV: `ListView`, `DetailView`, `CreateView`, `UpdateView`, `DeleteView` with `model`, `fields`/`form_class`, `template_name`, `context_object_name`, `success_url = reverse_lazy(...)`
- `urls.py` with `path`, `include`, `<int:pk>`, `name=`
- templates: `{% url %}`, `{% for %}…{% empty %}`, `{% if %}`, `{{ form.as_p }}`, `{% csrf_token %}`, filters `yesno`, `date`
- `permissions.py` — ALL permission decorators in one file, built with `permission_required(..., raise_exception=True)`
- `admin.py` with `@admin.register` + `list_display`, `list_filter`, `search_fields`, `list_editable`, `ordering`, `list_per_page`, `readonly_fields`, `fieldsets`, `site_header`
- Groups and permissions (`Group`, `user.has_perm`)

Small allowed extras (explain them with a one-line comment): `get_queryset()` / `form_valid()` override in a CBV, `login_required`, Django's built-in `LoginView`/`LogoutView`/`UserCreationForm`, `request.GET.get('q')`, `Sum`/`Count`/`Avg` aggregates.
**Not allowed:** DRF, JS frameworks, React, Celery, class mixins beyond the above, signals, custom managers, third-party packages, any CDN JS. Plain CSS only.

## Project layout
```
manage.py
config/            settings.py, urls.py
farm/              models.py forms.py views.py urls.py permissions.py admin.py irrigation.py tests.py
farm/templates/farm/*.html
farm/templates/registration/login.html
farm/static/farm/style.css
requirements.txt   (Django==5.2.*)
README.md
```

## Models (`farm/models.py`)
**Farm**: `owner` FK User (CASCADE), `name` Char 100, `area_m2` Float (>0), `crop` Char choices
(cotton, wheat, tomato, potato, grapes, onion, other), `region` Char choices
(dushanbe "Dushanbe", sughd "Sughd", khatlon "Khatlon", gbao "Gorno-Badakhshan", rrs "Districts of Republican Subordination"),
`soil_moisture` Integer 0–100 (% of field capacity), `temperature` Float °C, `rainfall_mm` Float ≥0 (last 24 h),
`is_deleted` Bool, `deleted_at` DateTime null, `created_at` auto_now_add.
`save()` strips name. `soft_delete()`, `restore()` exactly like the PDF.

**IrrigationSchedule**: `farm` FK Farm (CASCADE), `date` Date, `time` Time, `water_liters` Float (>0),
`status` choices planned/done (default planned), `note` Char blank, `created_at`.
History = schedules with status done OR date < today. No separate history table.

## Access rules
- `permissions.py` defines `can_view_farm, can_add_farm, can_change_farm, can_delete_farm` and the same 4 for schedule,
  each = `login_required` + `permission_required('farm.<perm>', raise_exception=True)`. Wrap views in `urls.py`:
  `path('farms/', can_view_farm(FarmListView.as_view()), ...)`.
- Registration adds the user to group **Farmers** (`Group.objects.get_or_create`) that has all 8 farm/schedule perms.
- Every queryset filters by owner: `Farm.objects.filter(owner=self.request.user, is_deleted=False)`;
  schedules by `farm__owner=self.request.user`. Another user's pk → 404.
- Forms: schedule form's farm dropdown shows only the user's own farms.

## Irrigation calculator (`farm/irrigation.py`, pure functions, no Django imports)
Documented, deterministic — no random numbers.
1. **ETo** (mm/day), FAO Blaney–Criddle: `ETo = p × (0.46 × T + 8)`, `p` = mean daily % of annual daytime hours for 40°N
   (Jan .22 Feb .24 Mar .27 Apr .30 May .32 Jun .34 Jul .33 Aug .31 Sep .28 Oct .25 Nov .22 Dec .21).
2. **Kc** mid-season, FAO-56 Table 12: cotton 1.15, wheat 1.15, tomato 1.15, potato 1.15, grapes 0.85, onion 1.05, other 1.00.
3. **ETc = ETo × Kc**.
4. **Effective rain** `Pe = 0.8 × rainfall_mm`.
5. **Soil factor** `f = clamp((80 − soil_moisture) / 50, 0, 1)` (≥80 % of field capacity → no water needed, ≤30 % → full need).
6. **Net need** `net_mm = max(0, ETc − Pe) × f`. 1 mm on 1 m² = 1 L → `net_liters = net_mm × area_m2`.
7. **Gross** `gross_liters = net_liters / efficiency` (furrow 0.60, sprinkler 0.75, drip 0.90).
8. **Duration** minutes = `gross_liters / flow_lpm` (user input, default 100 L/min).
9. **Schedule advice**: net_mm == 0 → "No irrigation needed"; net_mm < 3 → every 3 days, 3× amount; < 6 → every 2 days, 2×; else daily. Always early morning 05:00–07:00.
10. **Saving tip**: liters saved per day if switching current method → drip.
Return a dict with every intermediate value so the template can show the whole calculation. Page also shows assumptions & limitations text.
Calculator page: GET form (farm, month, method, flow_lpm) → result, plus a button that creates a planned schedule for tomorrow with `gross_liters`.

## Pages (URL name → template → context)
| URL | name | view | template | context |
|---|---|---|---|---|
| `/` | `dashboard` | FBV | `farm/dashboard.html` | `farm_count, total_area, total_water, schedule_count, recent` |
| `/register/` | `register` | FBV | `farm/register.html` | `form` |
| `/login/`, `/logout/` | `login`, `logout` | built-in | `registration/login.html` | `form` |
| `/farms/` | `farm_list` | ListView (search `?q=`) | `farm/farm_list.html` | `farms, q` |
| `/farms/<pk>/` | `farm_detail` | DetailView | `farm/farm_detail.html` | `farm` |
| `/farms/create/` | `farm_create` | CreateView | `farm/farm_form.html` | `form` |
| `/farms/<pk>/update/` | `farm_update` | UpdateView | `farm/farm_form.html` | `form, object` |
| `/farms/<pk>/delete/` | `farm_delete` | DeleteView → soft delete | `farm/farm_confirm_delete.html` | `object` |
| `/farms/trash/` | `farm_trash` | FBV | `farm/farm_trash.html` | `farms` |
| `/farms/<pk>/restore/` | `farm_restore` | FBV POST | — | — |
| `/farms/<pk>/destroy/` | `farm_destroy` | FBV POST hard delete | — | — |
| `/irrigation/calculator/` | `calculator` | FBV | `farm/calculator.html` | `form, result` |
| `/schedules/` | `schedule_list` | ListView (upcoming planned) | `farm/schedule_list.html` | `schedules` |
| `/schedules/create/` | `schedule_create` | CreateView | `farm/schedule_form.html` | `form` |
| `/schedules/<pk>/update/` | `schedule_update` | UpdateView | `farm/schedule_form.html` | `form, object` |
| `/schedules/<pk>/delete/` | `schedule_delete` | DeleteView | `farm/schedule_confirm_delete.html` | `object` |
| `/schedules/<pk>/done/` | `schedule_done` | FBV POST | — | — |
| `/history/` | `history` | ListView | `farm/history.html` | `schedules` |
| `/statistics/` | `statistics` | FBV | `farm/statistics.html` | `farm_count, total_water, avg_water, by_farm` (list of `{name, liters, percent}`), `by_month` (same shape), `drip_saving` |
| `/settings/` | `settings` | UpdateView on User (email, first_name, last_name) | `farm/settings.html` | `form` |

All pages extend `farm/base.html` (sidebar: Dashboard, My Farms, Add Farm, Irrigation, Irrigation History, Statistics, Settings, Logout).
Statistics are computed only from real DB rows (done schedules). `percent` is precomputed in the view so templates draw CSS bars — no JS charts.

## Team
- **Codex** — all Python logic + plain, unstyled templates + tests + README. Must pass `manage.py check` and `manage.py test`.
- **Antigravity** — only `farm/templates/**` styling and `farm/static/farm/style.css`. Must NOT change context variable names, URL names, form fields, or any `.py` file.
- **Claude (team lead)** — reviews each step; anything that breaks the HARD RULE gets sent back.
