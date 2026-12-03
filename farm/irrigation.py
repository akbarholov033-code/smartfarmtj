"""Deterministic daily irrigation estimate using the formulas in SPEC.md."""

DAYLIGHT_PERCENT = {1: .22, 2: .24, 3: .27, 4: .30, 5: .32, 6: .34,
                    7: .33, 8: .31, 9: .28, 10: .25, 11: .22, 12: .21}
CROP_COEFFICIENT = {'cotton': 1.15, 'wheat': 1.15, 'tomato': 1.15,
                    'potato': 1.15, 'grapes': .85, 'onion': 1.05, 'other': 1.00}
EFFICIENCY = {'furrow': .60, 'sprinkler': .75, 'drip': .90}


def calculate(area_m2, crop, soil_moisture, temperature, rainfall_mm,
              month, method, flow_lpm=100):
    p = DAYLIGHT_PERCENT[month]
    kc = CROP_COEFFICIENT[crop]
    efficiency = EFFICIENCY[method]
    eto = p * (0.46 * temperature + 8)
    etc = eto * kc
    effective_rain = 0.8 * rainfall_mm
    soil_factor = max(0, min(1, (80 - soil_moisture) / 50))
    net_mm = max(0, etc - effective_rain) * soil_factor
    net_liters = net_mm * area_m2
    gross_liters = net_liters / efficiency
    duration_minutes = gross_liters / flow_lpm
    drip_liters = net_liters / EFFICIENCY['drip']
    saving_liters = gross_liters - drip_liters
    if net_mm == 0:
        advice = 'No irrigation needed'
        interval_days = 0
        schedule_liters = 0
    elif net_mm < 3:
        advice = 'Every 3 days'
        interval_days = 3
        schedule_liters = 3 * gross_liters
    elif net_mm < 6:
        advice = 'Every 2 days'
        interval_days = 2
        schedule_liters = 2 * gross_liters
    else:
        advice = 'Daily'
        interval_days = 1
        schedule_liters = gross_liters
    return {
        'p': p, 'kc': kc, 'efficiency': efficiency, 'eto': eto, 'etc': etc,
        'effective_rain': effective_rain, 'soil_factor': soil_factor,
        'net_mm': net_mm, 'net_liters': net_liters,
        'gross_liters': gross_liters, 'duration_minutes': duration_minutes,
        'drip_liters': drip_liters, 'saving_liters': saving_liters,
        'advice': advice, 'interval_days': interval_days,
        'schedule_liters': schedule_liters, 'time_window': '05:00–07:00',
    }
