import json
import math
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen

from django.core.cache import cache
from django.utils import timezone

from .irrigation import calculate
from .models import Notice


def notify(owner, event, title, detail):
    Notice.objects.get_or_create(owner=owner, event=event, defaults={'title': title, 'detail': detail})


class FeedError(Exception):
    pass


def fetch(request, limit, timeout):
    try:
        with urlopen(request, timeout=timeout) as response:
            data = response.read(limit + 1)
    except (URLError, OSError, ValueError) as exc:
        raise FeedError from exc
    if len(data) > limit:
        raise FeedError
    return data


class FarmWeather:
    centers = {'dushanbe':(38.56,68.79),'sughd':(40.28,69.62),'khatlon':(37.84,68.78),
               'gbao':(37.49,71.55),'rrs':(38.55,69.02)}

    @classmethod
    def forecast(cls, farm):
        coords = (farm.latitude,farm.longitude) if farm.latitude is not None else cls.centers[farm.region]
        key = 'forecast:%s:%s:%s' % (*coords,timezone.localdate())
        result = cache.get(key)
        if result is None:
            query = urlencode(dict(latitude=coords[0],longitude=coords[1],timezone='Asia/Dushanbe',
                current='temperature_2m,relative_humidity_2m,wind_speed_10m',
                daily='temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max'))
            try:
                raw = json.loads(fetch('https://api.open-meteo.com/v1/forecast?'+query,100000,5))
                current, daily = raw['current'], raw['daily']
                days = []
                for i in range(7):
                    day = {name:daily[name][i] for name in ('time','temperature_2m_max','temperature_2m_min','precipitation_sum','precipitation_probability_max')}
                    if not all(math.isfinite(v) for k,v in day.items() if k!='time'):
                        raise ValueError
                    days.append(day)
                if days[0]['time'] != timezone.localdate().isoformat():
                    raise ValueError
                readings = [current[k] for k in ('temperature_2m','relative_humidity_2m','wind_speed_10m')]
                if not all(map(math.isfinite,readings)):
                    raise ValueError
                result = dict(temp=readings[0],humidity=readings[1],wind=readings[2],days=days,time=current['time'])
            except (ValueError, TypeError, KeyError, IndexError, FeedError) as exc:
                raise FeedError from exc
            cache.set(key,result,900)
        day = result['days'][0]
        advice = calculate(farm.area_m2,farm.crop,farm.soil_moisture,result['temp'],day['precipitation_sum'],timezone.localdate().month,'drip')
        for item in result['days'][:2]:
            for warning, enabled in [('Heat alert',item['temperature_2m_max'] >= 35),
                                     ('Rain likely',item['precipitation_probability_max'] >= 70)]:
                if enabled:
                    notify(farm.owner,f"{warning}:{farm.pk}:{item['time']}",warning,f"{farm.name} · {item['time']}")
        return dict(result,liters=advice['gross_liters'],delta=result['days'][1]['temperature_2m_max']-day['temperature_2m_max'])


