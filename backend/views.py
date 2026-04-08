import os
from django.http import JsonResponse
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
import redis  
import json

from orders.models import Patient, Provider, Order, CarePlan

# ============================================================
# Redis connection
# Same pattern as DB: read host/port from env vars so the same
# code works locally (Docker) and on AWS — just swap env vars.
# ============================================================
redis_client = redis.Redis(
    host=os.environ.get('REDIS_HOST', 'localhost'),
    port=int(os.environ.get('REDIS_PORT', 6379)),
    db=0
)

@method_decorator(csrf_exempt, name='dispatch')
class OrderView(View):

    def post(self, request):
        try:
            body = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({"error": "Invalid JSON"}, status=400)

        # Step 1: Get or create Provider (unchanged from Day 3)
        npi = body.get('provider_npi', '')
        name = body.get('referring_provider', '')
        try:
            provider = Provider.objects.get(npi=npi)
            if provider.name != name:
                return JsonResponse(
                    {"error": f"Provider NPI {npi} is already registered under "
                              f"a different name: '{provider.name}'."},
                    status=400
                )
        except Provider.DoesNotExist:
            provider = Provider.objects.create(npi=npi, name=name)

        # Step 2: Get or create Patient (unchanged from Day 3)
        patient, _ = Patient.objects.get_or_create(
            mrn=body.get('mrn', ''),
            defaults={
                'first_name': body.get('first_name', ''),
                'last_name': body.get('last_name', ''),
                'date_of_birth': body.get('date_of_birth', None),
            }
        )

        # Step 3: Create Order (unchanged from Day 3)
        order = Order.objects.create(
            patient=patient,
            provider=provider,
            medication_name=body.get('medication_name', ''),
            primary_diagnosis=body.get('primary_diagnosis', ''),
            additional_diagnoses=body.get('additional_diagnoses', []),
            medication_history=body.get('medication_history', []),
            patient_records=body.get('patient_records', ''),
        )

        # Step 4: Create CarePlan row (status='pending')
        care_plan = CarePlan.objects.create(order=order)

        # ============================================================
        # Step 5: THE KEY CHANGE
        #
        # Before:  call_llm(care_plan, patient, order)  — blocked 20s
        # Now:     push careplan_id into Redis queue     — done in ~1ms
        #
        # Why only the ID and not the full payload?
        # All data is already in the DB. The worker just needs the ID
        # to look it up. Keeps messages small, avoids format coupling.
        # ============================================================
        redis_client.lpush('careplan_queue', str(care_plan.id))

        # Step 6: Return immediately — no more waiting for LLM
        return JsonResponse({
            "id": str(order.id),
            "careplan_id": str(care_plan.id),
            "status": "pending",
            "message": "Order received. Care plan is being generated."
        })


@method_decorator(csrf_exempt, name='dispatch')
class OrderDetailView(View):
    """GET /api/orders/{id}/ — unchanged from Day 3"""

    def get(self, request, order_id):
        try:
            order = Order.objects.select_related(
                'care_plan', 'patient', 'provider'
            ).get(id=order_id)
        except Order.DoesNotExist:
            return JsonResponse({"error": "Order not found"}, status=404)

        care_plan = order.care_plan
        return JsonResponse({
            "id": str(order.id),
            "patient": f"{order.patient.first_name} {order.patient.last_name}",
            "medication": order.medication_name,
            "provider": order.provider.name,
            "status": care_plan.status,
            "care_plan_content": care_plan.content if care_plan.status == 'completed' else None,
            "error": care_plan.error_message if care_plan.status == 'failed' else None,
            "created_at": order.created_at.isoformat(),
            "completed_at": care_plan.completed_at.isoformat() if care_plan.completed_at else None,
        })
