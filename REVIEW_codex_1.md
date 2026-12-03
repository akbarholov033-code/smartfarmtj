# Team lead review, round 1 — for Codex
Good work: tests pass and owner isolation is correct. Fix these 8 points, nothing else. Keep the SPEC.md HARD RULE.

1. BUG farm/views.py calculator(): the "Plan for tomorrow" button saves result['gross_liters'], but the advice says e.g. "every 3 days, 3x amount". Save result['schedule_liters'] instead, and only when interval_days > 0. In calculator.html show the button only `{% if result.interval_days %}`.
2. SPEC requirement missing: registration must require email and reject a duplicate email. In RegisterForm add clean_email() raising forms.ValidationError('This email is already registered.') (use email__iexact), and make email required. Register form fields: username, email only (first/last name stay in Settings). Add a test: duplicate email -> form error, no new user.
3. CalculatorForm must be forms.Form, not a ModelForm with Meta fields=[] — confusing for the student.
4. Simplify: remove the custom __init__(user=...) from ScheduleForm and CalculatorForm and the get_form_kwargs overrides. Limit the farm dropdown in the view instead: CBVs override get_form() (one-line comment); in calculator() set form.fields['farm'].queryset right after creating the form.
5. HistoryView: replace the queryset '|' with course-level code: IrrigationSchedule.objects.filter(farm__owner=...).exclude(status='planned', date__gte=timezone.localdate()). Same result.
6. dashboard(): remove the extra @login_required (urls.py already wraps it) and the comment between decorator and def. Remove unused imports.
7. FarmForm: add clean_temperature() — between -50 and 60 °C.
8. Navigation: on calculator.html add links "Upcoming schedules" (schedule_list) and "+ New schedule" (schedule_create); on schedule_list.html add a link back to the calculator.

Then run: .venv/bin/python manage.py makemigrations --check, check, test. All must pass. Report per point what you changed.
