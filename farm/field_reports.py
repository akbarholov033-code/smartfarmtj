import csv
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

from django.db.models import Sum
from django.db.models.functions import Coalesce
from django.http import HttpResponse, HttpResponseBadRequest
from django.utils.translation import gettext as _
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Table, TableStyle

from .irrigation import EFFICIENCY
from .models import Expense


def farm_pdf(farm, start, end):

    font = 'FarmSans'
    pdfmetrics.registerFont(TTFont(font, str(Path(__file__).parent / 'fonts' / 'DejaVuSans.ttf')))
    response = HttpResponse(
        content_type='application/pdf',
        headers={'Content-Disposition': f'attachment; filename="farm-{farm.pk}-{end}.pdf"'},
    )
    doc = SimpleDocTemplate(
        response,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=44,
        bottomMargin=42,
        title='SmartFarm TJ',
    )
    body = ParagraphStyle(
        'field', fontName=font, fontSize=9, leading=15, textColor=colors.HexColor('#234737')
    )
    heading = ParagraphStyle(
        'title', parent=body, fontSize=19, leading=25, spaceBefore=12, spaceAfter=10
    )

    def line(text, style=body):
        return Paragraph(escape(str(text)), style)

    items = [
        line('SmartFarm TJ   /   ' + str(_('Farm report')), heading),
        line(f'{start} — {end}'),
        line(farm.name, heading),
        line(f'{farm.get_region_display()} · {farm.get_crop_display()} · {farm.area_m2:g} m²'),
    ]
    tasks = (
        farm.irrigationschedule_set.annotate(day=Coalesce('completed_on', 'date'))
        .filter(day__range=(start, end))
        .order_by('day', 'pk')
    )
    done = tasks.filter(status='done')
    water = done.aggregate(v=Sum('water_liters'))['v'] or 0
    drip = done.filter(method='drip').aggregate(v=Sum('water_liters'))['v'] or 0
    expenses = Expense.objects.filter(farm=farm, date__range=(start, end))
    total = expenses.aggregate(v=Sum('amount'))['v'] or 0

    def section(title, headers, rows):
        items.append(line(_(title), heading))
        data = [[line(_(h)) for h in headers]] + [[line(v) for v in row] for row in rows]
        table = Table(
            data,
            colWidths=[(A4[0] - 80) / len(headers)] * len(headers),
            repeatRows=1,
            hAlign='LEFT',
        )
        table.setStyle(
            TableStyle(
                [
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#d3e8d4')),
                    (
                        'ROWBACKGROUNDS',
                        (0, 1),
                        (-1, -1),
                        [colors.white, colors.HexColor('#f1f6ed')],
                    ),
                    ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ]
            )
        )
        items.append(table)

    section(
        'Water analytics',
        ['Water usage (L)', 'Estimated savings (L)', 'Expenses (TJS)'],
        [
            (
                f'{water:,.1f}',
                f'{drip * (EFFICIENCY["drip"] / EFFICIENCY["furrow"] - 1):,.1f}',
                f'{total:,.2f}',
            )
        ],
    )
    section(
        'Irrigation history',
        ['Date', 'Status', 'Water (L)'],
        [(t.day, t.get_status_display(), t.water_liters) for t in tasks],
    )
    section(
        'Expenses',
        ['Date', 'Category', 'TJS'],
        [(e.date, e.get_category_display(), e.amount) for e in expenses],
    )

    def footer(canvas, doc):
        canvas.setFont(font, 8)
        canvas.drawString(40, 22, 'SmartFarm TJ')
        canvas.drawRightString(A4[0] - 40, 22, str(doc.page))

    doc.build(items, onFirstPage=footer, onLaterPages=footer)
    return response


def monthly_water_csv(tasks, month_value):

    try:
        month = date.fromisoformat(month_value + '-01')
    except ValueError:
        return HttpResponseBadRequest('Choose a report month.')
    rows = (
        tasks.filter(status='done')
        .annotate(day=Coalesce('completed_on', 'date'))
        .filter(day__year=month.year, day__month=month.month)
        .order_by('day', 'farm_id', 'pk')
    )
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="water-{month:%Y-%m}.csv"'
    response.write('\ufeff')
    writer = csv.writer(response)
    writer.writerow(['Date', 'Farm', 'Liters', 'Method', 'Recorded minutes'])
    for day, name, liters, method, minutes in rows.values_list(
        'day', 'farm__name', 'water_liters', 'method', 'duration_minutes'
    ):
        if name.lstrip().startswith(('=', '+', '-', '@')):
            name = "'" + name
        writer.writerow([day, name, liters, method, minutes])
    return response
