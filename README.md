# SmartFarm TJ

A small Django 5.2 app for keeping farms, planning irrigation, recording completed watering, and viewing statistics. Each farmer sees only their own records.

## Install and run on Windows with VS Code

Open this folder in VS Code, then open its terminal and run:

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Open http://127.0.0.1:8000/ for the public landing page, or /dashboard/ for the workspace. Select EN, RU or TJ in the language menu. Sign in or register to manage your own farms. To run tests: `python manage.py test`.

## Irrigation calculation

The calculator uses the selected month, crop, method and flow rate with the farm's area and field readings. For 40°N, `p` is the mean daily percentage of annual daytime hours: January .22, February .24, March .27, April .30, May .32, June .34, July .33, August .31, September .28, October .25, November .22, December .21.

1. Reference evapotranspiration: `ETo = p × (0.46 × temperature_C + 8)` mm/day.
2. Crop use: `ETc = ETo × Kc`. Mid-season `Kc` is 1.15 for cotton, wheat, tomato and potato; .85 for grapes; 1.05 for onion; 1.00 for other crops.
3. Effective rain: `Pe = .8 × rainfall_mm`, using rainfall from the last 24 hours.
4. Soil factor: `f = clamp((80 − soil_moisture) / 50, 0, 1)`. At 80% or more of field capacity, this is zero; at 30% or less, it is one.
5. Net water: `net_mm = max(0, ETc − Pe) × f`; `net_liters = net_mm × area_m2` because 1 mm over 1 m² is 1 L.
6. Gross water: `gross_liters = net_liters / efficiency`. Efficiency is .60 furrow, .75 sprinkler, or .90 drip.
7. Duration: `gross_liters / flow_lpm` minutes; flow defaults to 100 L/min.
8. Advice: zero net water means no irrigation; less than 3 mm means every 3 days with 3 times the daily gross volume; less than 6 mm means every 2 days with 2 times the daily volume; otherwise daily. The suggested time is 05:00–07:00.
9. Daily drip saving: current gross volume minus `net_liters / .90`.

The “plan for tomorrow” button saves a planned schedule at 06:00 with the **amount for one irrigation** from the advice (for example 3 × daily gross volume when watering every 3 days). Statistics count only schedules marked done. The dashboard estimates drip savings against equivalent furrow irrigation for completed drip records. Modelled efficiency is volume-weighted across records with a known method. Recorded minutes exclude sessions with unspecified duration. Monthly CSV reports use the completion date, falling back to the scheduled date for legacy records.

## Assumptions and limitations

The calculation uses a fixed 40°N daylight table, mid-season crop coefficients, 80% effective rain and constant method efficiencies and flow. It does not adjust for crop growth stage, soil type, humidity, wind, forecasts, or differences across Tajikistan's elevations and latitudes. Soil moisture must be entered as a percentage of field capacity. Check actual field conditions before watering.

## Расширенные разделы


«Погода для полива» использует Open-Meteo и пересчитывает потребность в капельном поливе по влажности почвы, температуре и ожидаемым осадкам. Если координаты отсутствуют, используется региональная точка. Прогноз обновляется каждые 15 минут на открытой странице. Погодные предупреждения создаются при получении прогноза, напоминания о наступивших поливах — при открытии рабочего пространства.





Для PDF выберите ферму и даты. История полива использует дату исполнения для завершённых поливов и плановую дату для остальных. В сравнении плана и факта участвуют только завершённые поливы с известным плановым объёмом. Для ввода фактического расхода откройте редактирование запланированного полива, измените объём и установите статус «Выполнено» при сохранении.

