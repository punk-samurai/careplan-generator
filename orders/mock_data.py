"""
Mock data for testing. Inserts sample patients, providers, orders, and care plans.

Usage:
  docker compose exec backend python manage.py shell < orders/mock_data.py
"""
import django
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from orders.models import Patient, Provider, Order, CarePlan

# ---- Providers ----
provider1, _ = Provider.objects.get_or_create(
    npi='1234567890',
    defaults={'name': 'Dr. Sarah Chen'}
)
provider2, _ = Provider.objects.get_or_create(
    npi='0987654321',
    defaults={'name': 'Dr. James Wilson'}
)
print(f"Providers: {provider1}, {provider2}")

# ---- Patients ----
patient1, _ = Patient.objects.get_or_create(
    mrn='001234',
    defaults={
        'first_name': 'Alice',
        'last_name': 'Johnson',
        'date_of_birth': '1979-06-08',
    }
)
patient2, _ = Patient.objects.get_or_create(
    mrn='005678',
    defaults={
        'first_name': 'Bob',
        'last_name': 'Smith',
        'date_of_birth': '1985-03-15',
    }
)
print(f"Patients: {patient1}, {patient2}")

# ---- Orders + CarePlans ----
# Alice's first order — completed with mock care plan
order1 = Order.objects.create(
    patient=patient1,
    provider=provider1,
    medication_name='IVIG',
    primary_diagnosis='G70.0',
    additional_diagnoses=['I10', 'K21.0'],
    medication_history=['Pyridostigmine 60mg', 'Prednisone 10mg'],
    patient_records='Progressive proximal muscle weakness and ptosis over 2 weeks.',
)
CarePlan.objects.create(
    order=order1,
    status='completed',
    content='[Mock] Problem List: Need for rapid immunomodulation...\nGoals: Achieve improvement within 2 weeks...\nInterventions: IVIG 2g/kg over 5 days...\nMonitoring: CBC, BMP before first infusion...'
)

# Bob's order — still pending (no care plan content yet)
order2 = Order.objects.create(
    patient=patient2,
    provider=provider2,
    medication_name='Humira',
    primary_diagnosis='M05.79',
    medication_history=['Methotrexate 15mg weekly'],
    patient_records='RA diagnosis 2 years ago, inadequate response to methotrexate.',
)
CarePlan.objects.create(order=order2, status='pending')

# Alice's second order — same patient, different med (demonstrates one-to-many)
order3 = Order.objects.create(
    patient=patient1,
    provider=provider1,
    medication_name='Rituximab',
    primary_diagnosis='G70.0',
    patient_records='Follow-up: considering rituximab after IVIG course.',
)
CarePlan.objects.create(order=order3, status='processing')

print(f"Orders created: {order1.id}, {order2.id}, {order3.id}")
print("Done! Open TablePlus and connect to localhost:5432 to see the data.")